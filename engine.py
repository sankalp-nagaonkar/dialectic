import asyncio, uuid
import storage
from debate import Debate, Note, EX, RE, WR, ARCHIVES
from pi_rpc import Pi

class Run:
    def __init__(self, brief, rounds, checkpoint, notify, factory=Pi, archives=ARCHIVES):
        self.d=Debate(brief,rounds); self.checkpoint=checkpoint; self.notify=notify; self.factory=factory
        self.sessions={}; self.status='Ready'; self.active=None; self.sent=False; self.hold=False; self.cancel=None
        self.task=None; self.archives=archives; self.id=uuid.uuid4().hex; self.events=[]
        if factory is Pi and archives is not None:
            self.factory=lambda role: Pi(role,archives/self.id)

    def record(self,kind,**data):
        self.events.append(dict(kind=kind,**data))
        if self.archives: storage.append(self.archives,self.id,self.events[-1])

    def launch(self):
        if self.task and not self.task.done(): return
        if self.status not in ('Ready','Paused'): return
        if self.status=='Ready': self.record('brief',text=self.d.brief,rounds=self.d.rounds)
        self.status='Running'; self.cancel=None; self.hold=False
        self.task=asyncio.create_task(self.loop())

    async def control(self,op):
        if op=='resume' and self.status=='Paused': self.launch()
        elif op=='pause' and self.status=='Running': self.hold=True
        elif op in ('stop','interrupt') and self.status=='Running':
            self.cancel='stop' if op=='stop' or self.cancel=='stop' else 'interrupt'
            if self.sent and self.active: await self.active.abort()
        elif op=='stop' and self.status=='Paused':
            self.status='Stopped'; self.record('stopped'); await self.close()
        await self.notify('state',None)

    async def note(self,target,text):
        if self.status not in ('Running','Paused') or target not in ('Both',EX,RE) or not text.strip() or len(text)>8000:
            raise ValueError('Choose an active debate, a recipient and a note of 1–8000 characters.')
        future=[(EX,RE)[i%2] for i in range(len(self.d.turns)+(1 if self.sent and not self.cancel else 0),2*self.d.rounds)]
        if target!='Both' and target not in future: raise ValueError('That agent has no remaining turn. Choose Both for the decision writer or interrupt before retrying.')
        if self.d.role==WR and self.sent and not self.cancel: raise ValueError('The memo is already underway. Interrupt first to add a note.')
        self.d.notes.append(Note(text.strip(),target)); self.record('note',target=target,text=text.strip()); await self.notify('state',None)

    async def close(self):
        await asyncio.gather(*(s.close() for s in self.sessions.values()),return_exceptions=True)

    async def loop(self):
        draft=[]
        try:
            while self.status=='Running':
                role=self.d.role; n=self.d.number; draft=[]
                if role not in self.sessions: self.sessions[role]=self.factory(role)
                self.active=self.sessions[role]; self.sent=False
                await self.notify('begin',{'role':role,'round':n})
                await self.active.start()
                async def emit(kind,value):
                    if kind=='accepted':
                        self.d.accepted(role,selected); self.sent=True
                        self.record('delivered',role=role,round=n,note_ids=[next(i for i,x in enumerate(self.d.notes) if x is y) for y in selected])
                        if self.cancel: await self.active.abort()
                        await self.notify('state',None)
                    elif kind=='text': draft.append(value); await self.notify('text',value)
                    else:
                        self.record(kind,role=role,round=n,value=value); await self.notify(kind,value)
                prompt,selected=self.d.prepare()
                result=await self.active.turn(prompt,emit) if not self.cancel else None
                self.sent=False; self.active=None
                if result is None or self.cancel:
                    self.d.retry=True; self.status='Stopped' if self.cancel=='stop' else 'Paused'; self.cancel=None
                    self.record('interrupted',role=role,round=n,partial=''.join(draft)); await self.notify('interrupted',None); break
                self.d.commit(result); self.record('turn',**self.d.turns[-1]); await self.notify('complete',result)
                if self.cancel:
                    self.status='Stopped' if self.cancel=='stop' else 'Paused'; self.cancel=None; break
                if role==WR: self.status='Finished'; break
                if self.hold or (self.checkpoint and role==RE): self.status='Paused'; break
        except Exception as e:
            self.status='Error'; self.record('error',error=str(e)[:500],partial=''.join(draft)); await self.notify('error',str(e)[:500])
        finally:
            self.sent=False; self.active=None
            if self.status in ('Stopped','Finished','Error'): await self.close()
            self.record('status',status=self.status); self.task=None; await self.notify('state',None)
