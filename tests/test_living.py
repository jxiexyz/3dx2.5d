import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kampung import cli, facing, narrative
from kampung.camera import Camera
from kampung.model import load, write
from kampung.style import json_read
from examples.living_home import author
from examples.continuity_rehearsal import author as second


class LivingScene(unittest.TestCase):
    def command(self, ep, command,*args):
        log=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep), contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            code=cli.main([command,'--episode','scene',*args])
        return code,log.getvalue()

    def build(self,case='good'):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        ep=Path(tmp.name)/'scene'
        rc,log=self.command(ep,'init','--living')
        self.assertEqual(rc,0,log)
        if case=='second':second(ep)
        else:author(ep,case)
        return ep

    def source(self,ep,name,edit):
        p=ep/(name+'.json');s=json_read(p);edit(s);write(p,s)

    def test_actual_runtime_parallel_lanes_cue_contacts_and_door_order(self):
        ep=self.build();vals=load(ep);out=narrative.report_for(ep,vals)
        self.assertEqual(out['issues'],[])
        r=out['living'];self.assertGreater(r['narration'][0]['overlap_frames'],70)
        ev={e['id']:e for e in r['events']}
        self.assertLess(ev['letakkan_tas']['first_frame'],ev['ambil_tas']['first_frame'])
        self.assertLess(ev['sentuh_daun']['first_frame']-ev['dengar_ketuk']['first_frame'],3)
        self.assertLess(ev['dengar_ketuk']['first_frame'],ev['balas_salam']['first_frame'])
        self.assertLess(ev['buka_daun']['end_frame'],ev['sari_aman']['first_frame'])
        self.assertLess(ev['deni_aman']['first_frame'],ev['tutup_daun']['first_frame'])
        gaze=next(x for x in r['tracks'] if x['id']=='lirik_di_jalan')
        self.assertEqual(gaze['lane'],'head')
        self.assertGreater(gaze['show'][0]['changed_frames'],10)

    def test_cli_rejects_camera_only_drift_while_vo_runs_then_cast_moves(self):
        ep=self.build('static')
        status,log=self.command(ep,'plan')
        self.assertEqual(status,0,log)
        status,log=self.command(ep,'narrative')
        self.assertEqual(status,2,log)
        self.assertIn('LIVING_STATIC_VO',log)
        status,log=self.command(ep,'render','--proxy')
        self.assertEqual(status,2,log)
        self.assertFalse((ep/'final/preview.mp4').exists())

    def test_deliberate_character_hold_is_valid_without_random_idle(self):
        ep=self.build('static')
        def living(n):
            n=n['living']
            n['tracks']=[t for t in n['tracks'] if t['id']!='lirik_di_jalan']
            for track in n['tracks'][:2]:track['from']={'shot':'langkah','t':0.}
            n['holds']=[dict(cue='pulang_kota',actor='deni',reason='Deni chooses to wait at the foot of the steps while taking in the old house.',
                             at=dict(shot='pematang',t=2.0))]
        self.source(ep,'narrative',living)
        r=narrative.report_for(ep,load(ep))
        self.assertEqual(r['issues'],[])
        self.assertEqual(r['living']['narration'][0]['overlap_frames'],0)
        self.assertEqual(narrative.living.review_rows(r['living'])['holds_checked'],['pulang_kota'])

    def test_bad_clock_for_reaction_and_same_lane_conflict(self):
        ep=self.build()
        def wrong(n):
            tr=n['living']['tracks'];tr.append({**tr[0], 'id':'duplikat'})
            r=next(x for x in tr if x['id']=='reaksi_ketuk')
            r['after']=[dict(event='balas_salam')]
        self.source(ep,'narrative',wrong)
        report=narrative.report_for(ep,load(ep))
        codes={r['code'] for r in report['issues']}
        self.assertTrue({'LIVING_LANE_CONFLICT','LIVING_BEFORE_TRIGGER'}<=codes)

    def test_close_event_requires_actual_operator_and_time(self):
        ep=self.build()
        def early(n):
            close=next(q for q in n['living']['events'] if q['id']=='tutup_daun')
            close['at']['t']=2.
        self.source(ep,'narrative',early)
        r=narrative.report_for(ep,load(ep))
        self.assertTrue(any(x['code']=='LIVING_EVENT_UNBOUND' and x['id']=='tutup_daun' for x in r['issues']))

    def test_cut_cannot_pop_position(self):
        ep=self.build(); vals=load(ep)
        s=vals[3]['shots'][1]
        for q in s['actors'][0]['path']:q['at'][0]-=.72
        report=narrative.report_for(ep,vals)
        self.assertTrue(any(x['code']=='LIVING_CUT_JUMP' and x['id']=='langkah/deni' for x in report['issues']))

    def test_reach_lane_conflicts_with_an_existing_grip(self):
        ep=self.build()
        def wrong(t):
            s=t['shots'][0];w=s['actors'][0]
            w['gestures']=[dict(hand='left',start=.50,touch=.75,end=1.,at=[0,1,3])]
        self.source(ep,'treatment',wrong)
        with self.assertRaisesRegex(ValueError,'wrist gesture conflicts'):
            load(ep)

    def test_gaze_lane_changes_real_head_without_moving_torso(self):
        camera=Camera(450,800,(0,2,1),(0,1,6),.56,.45)
        row=dict(path=[dict(t=0.,at=[0,5]),dict(t=3.,at=[0,8])],
                 acting=[dict(t=0.,act='walk',face='rear')],heading=0.,
                 head_keys=[dict(t=0.,yaw=0.),dict(t=1.,yaw=24.,ease='smooth')])
        a,b=[facing.rig_state(row,t,camera) for t in [0.,1.]]
        self.assertEqual(a['body'],b['body'])
        self.assertGreater(b['head']-a['head'],20)
        self.assertNotEqual(a['at'],b['at'])

    def test_same_live_clock_for_silent_industrial_mystery(self):
        ep=self.build('second')
        def live(n):
            n['living']=dict(holds=[],events=[dict(id='suara',kind='sound',audio=0)],tracks=[
                {'id':'mendengar','actor':'lila','lane':'head','role':'primary','from':dict(shot='tahan',t=1.20),
                 'to':dict(shot='tahan',t=1.60),'after':[dict(event='suara')],
                 'intent':'Lila mengalihkan tatap setelah suara rel, bukan setelah kalimat narator.'}])
        self.source(ep,'narrative',live)
        r=narrative.report_for(ep,load(ep))
        self.assertEqual(r['issues'],[])
        self.assertEqual(r['living']['narration'],[])
        self.assertEqual(r['living']['tracks'][0]['show'][0]['shot'],'tahan')

    def test_brief_backward_step_keeps_toes_with_torso_and_root_travel(self):
        from kampung import terrain_motion
        from kampung.world import World
        camera=Camera(450,800,(0,2,1),(0,1,6),.56,.45)
        row=dict(path=[dict(t=0.,at=[0,3]),dict(t=3.,at=[0,6])],
                 acting=[dict(t=0.,act='walk',face='rear',travel='back')],heading=180.,contact='terrain')
        info=facing.rig_state(row,1.1,camera)
        pose=terrain_motion.pose(World(dict(id='test',extent=35,objects=[])),
                                 dict(height=1.65),row,1.1,camera,orientation=info)
        self.assertGreater(info['at'][1],3.8)
        self.assertGreater(abs(info['body']),160.)
        self.assertGreater(pose['feet'][0][0],pose['feet'][1][0]) # body left stays body left
