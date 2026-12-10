import copy
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from kampung import ground_cover,place
from kampung.cli import init
from kampung.model import load,plan,validate
from kampung.camera import Camera
from kampung.render import Renderer
from kampung.world import World
from examples.ground_cover_story import make,author


class GroundCover(unittest.TestCase):
    def test_contexts_approve_ground_geometry_in_normal_cli_plan(self):
        for context in ('home_yard','garden','cemetery'):
            with self.subTest(context=context),tempfile.TemporaryDirectory() as temp:
                ep=Path(temp)/'example';init(ep);author(ep,context)
                report=plan(ep)
                self.assertEqual(len(report['timeline']),2)
                _,_,w,_=load(ep)
                source=next(iter(w.values()))
                validate('worlds',[source])
                self.assertGreater(len(World(source).cover.patches),4)

    def test_supports_and_tufts_match_the_same_metric_world(self):
        for context in ('home_yard','garden','cemetery'):
            _,d,_=make(context);w=World(d)
            u=copy.deepcopy(d);u.pop('ground_cover')
            before=World(u)
            self.assertGreater(len(w.cover.patches),0)
            self.assertEqual(w.cover.patches,World(d).cover.patches)
            _,_,t=make(context)
            a,b=[Camera.at(1080,1920,s['camera'],.9) for s in t['shots']]
            self.assertTrue(any(a.point(p.center)!=b.point(p.center) for p in w.cover.patches))
            for patch in w.cover.patches:
                self.assertTrue(w.cover.allows(patch.center[::2],patch.radius))
                for x,y,z in [patch.center,*[v for ring in patch.rings for v in ring],
                              *[v for v,_,_ in patch.tufts]]:
                    self.assertTrue(w.cover.allows((x,z)))
                    self.assertAlmostEqual(y-.003,before.path_support((x,z)))
                    self.assertEqual(before.path_support((x,z)),w.path_support((x,z)))
            for p in d.get('paths',[]):
                for q in p['points']:self.assertFalse(w.cover.allows(q))
            for d0 in w.decks:
                self.assertFalse(w.cover.allows(d0.point(0.,0.,d0.base)[::2]))
            for zone in w.cover.blocks:
                self.assertFalse(w.cover.allows(zone[0]))

    def test_small_grass_does_not_recolor_protected_cemetery_access(self):
        actors,world,t=make('cemetery');w={world['id']:world};qs=t['shots']
        p=dict(width=270,height=480,palette='rimba_day',captions='off')
        rw=Renderer(p,{},w,treatment=t)
        d=copy.deepcopy(world);d.pop('ground_cover')
        rn=Renderer(p,{},{world['id']:d},treatment=t)
        for s in qs:
            x=rw.frame(s,.77,.77);y=rn.frame(s,.77,.77)
            delta=np.any(np.array(x)!=np.array(y),axis=-1)
            self.assertGreater(delta.sum(),140)
            self.assertLess(delta.sum(),x.width*x.height*.14)
            c=Camera.at(x.width,x.height,s['camera'],.77)
            tested=0
            for z in np.linspace(6.,16.6,24):
                pix=c.point((.05,.023,float(z)))
                if pix and 2<int(pix[0])<x.width-2 and 2<int(pix[1])<x.height-2:
                    self.assertFalse(delta[int(pix[1]),int(pix[0])])
                    tested+=1
            self.assertGreater(tested,1)

    def test_shape_errors_and_explicit_density_zero(self):
        _,d,t=make('garden')
        err=copy.deepcopy(d);err['ground_cover']['regions']=[[[0,0],[1,1],[1,0],[0,1]]]
        with self.assertRaisesRegex(ValueError,'convex'):World(err)
        a=copy.deepcopy(d);a['ground_cover']['density']=0.
        b=copy.deepcopy(d);b.pop('ground_cover')
        params=dict(width=160,height=288,palette='rimba_day',captions='off')
        rows=[Renderer(params,{}, {w['id']:w},treatment=t) for w in (a,b)]
        self.assertEqual(rows[0].frame(t['shots'][0],1.,1.).tobytes(),
                         rows[1].frame(t['shots'][0],1.,1.).tobytes())
