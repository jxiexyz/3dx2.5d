"""Review real evidence, not auto-fill density or an automatic art score."""
from copy import deepcopy
import json,os
from pathlib import Path
import subprocess,sys
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import numpy as np

from examples import three_lived_places as demo
from kampung import set_activity
from kampung.model import load,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World


def seed(ep,active=True):
    c,w,t,defs=demo.build(active)
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_day','captions':'off'}
    for name, value in [('project',p),('cast',c),('worlds',w),('treatment',t),('components',defs)]:
        write(ep/(name+'.json'),value)
    (ep/'story.md').write_text('# Morning street and workshop',encoding='utf-8')
    return p,w,t


class SetActivityTests(TestCase):
    def test_real_cli_review_reports_groups_and_no_universal_count(self):
        with TemporaryDirectory() as folder:
            ep=Path(folder)
            for active in (True,False):
                p,w,t=seed(ep,active)
                # Reuse the same entry point as main.py review with a temp fixture
                # mounted by our test harness rather than writing into a user episode.
                code='''from pathlib import Path
import sys
from kampung import cli
from kampung.model import plan
ep=Path(sys.argv[1])
cli.episode=lambda ignored:ep
plan(ep)
raise SystemExit(cli.main(["review","--episode","static_proof"]))
'''
                r=subprocess.run([sys.executable,'-c',code,folder],cwd=ROOT,text=True,capture_output=True)
                self.assertEqual(r.returncode,0,r.stderr)
                result=json.loads(r.stdout)
                self.assertFalse(result['warnings'])
                groups=result['set_activity']['views'][0]['groups']
                self.assertEqual([g['id'] for g in groups],['grain','drinks','greens'] if active else ['grain'])
                self.assertTrue(all(any(e['candidate'] for e in g['evidence']) for g in groups))
                self.assertFalse(result['set_activity']['circulation'])
                self.assertIn('Lived-in place',(ep/'build/review.md').read_text())

    def test_invalid_evidence_room_scope_and_separate_functions(self):
        with TemporaryDirectory() as folder:
            ep=Path(folder);_,w,t=seed(ep)
            broken=deepcopy(w)
            broken[0]['set_activity']['groups'][0]['evidence'][0]['part']='unbuilt'
            write(ep/'worlds.json',broken)
            with self.assertRaisesRegex(ValueError,'unknown named part'):load(ep)
            broken=deepcopy(w)
            broken[0]['set_activity']['groups'][1]['evidence']=[dict(object='lapak_beras')]
            write(ep/'worlds.json',broken)
            with self.assertRaisesRegex(ValueError,'cannot be counted'):load(ep)
            broken=deepcopy(w)
            broken[1]['set_activity']['keep_clear']=['wrong_lane']
            write(ep/'worlds.json',broken)
            with self.assertRaisesRegex(ValueError,'actual path IDs'):load(ep)
            write(ep/'worlds.json',w)
            t['shots'][0]['activity_view']['expects']=['stock']
            write(ep/'treatment.json',t)
            with self.assertRaisesRegex(ValueError,'this picture’s world'):load(ep)

    def test_wrong_camera_and_low_geometry_on_clear_access_raise_different_flags(self):
        with TemporaryDirectory() as folder:
            ep=Path(folder);seed(ep)
            p,c,w,t=load(ep)
            wrong=deepcopy(t)
            for key in wrong['shots'][0]['camera']:key['look']=[-7.,1.,-6.]
            flags,_=set_activity.audit(p,c,w,wrong)
            self.assertIn('ACTIVITY_EVIDENCE_OUT_OF_FRAME',{a['code'] for a in flags})
            bad=deepcopy(w)
            o=next(o for o in bad['bengkel_gang']['objects'] if o['id']=='motor_pelanggan')
            o['at']=[.49,6.20]
            flags,report=set_activity.audit(p,c,bad,t)
            self.assertIn('ACTIVITY_ACCESS_BLOCKED',{a['code'] for a in flags})
            self.assertIn('motor_pelanggan',{a['object'] for a in report['circulation']})
            self.assertTrue(all(a['part'] for a in report['circulation']))

    def test_motorbike_same_ground_and_measurement_as_actor(self):
        with TemporaryDirectory() as folder:
            ep=Path(folder);seed(ep)
            _,cast,worlds,_=load(ep)
            w=World(worlds['bengkel_gang'])
            bike=w.objects['motor_pelanggan']
            rows=[v for part in set_activity.geometry(w,dict(object=bike['id']),0.) for v in part]
            disk=w.objects[bike['id']]['parts'][0]
            source=disk['points']
            diameter=max(p[1] for p in source)-min(p[1] for p in source)
            self.assertAlmostEqual(diameter,.526,places=3)
            self.assertAlmostEqual(min(q[1] for q in rows),w.path_support(tuple(bike['at'])),places=3)
            self.assertLess(max(q[1] for q in rows),.72*cast['raka']['height'])
            self.assertGreater(max(q[0] for q in rows)-min(q[0] for q in rows),1.75)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL')
    def test_real_picture_comes_from_objects_not_metadata(self):
        with TemporaryDirectory() as folder:
            ep=Path(folder);seed(ep)
            p,c,w,t=load(ep)
            without=deepcopy(w)
            for key in without:without[key].pop('set_activity')
            bare=ep/'bare';bare.mkdir();seed(bare,False)
            pb,cb,wb,tb=load(bare)
            def render(pp,people,sets,tr):
                with Renderer(pp,people,sets,treatment=tr) as r:
                    return [np.asarray(r.frame(shot,1.10,i*2+1.10,(450,800))).astype(np.int16)
                            for i,shot in enumerate(tr['shots'])]
            full=render(p,c,w,t)
            redo=render(p,c,without,t)
            baseline=render(pb,cb,wb,tb)
            for a,b,n in zip(full,redo,baseline):
                self.assertTrue(np.array_equal(a,b))
                self.assertGreater(np.count_nonzero(np.max(np.abs(a-n),axis=2)>12),2000)
