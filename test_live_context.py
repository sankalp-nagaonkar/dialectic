"""Opt-in: interrupt a real Pi RPC turn, retry in place, and inspect actual session messages."""
import asyncio,json,uuid
from debate import Debate,Note,EX,RE,WR
from pi_rpc import Pi

async def check():
    d=Debate('Context routing smoke test. Reply only with ACK. No product proposal or tools needed.',1)
    d.notes=[Note('Private marker RIVER-41',EX),Note('Shared marker WAVE-22','Both')]
    p=Pi(EX)
    try:
        await p.start(); prompt,selection=d.prepare()
        async def interrupt(kind,value):
            if kind=='accepted': d.accepted(EX,selection); await p.abort()
        assert await p.turn(prompt,interrupt) is None
        d.retry=True;d.notes.append(Note('Private retry marker LEAF-17',EX)); second,selection=d.prepare()
        async def accept(kind,value):
            if kind=='accepted': d.accepted(EX,selection)
        assert await p.turn(second,accept)
        req=uuid.uuid4().hex; await p.send({'id':req,'type':'get_messages'})
        async with asyncio.timeout(10):
            while raw:=await p.proc.stdout.readline():
                e=json.loads(raw)
                if e.get('id')!=req: continue
                user=[m for m in e['data']['messages'] if m['role']=='user']; assert len(user)==2
                assert 'RIVER-41' in str(user[0]) and 'LEAF-17' in str(user[1]) and 'RIVER-41' not in str(user[1]);break
            else: raise AssertionError('Session closed without supplying messages')
        d.commit('public replacement'); to_researcher,sel=d.prepare();assert d.role==RE and 'WAVE-22' in to_researcher and 'RIVER-41' not in to_researcher and 'LEAF-17' not in to_researcher
        d.commit('public critique');to_writer,_=d.prepare();assert d.role==WR and 'WAVE-22' in to_writer and 'RIVER-41' not in to_writer and 'LEAF-17' not in to_writer
        print('PASS: real Pi abort, same-session retry and authoritative get_messages; only intended note deltas supplied. Researcher and writer envelopes exclude private markers.')
    finally: await p.close()

if __name__=='__main__': asyncio.run(check())
