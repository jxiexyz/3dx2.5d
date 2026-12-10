"""Independent room recipes, anchored art and WebGL evidence."""
from copy import deepcopy
import math
import os
from unittest import TestCase,skipUnless
import numpy as np

from examples.three_room_story import scene
from kampung import bilik,composition,set_direction
from kampung.model import validate
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World
from kampung.zoom import view

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def project():
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day'}

class SetDirectionTests(TestCase):
    def test_bilik_rotated_room_props_stay_on_their_actual_floor(self):
        for material,yaw in [('timber',-9.),('bilik',34.)]:
            with self.subTest(material=material):
                _,src,_=scene(angle=yaw,material=material)
                validate('worlds',[src])
                w=World(src); h=w.decks[0]; table=w.objects['meja_jahit']
                self.assertAlmostEqual(table['_world_origin'][1],h.floor)
                self.assertNotEqual(tuple(table['at']),(.95,.50))
                self.assertEqual(tuple(round(x,4) for x in h.inverse(*table['at'])),(.95,.50))
                for piece in table['parts']:
                    for p in composition.source_points(piece):
                        x,y,z=composition.transform(w,table,p,piece,0.)
                        self.assertTrue(h.inside((x,y,z)))
                light=w.window_lights[0]
                u,y,v=light['center']
                self.assertAlmostEqual(h.inverse(u,v)[0],h.hw)
                self.assertAlmostEqual(math.hypot(*light['inward']),1.)
                self.assertLess(light['ray'][1],0.)

    def test_reject_set_objects_at_entrance_or_a_fake_or_closed_window(self):
        _,src,_=scene()
        a=deepcopy(src);a['window_lights'][0]['center']=.2
        with self.assertRaisesRegex(ValueError,'exact existing open window'):World(a)
        a=deepcopy(src);a['objects'][0]['timber']['windows'][0]['state']='shuttered'
        with self.assertRaisesRegex(ValueError,'exact existing open window'):World(a)
        a=deepcopy(src)
        next(p for p in a['objects'] if p['id']=='bangku_dekat')['at']=[0.,-1.75]
        with self.assertRaisesRegex(ValueError,'doorway clear'):World(a)

    def test_depth_probe_uses_real_world_and_reports_unsupported_choices(self):
        cast,w,t=scene();people={a['id']:a for a in cast}
        warnings,rows=set_direction.audit(project(),people,{w['id']:w},t)
        self.assertFalse(warnings)
        self.assertGreater(len(rows),1)
        for r in rows:
            m,a,b=[k['depth'] for k in r['anchors']]
            self.assertLess(m+.22,a);self.assertLess(a+.22,b)
        a=deepcopy(t)
        a['shots'][1]['set_view']['near'],a['shots'][1]['set_view']['deep']=a['shots'][1]['set_view']['deep'],a['shots'][1]['set_view']['near']
        warnings,_=set_direction.audit(project(),people,{w['id']:w},a)
        self.assertIn('SET_DEPTH_ORDER',{q['code'] for q in warnings})

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_real_open_window_light_adds_pixels_without_changing_shell(self):
        for material in ('timber','bilik'):
            with self.subTest(material=material):
                cast,w,t=scene(material=material)
                c={a['id']:a for a in cast}
                dark=deepcopy(w);dark.pop('window_lights')
                s=t['shots'][1]
                def frame(world):
                    with Renderer(project(),c,{world['id']:world},treatment=t) as r:
                        return np.asarray(r.frame(s,1.0,2.667,(270,480),subtitles=False))
                light=frame(w)
                base=frame(dark)
                d=light.astype('int32')-base.astype('int32')
                self.assertGreater(np.count_nonzero(d.max(axis=2)>7),300)
                # No whole-frame gain; most of the enclosed set is untouched.
                self.assertLess(np.count_nonzero(d.max(axis=2)>7),light.shape[0]*light.shape[1]*.36)
                self.assertTrue(np.array_equal(light[:20],base[:20]))

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_breeze_keeps_room_fixed_and_changes_world_through_the_opening(self):
        cast,w,t=scene();c={a['id']:a for a in cast}
        s={**t['shots'][1],'camera':t['shots'][1]['camera'][:1],'actors':[]}
        world=World(w)
        cam=view(270,480,s,0.,world,c,1.667)
        deck=world.decks[0]; o=next(x for x in bilik.openings(deck) if x.side=='right')
        panel=cam.polygon(bilik.rectangle(deck,o.side,*o.spans,o.bottom,o.top))
        xs,ys=zip(*panel);l,r=max(0,round(min(xs))),min(270,round(max(xs)));lo,hi=max(0,round(min(ys))),min(480,round(max(ys)))
        self.assertGreater((r-l)*(hi-lo),400)
        with Renderer(project(),c,{w['id']:w},treatment=t) as renderer:
            def at(elapsed):return np.asarray(renderer.frame(s,.50,elapsed,(270,480),subtitles=False))
            a=at(2.0);b=at(3.4)
            self.assertGreater(np.count_nonzero(np.max(np.abs(a[lo:hi,l:r].astype(int)-b[lo:hi,l:r].astype(int)),axis=2)>4),12)
            self.assertTrue(np.array_equal(a[:35],b[:35]))
            self.assertTrue(np.array_equal(a,at(2.0)))
