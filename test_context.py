import asyncio,json,unittest
from engine import Run
from debate import Debate, HERE, EX,RE,WR,system

class Session:
    def __init__(self,role,queue): self.role=role; self.q=queue; self.history=[]; self.closed=False
    async def start(self): pass
    async def turn(self,prompt,emit):
        data=json.loads(prompt.split('\n',1)[1]); self.history.append(data); self.reply=asyncio.get_running_loop().create_future()
        await emit('accepted',None); await emit('text','draft not a handoff'); await self.q.put((self,data)); return await self.reply
    async def abort(self):
        if not self.reply.done(): self.reply.set_result(None)
    async def close(self): self.closed=True

class Preset(unittest.TestCase):
    def test_example_reaches_all_three_unchanged(self):
        brief=(HERE/'example.md').read_text().strip(); d=Debate(brief,1)
        for role in (EX,RE,WR):
            self.assertEqual(d.role,role); payload,_=d.prepare(); data=json.loads(payload.split('\n',1)[1]); self.assertEqual(data['founder_brief'],brief)
            self.assertIn('weekend trip',brief)
            d.commit('public handoff')

class Routing(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.q=asyncio.Queue(); self.sessions=[]
        def factory(role):
            s=Session(role,self.q); self.sessions.append(s); return s
        async def notify(k,v): pass
        self.r=Run('shared brief',2,True,notify,factory,None);self.r.launch()
    async def get(self,role):
        s,d=await asyncio.wait_for(self.q.get(),1); self.assertEqual(role,s.role);return s,d
    async def finish(self,s,text):
        task=self.r.task; s.reply.set_result(text); await asyncio.wait_for(task,1)
    async def test_rounds_targeting_and_writer(self):
        r=self.r;e,d=await self.get(EX);self.assertEqual(d['founder_brief'],'shared brief');await r.control('pause');await self.finish(e,'proposal one')
        self.assertEqual(r.status,'Paused');await r.note(RE,'research-only');await r.note(EX,'explorer-only');await r.note('Both','both-note');await r.control('resume')
        s,d=await self.get(RE);self.assertEqual(d['founder_brief'],'shared brief');self.assertEqual(d['completed_handoff']['text'],'proposal one');self.assertEqual([n['text'] for n in d['founder_notes']],['research-only','both-note']);await self.finish(s,'challenge one');self.assertEqual(r.status,'Paused')
        await r.control('resume');e2,d=await self.get(EX);self.assertIs(e2,e);self.assertNotIn('founder_brief',d);self.assertEqual(d['completed_handoff']['text'],'challenge one');self.assertEqual([n['text'] for n in d['founder_notes']],['explorer-only','both-note']);e.reply.set_result('revised proposal')
        s2,d=await self.get(RE);self.assertIs(s2,s);self.assertEqual(d['founder_notes'],[]);await self.finish(s,'challenge two');await r.control('resume');w,d=await self.get(WR)
        self.assertEqual([t['text'] for t in d['completed_public_debate']],['proposal one','challenge one','revised proposal','challenge two']);self.assertEqual(d['founder_brief'],'shared brief');self.assertNotIn('research-only',str(d));self.assertNotIn('explorer-only',str(d));self.assertEqual(d['founder_notes'],[{'to':'Both','text':'both-note'}]);await self.finish(w,'memo');self.assertEqual(r.status,'Finished');self.assertTrue(all(s.closed for s in self.sessions))
    async def test_interrupt_retry_and_stop(self):
        r=self.r;e,_=await self.get(EX);t=r.task;await r.control('interrupt');await t;self.assertEqual(r.status,'Paused');self.assertEqual(r.d.turns,[]);await r.note(EX,'course correction');await r.control('resume');e2,d=await self.get(EX);self.assertIs(e,e2);self.assertIn('Retry',d['instruction']);self.assertEqual(d['founder_notes'][0]['text'],'course correction');self.assertNotIn('founder_brief',d);e.reply.set_result('finished replacement');s,d=await self.get(RE);self.assertEqual(d['completed_handoff']['text'],'finished replacement');self.assertNotIn('draft',str(d));self.assertNotIn('course correction',str(d));t=r.task;await r.control('stop');await t;self.assertEqual(r.status,'Stopped');self.assertEqual(len(r.d.turns),1);self.assertNotIn(WR,r.sessions)
    async def test_system_context(self):
        self.assertIn('parallel-cli search',system(RE,True))
        self.assertNotIn('parallel-cli search',system(EX,True))
        for role in (EX, RE, WR):
            self.assertNotIn('parallel-cli',system(role,False))
            self.assertIn('web research is off',system(role,False))
        e,_=await self.get(EX);t=self.r.task;await self.r.control('stop');await t
