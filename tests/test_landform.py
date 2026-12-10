"""The opt-in geography is validated and consumed by the actual KitKampung CLI."""
import contextlib
import io
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from examples import bentang_alam as demo
from kampung import cli, place
from kampung.camera import Camera
from kampung.landform import Landform, Terrain
from kampung.landform_art import water, wet_mask
from kampung.model import load, write
from kampung.render import Renderer
from kampung.style import json_read, palette
from kampung.world import World


class Geography(unittest.TestCase):
    def test_triangles_and_support_agree_and_reject_cliff(self):
        h=Terrain(dict(x=[0,4],z=[1,5],heights=[[0,1.2],[.3,1.4]]))
        for pts,_,_ in h.faces:
            x,y,z=(sum(t)/3 for t in zip(*pts))
            self.assertAlmostEqual(h.height((x,z)),y)
        self.assertEqual(h.height((50.,60.)),0.)
        with self.assertRaisesRegex(ValueError,'max_grade'):
            Terrain(dict(x=[0,4],z=[1,5],heights=[[0,6],[0,0]],max_grade=.62))
        world=World(demo.mountain())
        self.assertGreater(world.path_support((.45,11.1)),world.path_support((-.65,6.25))+.75)
        self.assertTrue(any(p.center[1]>.2 for p in world.cover.patches))

    def test_water_mask_exactly_clips_reflections_and_ripples(self):
        for spec in (demo.river(),demo.lake()):
            w=World(spec);body=w.landform.water
            c=Camera(324,576,(.1,2.6,-3.1),(.2,1.4,15.8),.5,.47)
            p=palette('rimba_day')
            def draw(t):
                pic=Image.new('RGB',(c.width,c.height),(71,52,42))
                water(pic,c,p,body,w,t,.23)
                return np.asarray(pic)
            one,two,again=draw(0.),draw(1.6),draw(0.)
            mask=np.asarray(wet_mask((c.width,c.height),c,body))>0
            self.assertTrue(np.any(mask) and np.any(~mask))
            self.assertTrue(np.array_equal(one,again))
            self.assertFalse(np.any(one[~mask]!=np.array([71,52,42])))
            self.assertGreater(np.count_nonzero(np.any(one[mask]!=two[mask],axis=1)),100)
            self.assertTrue(all(not body.contains(p.center[::2]) for p in w.cover.patches))
            self.assertTrue(all(body.shore(p.center[::2])>=p.radius+.13-1e-6 for p in w.cover.patches))

    def test_bridge_contact_and_no_invisible_crossing(self):
        w=World(demo.river())
        b=w.landform.bridge
        w.landform.validate_world(w.data)
        self.assertAlmostEqual(w.path_support(b.xz(.5)),b.rise)
        self.assertAlmostEqual(w.path_support(b.xz(0.)),0.)
        self.assertAlmostEqual(w.path_support(b.xz(1.)),0.)
        self.assertGreater(b.point(.5)[1]-w.landform.water.level,.7)
        self.assertTrue(w.landform.wet(b.xz(.5)))
        self.assertIsNone(b.support(b.xz(.5,b.half+.14)))
        with self.assertRaisesRegex(ValueError,'crosses open water'):
            w.landform.travel_check(b.xz(.5,b.half+.14),'actor')
        ar=demo.river()['landform']
        ar['bridge']['ends'][0]=[-.1,7.86]
        with self.assertRaisesRegex(ValueError,'dry ground'):
            Landform(ar)
        ar=demo.river()['landform']
        ar['bridge']['rise']=.28
        with self.assertRaisesRegex(ValueError,'clearance'):
            Landform(ar)

    def test_boat_free_stage_and_mutated_world_coordinates(self):
        a=demo.river()['landform']['water']
        a['heading']=90.;a['origin']=[2.,7.]
        w=Landform(dict(water=a)).water
        self.assertTrue(w.contains(w.point(8.,.25)))
        self.assertFalse(w.contains(w.point(8.,1.2)))
        bad=deepcopy(a);bad['sections'][2]['along']=bad['sections'][1]['along']
        with self.assertRaisesRegex(ValueError,'stations'):
            Landform(dict(water=bad))
        bad=demo.lake()['landform']['water']
        bad['outline'][2],bad['outline'][7]=bad['outline'][7],bad['outline'][2]
        with self.assertRaisesRegex(ValueError,'convex'):
            Landform(dict(water=bad))
        both=demo.lake(True)
        self.assertIsNotNone(World(both).landform.terrain)
        both['landform']['terrain']['heights'][4]=[.22]*6
        with self.assertRaisesRegex(ValueError,'below'):
            w=World(both)
            w.landform.validate_world(both)

    def test_cli_normal_and_variation_are_two_distinct_real_scenes(self):
        with TemporaryDirectory() as t:
            root=Path(t)
            photos=[]
            for variation in (False,True):
                ep=root/('variation' if variation else 'first')
                def call(*args):
                    f=io.StringIO()
                    with patch('kampung.cli.episode',return_value=ep),contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                        r=cli.main([args[0],'--episode','test',*args[1:]])
                    self.assertEqual(r,0,f.getvalue())
                    return f.getvalue()
                call('init')
                demo.author(ep,variation)
                call('plan')
                r=json_read(ep/'build/plan.json')
                self.assertEqual(r['frames'],306)
                text=call('review')
                self.assertIn('landform',text)
                p,a,w,s=load(ep)
                self.assertEqual({x['context'] for x in place.inventory(w).values()},{'mountain','river','lake'})
                render=Renderer(p,a,w,treatment=s)
                photos.append([render.frame(s['shots'][n],.67,.67,(200,356)) for n in (1,3,5)])
                if not variation:
                    tr=json_read(ep/'treatment.json')
                    tr['shots'][0]['actors'][0]['path'][1]['at']=[1.1,5.3]
                    write(ep/'treatment.json',tr)
                    with self.assertRaisesRegex(ValueError,'crosses open water'):
                        load(ep)
            self.assertTrue(all(np.count_nonzero(np.any(np.asarray(a)!=np.asarray(b),axis=2))>900
                                for a,b in zip(*photos)))

if __name__=='__main__':
    unittest.main()
