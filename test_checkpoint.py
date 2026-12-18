import json, tempfile, unittest
import storage
from pathlib import Path
from checkpoints import available, restore
from debate import EX, RE, WR, round_target, history_packet
from engine import Run


class Checkpoints(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        r=Run('original brief',8,False,None,archives=self.root); self.r=r
        r.record('brief',text=r.d.brief,rounds=8)
        for target in (EX,RE,'Both'): r.record('note',text=target+' marker',target=target)
        for i in range(1,9):
            for role in (EX,RE):
                r.record('delivered',role=role,round=i,note_ids=([0 if role==EX else 1,2] if i==1 else []));r.record('turn',speaker=role,round=i,text=f'{role} {i}')
        r.record('delivered',role=WR,round=8,note_ids=[2]);r.record('turn',speaker=WR,round=8,text='memo eight');r.record('status',status='Finished')

    def test_continue_and_extend_again(self):
        before=storage.export(self.root,self.r.id);self.assertEqual(available(self.root)[0]['completed'],8)
        run=restore(self.r.id,9,True,None,self.root);self.assertEqual(run.status,'Paused');self.assertIsNone(run.task)
        self.assertEqual(storage.export(self.root,self.r.id),before)
        for role in (EX,RE,WR):
            data=json.loads(run.d.prepare()[0].split('\n',1)[1]);self.assertEqual(data['role'],role);self.assertEqual(data['round'],9);self.assertEqual(data['founder_brief'],'original brief');self.assertEqual(data['previous_decision_memo'],'memo eight');self.assertIn('Both marker',data['previous_founder_notes']);self.assertNotIn('Researcher marker' if role!=RE else 'Explorer marker',str(data));self.assertEqual(len(data.get('prior_public_debate',data.get('completed_public_debate'))),18 if role==WR else 16)
            run.d.commit('new '+role);run.record('turn',**run.d.turns[-1]);
        run.record('status',status='Finished'); again=restore(run.id,1000,False,None,self.root);self.assertEqual(again.d.number,10);self.assertEqual(again.d.previous_memo,'new '+WR);self.assertEqual(len(again.d.turns),18)

    def test_limits(self):
        for v in (0,True,8,1001,-1,9.1,'9'):
            with self.assertRaises(ValueError):restore(self.r.id,v,False,None,self.root)
        with self.assertRaises(ValueError):restore('../bad',9,False,None,self.root)
        self.assertEqual(round_target(1000),1000)
        self.assertEqual(len(available(self.root)),1)
        self.assertFalse(list(self.root.glob('*.jsonl')))
        self.assertEqual((self.root/'history.sqlite').stat().st_mode & 0o777, 0o600)

    def test_long_history(self):
        turns=[{'text':'x'*3000,'speaker':(EX,RE)[i%2],'round':i//2+1} for i in range(2000)]; packet=history_packet(turns)
        self.assertEqual(len(packet),2000);self.assertTrue(packet[0]['excerpt']);self.assertEqual(packet[-1]['text'],turns[-1]['text']);self.assertLess(len(json.dumps(packet)),500000)
