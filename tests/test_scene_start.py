from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from examples import scene_start_rehearsal,causal_rehearsal
from kampung import cli,narrative
from kampung.model import load,write
from kampung.style import json_read


class SceneStarts(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)/'entrance'

    def command(self,*args):
        out=StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),redirect_stderr(out),redirect_stdout(out):
            status=cli.main([*args,'--episode','entrance'])
        return status,out.getvalue()

    def encounter(self):
        self.assertEqual(self.command('init','--living')[0],0)
        self.assertTrue(json_read(self.ep/'project.json')['scene_start_gate'])
        scene_start_rehearsal.author(self.ep)

    def edit(self,name,fn):
        path=self.ep/(name+'.json');data=json_read(path);fn(data);write(path,data)

    def report(self):
        return narrative.report_for(self.ep,load(self.ep))

    def issues(self):
        return {i['code'] for i in self.report()['issues']}

    def test_real_sweep_from_first_frame_and_walking_entrance_before_the_line(self):
        self.encounter()
        code,log=self.command('plan');self.assertEqual(code,0,log)
        p=self.report();q=p['scene_starts'][0]
        self.assertFalse(p['issues'])
        self.assertEqual(q['work']['first_shown_frame'],0)
        self.assertGreater(q['entry_frame'],12)
        self.assertLess(q['entry_frame'],q['address_frame'])
        self.assertLess(q['distance_at_address_m'],1.3)
        self.assertGreater(q['walked_m'],1.2)
        self.assertEqual(q['playback'],'timing_only')
        response=next(x for x in p['living']['tracks'] if x['id']=='boy_looks')
        self.assertGreater(response['show'][0]['ranges'][0][0],q['address_frame'])

    def test_waiting_before_the_first_stroke_is_not_made_alive_by_camera_motion(self):
        self.encounter()
        def delay(t):
            plan=t['continuity']['props'][0]['keys']
            plan[1]['at']=plan[0]['at']
        self.edit('treatment',delay)
        self.assertIn('SCENE_START_WAITING',self.issues())

    def test_camera_reveal_does_not_count_as_an_entrance_or_an_approach(self):
        self.encounter()
        def stage(t):
            a=t['shots'][0]['actors'][1];end=a['path'][-1]['at']
            a['path']=[dict(t=0.,at=end,ease='linear')]
            a['acting']=[dict(t=0.,act='idle',face='front')]
        self.edit('treatment',stage)
        self.assertIn('SCENE_START_NO_APPROACH',self.issues())

    def test_head_reaction_cannot_start_before_the_actual_line(self):
        self.encounter()
        def head_early(t):
            a=t['shots'][0]['actors'][0]
            a['head_keys']=[dict(t=0.,yaw=-15.,ease='linear'),
                            dict(t=3.13,yaw=-15.,ease='linear'),dict(t=3.46,yaw=9.,ease='smooth')]
        def change(n):
            tr=next(x for x in n['living']['tracks'] if x['id']=='boy_looks')
            tr['from']['t']=3.13;tr['to']['t']=3.50;tr.pop('after')
        self.edit('treatment',head_early);self.edit('narrative',change)
        self.assertIn('SCENE_START_EARLY_REACTION',self.issues())

    def test_every_scene_can_choose_place_or_a_purposefully_quiet_start(self):
        self.encounter()
        causal_rehearsal.author(self.ep,'trail')
        self.edit('project',lambda p:p.update(scene_start_gate=True))
        def states(n):
            n['living']=dict(holds=[dict(cue='cold_hands',actor='dani',at=dict(shot='pita',t=.6),
                            reason='The memory turns on a still ribbon, not another gesture.')],
                             tracks=[],events=[],static_intent='Hold while the traveler reorients to the remembered clue.')
            for j,s in enumerate(n['scenes']):
                s['start']=dict(mode='place' if j==0 else 'stillness',
                    reason='Read the revealed path in the first frame.' if j==0 else
                    'Let the audience look for the knot without adding movement for its own sake.')
        self.edit('narrative',states)
        # The later scene entries are structurally distinct and have no entrant requirement.
        code,log=self.command('plan');self.assertEqual(code,0,log)
        r=self.report()
        self.assertFalse([i for i in r['issues'] if i['code'].startswith('SCENE_START_')])
        self.assertEqual([(i['scene'],i['mode']) for i in r['scene_starts']],
          [('near_the_border','place'),('earlier_the_knot','stillness'),('actual_border','stillness')])
        self.edit('narrative',lambda n:n['scenes'][1].pop('start'))
        status,log=self.command('narrative','--draft')
        self.assertEqual(status,2)
        self.assertIn('SCENE_START_REQUIRED',log)
        self.assertIn('earlier_the_knot',log)
        self.assertEqual(self.command('plan')[0],0)
        rc,log=self.command('render','--proxy')
        self.assertEqual(rc,2)
        self.assertIn('SCENE_START_REQUIRED',log)
        self.assertFalse((self.ep/'final/preview.mp4').exists())

    def test_existing_project_without_flag_is_not_forced_to_migrate(self):
        self.assertEqual(self.command('init')[0],0)
        causal_rehearsal.author(self.ep,'trail')
        r=self.report()
        self.assertFalse([i for i in r['issues'] if i['code'].startswith('SCENE_START_')])
        self.assertTrue(all(x['mode']=='unplanned' for x in r['scene_starts']))
