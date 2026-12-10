"""Hard bounds, clock repeatability and real WebGL occlusion for dry gust props."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np
from examples import three_wind_story
from examples.demo import cam
from examples.continuity_rehearsal import box
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.weather import check_timeline
from kampung.world import World


def demo_project(**options):
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day',
            'fps':24,'captions':'off',**options}


def world(debris=True):
    _,src,_=three_wind_story.stage(debris)
    return World(src)


class DryGustTests(TestCase):
    def test_calm_shuffle_lift_settle_and_no_reset_on_reseek(self):
        d=world().debris
        ground=lambda q: q[1]-d.world.path_support((q[0],q[2]))
        a=d.frame(0.); b=d.frame(2.25); c=d.frame(6.9)
        self.assertEqual(a,d.frame(.6))
        self.assertEqual(len(b),38)
        self.assertGreater(sum(ground(q)>.25 for q in b),16)
        self.assertGreater(b[-1][0]-a[-1][0],1.2)
        self.assertLess(abs(b[-1][2]-a[-1][2]),.42)
        self.assertGreater(max(abs(b[-1][j]) for j in (3,5)),.25) # tumble without camera
        self.assertTrue(all(0.<=ground(q)<.012 for q in c))
        self.assertTrue(all(ground(q)>=0 for t in (1.13,1.39,1.65,2.21,3.19,4.10,5.35) for q in d.frame(t)))
        self.assertEqual(c,d.frame(80.))
        self.assertEqual(b,d.frame(2.25))
        self.assertEqual(b,world().debris.frame(2.25))

    def test_reversed_heading_moves_other_way_and_calm_profile_does_not_lift(self):
        _,src,_=three_wind_story.stage();s=src['weather']
        s['direction']=-90.
        w=World(src);d=w.debris
        a=d.frame(0.)[-1];b=d.frame(2.25)[-1]
        self.assertLess(b[0],a[0]-.45)
        s['keys']=[{'t':0.,'strength':.07}]
        d=World(src).debris
        self.assertEqual(d.frame(0.)[-1][:3],d.frame(2.25)[-1][:3])

    def test_closed_room_water_and_shelter_block_sources_and_crossings(self):
        from examples import bentang_alam
        _,spec,_=three_wind_story.stage()
        spec['weather']['debris']['sources']=[{'kind':'paper','at':next(o['at'] for o in spec['objects'] if o['id']=='rumah_papan')}]
        with self.assertRaisesRegex(ValueError,'open dry ground'):World(spec)
        _,related,_=bentang_alam.stage()
        r=deepcopy(related[1]);lake=World(r).landform.water
        center=np.mean(lake.outline,axis=0).tolist()
        r['weather']={'profile':'wind','debris':{'window':[0,2],'sources':[{'kind':'paper','at':center}]}}
        with self.assertRaisesRegex(ValueError,'open dry ground'):World(r)
        w=world();d=w.debris
        h=next(iter(w.neighbors.values()))
        self.assertFalse(d.free(h.x,h.floor+.45,h.z,.12))
        self.assertFalse(d.free(w.decks[0].x,w.decks[0].floor+.09,w.decks[0].z,.12))
        for t in np.arange(0.,6.9,.074):
            self.assertTrue(all(d.free(q[0],q[1],q[2],p.margin) for p,q in zip(d.parts,d.frame(t))))

    def test_contract_and_failures_in_cli_loader(self):
        c,w,t=three_wind_story.stage()
        validate('worlds',[w])
        old=deepcopy(w);old['weather']['profile']='overcast'
        with self.assertRaisesRegex(ValueError,'wind or storm'):World(old)
        too=deepcopy(w)
        too['weather']['debris']['sources'][0]['count']=34
        too['weather']['debris']['sources'][1]['count']=16
        with self.assertRaisesRegex(ValueError,'48 loose pieces'):World(too)
        late=deepcopy(w);late['weather']['debris']['window']=[15.,18.]
        with self.assertRaisesRegex(ValueError,'does not overlap picture'):check_timeline({late['id']:late},t,24)
        with TemporaryDirectory() as td:
            e=Path(td)
            for k,v in [('project',demo_project()),('cast',c),('worlds',[w]),('treatment',t)]:write(e/(k+'.json'),v)
            (e/'story.md').write_text('# Wind')
            load(e)
            # No unrelated native layout or geometry to mask the renderer error.
            flat=dict(id=w['id'],objects=[],weather=deepcopy(w['weather']))
            write(e/'worlds.json',[flat]);write(e/'project.json',demo_project(renderer='legacy'))
            with self.assertRaisesRegex(ValueError,'weather.debris requires'):load(e)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_same_scene_depth_occludes_real_loose_paper_not_overlay(self):
        # Facing +Z, the paper is exactly behind a small solid gate;
        # reverse shot observes the very same world point unobstructed.
        blocker=dict(id='low_gate',kind='authored',at=[0.,3.],
            parts=[box('plane','#6c6049',[-.43,0.,-.08],[.43,1.25,.08])])
        _,_,t=three_wind_story.stage()
        w=dict(id='yard',extent=18.,objects=[blocker],weather=dict(profile='wind',strength=0.,
            debris=dict(window=[0,2],sources=[dict(kind='paper',at=[0.,4.],size=.28,color='#cbb085')])))
        bare=deepcopy(w);bare['weather'].pop('debris')
        ref=t['shots'][0]
        front={**ref,'world':'yard','camera':[cam(0.,[0.,.90,-.8],[0.,.5,4.],.51,.45)]}
        rear={**ref,'world':'yard','camera':[cam(0.,[0.,.99,8.],[0.,.45,4.],.51,.45)]}
        def views(spec):
            with Renderer(demo_project(),{}, {'yard':spec},treatment={'shots':[front,rear],'audio':[]}) as r:
                return [np.asarray(r.frame(s,.5,.5,(270,480))) for s in (front,rear)]
        a,b=views(w);a0,b0=views(bare)
        self.assertTrue(np.array_equal(a,a0))
        delta=np.max(np.abs(b.astype(int)-b0.astype(int)),axis=2)
        self.assertGreater(np.count_nonzero(delta>12),32)
