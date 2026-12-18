import asyncio, json, os, uuid
from debate import HERE, PI, MODEL, RE, WR, RESEARCH, system

class Pi:
    def __init__(self, role, archive=None):
        self.role, self.proc, self.archive = role, None, archive

    async def start(self):
        if self.proc:
            if self.proc.returncode is not None:
                raise RuntimeError('Pi session exited; start a new debate.')
            return
        args = [PI, '--no-approve','--offline','--mode','rpc','--no-session','--model',MODEL,'--thinking','xhigh',
                '--no-extensions','--no-mcp','--no-prompt-templates','--no-context-files','--no-skills', '--system-prompt',system(self.role)]
        env=os.environ.copy(); tools=[]
        if self.role != RE or not RESEARCH:
            env.pop('PARALLEL_API_KEY', None)
        for key in ('DEBATE_NOTEBOOK_ARCHIVE', 'DEBATE_NOTEBOOK_ROLE'):
            env.pop(key, None)
        if self.archive and self.role!=WR:
            env.update(DEBATE_NOTEBOOK_ARCHIVE=str(self.archive.resolve()),DEBATE_NOTEBOOK_ROLE=self.role)
            args += ['-e',str(HERE/'notebook.ts')]; tools.extend(['notebook_search','notebook_save'])
        if self.role == RE and RESEARCH:
            args += ['-e',str(HERE/'research/cli.mjs')]; tools.append('parallel_cli')
        args += ['--tools',','.join(tools)] if tools else ['--no-tools']
        self.proc = await asyncio.create_subprocess_exec(*args,cwd=HERE,env=env,stdin=asyncio.subprocess.PIPE,
                  stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=16*1024*1024)

    async def send(self,data):
        self.proc.stdin.write((json.dumps(data)+'\n').encode())
        await self.proc.stdin.drain()

    async def abort(self):
        if self.proc and self.proc.returncode is None:
            await self.send({'type':'abort','id':uuid.uuid4().hex})

    async def turn(self, prompt, emit):
        req = uuid.uuid4().hex
        await self.send({'type':'prompt','id':req,'message':prompt})
        last, error, accepted = '', '', False
        async with asyncio.timeout(900):
            while raw := await self.proc.stdout.readline():
                event = json.loads(raw)
                t = event.get('type')
                if t=='response' and event.get('id')==req:
                    if not event.get('success') or event.get('data',{}).get('disposition')=='handled':
                        raise RuntimeError(event.get('error','Pi did not start the turn.'))
                if t=='message_start' and event['message'].get('role')=='user' and not accepted:
                    accepted=True
                    await emit('accepted',None)
                if t=='message_update':
                    delta=event.get('assistantMessageEvent',{})
                    if delta.get('type')=='text_delta': await emit('text',delta['delta'])
                if t=='tool_execution_start':
                    await emit('tool',{'name':event['toolName']})
                if t=='tool_execution_update':
                    # Only the tool's explicitly public activity line; never relay its raw args, stdout or notes.
                    activity=((event.get('partialResult') or {}).get('details') or {}).get('activity')
                    if isinstance(activity,str) and activity:
                        await emit('tool_activity',{'name':event['toolName'],'activity':activity[:1600]})
                if t=='tool_execution_end':
                    await emit('tool_end',{'name':event['toolName'],'failed':bool(event.get('isError'))})
                if t=='message_end' and event['message'].get('role')=='assistant':
                    m=event['message']; last='\n'.join(p['text'] for p in m.get('content',[]) if p.get('type')=='text')
                    error=m.get('errorMessage','') if m.get('stopReason')=='error' else ''
                if t=='agent_settled':
                    if event.get('aborted'): return None
                    if error or not accepted or not last.strip(): raise RuntimeError(error or 'Pi returned no complete reply.')
                    return last
        raise RuntimeError('Pi disconnected before completing this turn.')

    async def close(self):
        p=self.proc
        if p and p.returncode is None:
            p.stdin.close()
            try: await asyncio.wait_for(p.wait(),2)
            except TimeoutError:
                if p.returncode is None: p.kill()
                await p.wait()
