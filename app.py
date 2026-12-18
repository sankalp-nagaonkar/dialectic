import asyncio
import chainlit as cl
from chainlit.server import app
from loopback import LoopbackOnly
from debate import HERE, RESEARCH, WR, MAX_ROUNDS, round_target
import storage
from checkpoints import available, restore
from engine import Run

app.add_middleware(LoopbackOnly)

def get(key): return cl.user_session.get(key)
def set_(key,val): cl.user_session.set(key,val)

def byline(role, number):
    return f'**{role}** · Round {number}'

def code_block(text, language):
    # Pick a Markdown fence that cannot be closed by a literal in the command.
    fence='```'
    while fence in text: fence+='`'
    return f'{fence}{language}\n{text}\n{fence}'

async def activity(label, body):
    await cl.Message(author=get('output').author,content=f"{get('byline')} · {label}\n\n{body}").send()

def panel_props():
    run=get('run')
    if not run: return {'status':'Ready','research':RESEARCH,'preset':(HERE/'example.md').read_text().strip(),'archives':available(),'maxRounds':MAX_ROUNDS}
    return {'id':run.id,'status':run.status,'round':run.d.number,'rounds':run.d.rounds,'role':run.d.role,
            'hold':run.hold,'cancel':run.cancel,'checkpoint':run.checkpoint,'maxRounds':MAX_ROUNDS,
            'notes':[{'text':n.text,'target':n.target,'delivered':n.delivered} for n in run.d.notes]}

async def controls():
    p=cl.CustomElement(name='RunControls',props=panel_props()); set_('panel',p)
    await cl.ElementSidebar.set_title('Run controls'); await cl.ElementSidebar.set_elements([p])

async def notify(kind,value):
    if kind=='state':
        panel=get('panel')
        if panel:
            panel.props=panel_props(); await panel.update()
            # Sidebar is independent of inline element state in Chainlit.
            await cl.ElementSidebar.set_elements([panel])
    elif kind=='begin':
        label=byline(value['role'],value['round']); set_('byline',label)
        m=cl.Message(author=value['role'],content=label+'\n\n'); set_('output',m); await m.send()
        await notify('state',None)
    elif kind=='text': await get('output').stream_token(value)
    elif kind=='complete':
        m=get('output'); m.content=get('byline')+'\n\n'+value; await m.update()
    elif kind=='interrupted':
        m=get('output'); m.content+='\n\n*Interrupted. This draft was not forwarded.*'; await m.update()
    elif kind=='tool' and value['name'].startswith('notebook_'):
        await activity('Private notebook',code_block(value['name'],'text'))
    elif kind=='tool_activity':
        await activity('Terminal',code_block('$ '+value['activity'],'bash'))
    elif kind=='tool_end' and value['failed']:
        await activity('Tool failed',code_block(value['name'],'text'))
    elif kind=='error': await cl.Message(author='Dialectic',content='Run stopped: '+value).send()

@cl.on_chat_start
async def welcome():
    panel=cl.CustomElement(name='RunControls',props=panel_props()); set_('setup',panel)
    await cl.Message(author='Dialectic',content='**What idea do you want to test?**',elements=[panel]).send()

@cl.action_callback('debate_control')
async def action(a):
    payload=a.payload; op=payload.get('op'); run=get('run')
    try:
        if op=='start' and not run:
            brief=str(payload.get('brief','')).strip(); rounds=round_target(payload.get('rounds',3))
            if not 1<=len(brief)<=20000: raise ValueError('Enter a brief of 1–20,000 characters.')
            run=Run(brief,rounds,payload.get('checkpoint') is True,notify); set_('run',run)
            await get('setup').remove(); await cl.Message(author='Founder brief',content=brief).send()
            await controls(); run.launch()
        elif op=='restore' and (not run or run.status=='Finished'):
            continued=restore(run.id if run else payload.get('id'),payload.get('rounds'),payload.get('checkpoint') is True,notify)
            set_('run',continued)
            if not run: await get('setup').remove()
            n=continued.d.number-1
            transcript='\n\n'.join(f"## Round {t['round']} · {t['speaker']}\n\n{t['text']}" for t in continued.d.turns)
            await cl.Message(author='Dialectic',content=f'**Restored through round {n}.** Round {n+1} is paused. Queue a note or press **Resume debate**.',elements=[cl.File(name='previous-rounds.md',content=transcript.encode(),display='inline')]).send()
            await cl.Message(author=WR,content=byline(WR,n)+'\n\n'+continued.d.previous_memo).send()
            await controls()
        elif run and op=='note': await run.note(str(payload.get('target','')),str(payload.get('text','')))
        elif run and op in ('pause','resume','interrupt','stop'): await run.control(op)
        elif run and op=='export':
            data=storage.export(run.archives,run.id)
            await cl.Message(content='Local run record (includes your targeted notes).',elements=[cl.File(name='debate.jsonl',content=data,display='inline')]).send()
    except (ValueError,TypeError) as e: await cl.Message(author='Dialectic',content=str(e)).send()

@cl.on_message
async def message(m):
    run=get('run')
    if run and m.content.strip().lower()=='/controls': await controls()
    elif run and run.status in ('Paused','Running'):
        try: await run.note('Both',m.content)
        except ValueError as e: await cl.Message(content=str(e)).send()
    else: await cl.Message(content='Use the brief form to start. For another debate, open a new chat.').send()

@cl.on_stop
async def stop():
    if run:=get('run'): await run.control('stop')

@cl.on_chat_end
async def end():
    if run:=get('run'):
        task=run.task
        if run.status in ('Paused','Running'):
            run.cancel='stop'
            if task:
                try:
                    if run.active and run.sent: await run.active.abort()
                    await asyncio.wait_for(asyncio.shield(task),4)
                except (TimeoutError, OSError):
                    task.cancel()
                    await asyncio.gather(task,return_exceptions=True)
            if run.status not in ('Finished','Stopped'):
                run.status='Stopped'; run.record('status',status='Stopped',reason='browser disconnected')
        await run.close()
