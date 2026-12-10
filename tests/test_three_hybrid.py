"""Picture tests for original painted actors, water and remaining opt-in migration."""
from copy import deepcopy
import base64
from io import BytesIO
from math import dist
import os
from unittest import TestCase, skipUnless

import numpy as np
from PIL import Image,ImageChops

from examples import bentang_alam, movement, pov_story, three_hybrid_walk
from examples.narrative_rehearsals import trail
from kampung import ghost, ghost_stage, pov, three_geometry
from kampung.character_art import joints
from kampung.render import Renderer
from kampung.style import ROOT, json_read, palette
from kampung.three_backend import apparition, check_slice
from kampung.three_illustration import draw_hybrid, view_mix
from kampung.world import World
from kampung.zoom import view

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def maps(c, w):
    return {x['id']:x for x in c}, {x['id']:x for x in w}

def project(**kwargs):
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs',**kwargs}


class HybridTests(TestCase):
    def test_fractional_angle_blends_are_smooth_and_keep_observed_view(self):
        for k in (-180, -153,-136,-49,-15,0,24,49,116,136,179):
            paint=view_mix(k)
            self.assertAlmostEqual(sum(w for _,w in paint),1.)
        self.assertEqual(view_mix(0), (('front',1.),))
        self.assertEqual(view_mix(94), (('right',1.),))
        self.assertEqual(view_mix(172), (('rear',1.),))
        self.assertEqual(view_mix(-94), (('left',1.),))
        self.assertEqual(view_mix(49), (('front',.5),('right',.5)))
        self.assertLess(abs(view_mix(48.999)[0][1]-view_mix(49.001)[0][1]),.001)

    def test_actor_packet_contains_depth_and_same_foot_origin(self):
        cast,worlds,t=three_hybrid_walk.fixture()
        world=World(worlds[0]); s=t['shots'][0]; a=s['actors'][0]; tm=3.25
        c=view(360,640,s,tm,world,{x['id']:x for x in cast},tm)
        rig,_,_=joints(world,cast[0],a,tm,c)
        packet=draw_hybrid(world,cast[0],a,c,palette('rimba_night'),tm)
        self.assertEqual(rig['hip'],packet['anchor'])
        self.assertGreater(packet['space'][1]-packet['space'][0],.08)
        self.assertTrue(packet['ink'] and packet['depthMap'])
        for foot in packet['shadow']:
            u,y,v=foot['center']
            self.assertAlmostEqual(y,world.path_support((u,v))+.008)

    def test_shared_bridge_pier_under_surface_and_dry_landings(self):
        c,w,s=bentang_alam.stage()
        river=World(w[0]);d=river.landform.bridge; water=river.landform.water
        geometry=three_geometry.geometry(river,palette('rimba_day'))
        pts=[a for row in geometry['surface'] for a in row[0]]
        middle=d.point(.5)
        self.assertEqual(d.support(middle[::2]),middle[1])
        self.assertFalse(water.contains(d.a))
        self.assertFalse(water.contains(d.b))
        self.assertGreater(middle[1]-water.level,.22)
        self.assertTrue(any(water.contains(a[::2]) and abs(a[1]-(water.level-.015))<1e-5 for a in pts))
        self.assertEqual(geometry['water']['flow'],water.flow)
        lake=World(w[1])
        self.assertEqual(three_geometry.geometry(lake,palette('rimba_day'))['water']['flow'],0.)

    def test_apparition_stage_never_adds_full_plate_before_peak(self):
        cast,w,s,_,_,_=trail()
        world=World(w); c={a['id']:a for a in cast};s=s[2]
        a=s['actors'][0];d=c[a['id']]
        v=view(360,640,s,.2,world,c,.2)
        hidden={**a,'apparition':{'stage':'hidden'}}
        self.assertIsNone(apparition(world,d,hidden,v,palette('rimba_night'),.2,.2,True))
        show=apparition(world,d,a,v,palette('rimba_night'),.2,.2,True)
        self.assertGreater(show['size'][1],d['height'])
        self.assertEqual(show['anchor'][2],ghost.anchors(world,d,a,.2,.2)['base'][2])
        self.assertFalse(ghost_stage.presentation(a,3.0,True)[0])

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_foreground_renders_smaller_real_actor_matte_than_without_it(self):
        cast,worlds,t=three_hybrid_walk.fixture()
        empty=deepcopy(worlds)
        empty[0]['objects']=[o for o in empty[0]['objects'] if o['id']!='penanda_jalur']
        empty[0]['setting']['cues']=[]
        s=t['shots'][0]
        def coverage(world,ts):
            c,w=maps(cast,world)
            with Renderer(project(palette='rimba_night'),c,w,treatment=t) as r:
                actual=r.frame(s,ts,ts,(180,320),subtitles=False)
                control=r.frame({**s,'actors':[]},ts,ts,(180,320),subtitles=False)
                d=np.asarray(ImageChops.difference(actual,control))
                return (d[60:220].max(axis=2)>7).sum()
        self.assertGreater(coverage(worlds,.32),180)  # Real torso, not just contact shadow.
        self.assertGreater(coverage(worlds,6.15),180)
        self.assertLess(coverage(worlds,2.65),coverage(empty,2.65)*.80)

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_crop_size_changes_upload_current_art_not_stale_front(self):
        people,worlds,t=three_hybrid_walk.fixture()
        cast,w=maps(people,worlds)
        s=t['shots'][0];a=s['actors'][0];rg=World(worlds[0]); seen=[]
        with Renderer(project(palette='rimba_night'),cast,w,treatment=t) as r:
            for clock in (.37,4.43,6.31):
                c=view(410,728,s,clock,rg,cast,clock)
                q,_,_=joints(rg,people[0],a,clock,c)
                packet=draw_hybrid(rg,people[0],a,c,palette('rimba_night'),clock)
                expected=np.asarray(Image.open(BytesIO(base64.b64decode(packet['ink']))))
                observed=np.asarray(r.frame(s,clock,clock,(410,728)).crop(packet['box']))
                opaque=expected[:,:,3]>252
                self.assertGreater(opaque.sum(),2500)
                error=np.abs(expected[opaque,:3].astype(float)-observed[opaque]).mean()
                self.assertLess(error,4.,(clock,q['view'],error))
                seen.append(q['view'])
        self.assertEqual(seen,['front','left','rear'])

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_real_bed_and_torch_in_browser(self):
        p=project(palette='rimba_night')
        cast,worlds,shots=movement.author(); c,w=maps(cast,worlds)
        with Renderer(p,c,w,treatment=dict(shots=shots)) as r:
            s=shots[1]
            a=r.frame(s,.35,.35,(180,320))
            b=r.frame(s,2.3,2.3,(180,320))
            self.assertTrue(ImageChops.difference(a,b).getbbox())
        cast,world,shots=pov_story.setup(); c,w=maps(cast,[world]);s=shots[2]
        with Renderer(p,c,w,treatment=dict(shots=shots)) as r:
            camera=view(180,320,s,1.,r.worlds[world['id']],c,1.)
            holds=pov.hands(s,camera,1.,r.worlds[world['id']])
            self.assertTrue(three_geometry.receivers(r.worlds[world['id']],pov.lights(holds,r.worlds[world['id']])))
            dark=deepcopy(s)
            # Keep the same held flashlight and view, change only its beam.
            dark['pov']['hands'][0].pop('beam')
            a=r.frame(s,1.,1.,(180,320),subtitles=False)
            b=r.frame(dark,1.,1.,(180,320),subtitles=False)
            self.assertGreater(np.count_nonzero(np.asarray(ImageChops.difference(a,b))>15),40)

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_water_ripple_and_geometry_survive_seeks(self):
        c,worlds,s=bentang_alam.stage();cast,w=maps(c,worlds)
        with Renderer(project(),cast,w,treatment=dict(shots=s)) as r:
            q=s[3]
            # Lock the camera and omit actors to isolate actual local water animation.
            fixed={**q,'camera':[q['camera'][0]],'actors':[]}
            def at(t):return r.frame(fixed,t,t,(180,320))
            a=at(.2);b=at(1.5)
            self.assertTrue(ImageChops.difference(a,b).getbbox())
            self.assertFalse(ImageChops.difference(a,at(.2)).getbbox())
            self.assertTrue(r.three.page.evaluate('typeof window.renderPicture==="function"'))
