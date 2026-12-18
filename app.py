import asyncio
import re
import shlex
from urllib.parse import urlparse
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
    if role==WR: return '**Decision**'
    return f'**{role}** · {number:02d}'

def plain(text):
    # Keep model-chosen search text from turning into Markdown links or emphasis.
    return re.sub(r'([\\`*_\[\]<>#|])',r'\\\1',text)

def describe(activity):
    """Turn a public tool activity line into something a person would say."""
    try: argv=shlex.split(activity)
    except ValueError: argv=activity.split()
    if len(argv)<2 or argv[0]!='parallel-cli': return 'Researching…', []
    command, rest = argv[1], argv[2:]
    values=lambda *flags: [rest[i+1] for i,a in enumerate(rest[:-1]) if a in flags]
    if command=='search':
        queries=values('-q','--query') or values('--objective')
        if not queries: return 'Searching the web…', []
        more=f' and {len(queries)-1} more' if len(queries)>1 else ''
        return f'Searching for “{plain(queries[0][:140])}”{more}…', []
    if command=='extract':
        urls=[a for a in rest if a.startswith(('https://','http://'))]
        return f'Reading {len(urls)} source{"" if len(urls)==1 else "s"}', urls
    return 'Researching…', []

def source_links(urls):
    links=[]
    for u in urls[:12]:
        host=(urlparse(u).hostname or 'source').removeprefix('www.')
        safe=u.replace('(','%28').replace(')','%29').replace(' ','%20')
        links.append(f'[{plain(host)}]({safe})')
    return ' '.join(links)

def code_block(text, language):
    # Pick a Markdown fence that cannot be closed by a literal in the command.
    fence='```'
    while fence in text: fence+='`'
    return f'{fence}{language}\n{text}\n{fence}'

async def activity(line, detail=None):
    # Readable research trail. Raw commands only when the technical log is on.
    body='> ↳ '+line
    if detail: body+='\n>\n> '+detail
    await cl.Message(author=get('output').author,content=body).send()

async def technical(label, body):
    if get('logs'):
        await cl.Message(author=get('output').author,content=f"{get('byline')} · {label}\n\n{body}").send()

def panel_props():
    run=get('run')
    if not run: return {'status':'Ready','research':RESEARCH,'preset':(HERE/'example.md').read_text().strip(),'archives':available(),'maxRounds':MAX_ROUNDS}
    return {'id':run.id,'logs':bool(get('logs')),'status':run.status,'round':run.d.number,'rounds':run.d.rounds,'role':run.d.role,
            'hold':run.hold,'cancel':run.cancel,'checkpoint':run.checkpoint,'maxRounds':MAX_ROUNDS,
            'notes':[{'text':n.text,'target':n.target,'delivered':n.delivered} for n in run.d.notes]}

async def controls():
    p=cl.CustomElement(name='RunControls',props=panel_props()); set_('panel',p)
    await cl.ElementSidebar.set_title('Debate'); await cl.ElementSidebar.set_elements([p])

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
        m=get('output')
        if m.author==WR:
            run=get('run')
            doc=cl.CustomElement(name='DecisionDoc',props={'memo':value,'rounds':run.d.rounds if run else None,'brief':run.d.brief if run else ''},display='inline')
            await m.remove(); final=cl.Message(author=WR,content=get('byline'),elements=[doc]); set_('output',final); await final.send()
        else: m.content=get('byline')+'\n\n'+value; await m.update()
    elif kind=='interrupted':
        m=get('output'); m.content+='\n\n*Interrupted. This draft was not forwarded.*'; await m.update()
    elif kind=='tool' and value['name'].startswith('notebook_'):
        await technical('Private notebook',code_block(value['name'],'text'))
    elif kind=='tool_activity':
        line,urls=describe(value['activity'])
        await activity(line,source_links(urls) if urls else None)
        await technical('Terminal',code_block('$ '+value['activity'],'bash'))
    elif kind=='tool_end' and value['failed']:
        await activity('That lookup failed. Continuing without it.' if value['name']=='parallel_cli' else 'A tool failed.')
        await technical('Tool failed',code_block(value['name'],'text'))
    elif kind=='error': await cl.Message(author='Dialectic',content='Run stopped: '+value).send()

@cl.on_chat_start
async def welcome():
    panel=cl.CustomElement(name='RunControls',props=panel_props()); set_('setup',panel)
    await cl.Message(author='Dialectic',content='',elements=[panel]).send()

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
            doc=cl.CustomElement(name='DecisionDoc',props={'memo':continued.d.previous_memo,'rounds':n,'brief':continued.d.brief},display='inline')
            await cl.Message(author=WR,content=byline(WR,n),elements=[doc]).send()
            await controls()
        elif op=='logs':
            set_('logs',not get('logs'))
            if run: await notify('state',None)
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
    elif m.content.strip().lower()=='/logs':
        set_('logs',not get('logs')); await cl.Message(author='Dialectic',content='Technical log '+('on.' if get('logs') else 'off.')).send()
        if run: await notify('state',None)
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
