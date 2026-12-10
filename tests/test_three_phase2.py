"""The Three.js bridge uses shared metric poses, collision clearances and scene clocks."""
from copy import deepcopy
from math import dist
import os
from unittest import TestCase, skipUnless

from PIL import ImageChops

from examples import bentang_alam, bilik_story, continuity_rehearsal, door_story, movement, weather_story
from kampung import door, hand_continuity, three_geometry
from kampung.character_art import joints
from kampung.cut_sound import clock
from kampung.render import Renderer
from kampung.style import ROOT, json_read, palette
from kampung.three_backend import check_slice
from kampung.world import World
from kampung.zoom import view


def shot_maps(people,w,t,fps=30):
    return {x['id']:x for x in people}, {w['id']:w}, clock(t['shots'],fps)[0]


class PhaseTwoTests(TestCase):
    def test_real_bilik_surfaces_and_pitched_closed_weave(self):
        world=World(bilik_story.world())
        scene=three_geometry.geometry(world,palette('rimba_night'))
        cloth=[x[:3] for x in scene['surface'] if len(x)>2 and x[2] is not None]
        self.assertTrue(scene['architecture'])
        self.assertGreater(len(cloth),16)
        stage=world.decks[0]
        for panel,_,uv in cloth:
            self.assertEqual((len(panel),len(uv)),(4,4))
            pts=[stage.inverse(pt[0],pt[2]) for pt in panel]
            # No front-wall weave faces in the real entry opening.
            if all(abs(v+stage.hd)<.005 for _,v in pts):
                self.assertFalse(abs(sum(u for u,_ in pts)/4)<stage.doorway
                                 and sum(pt[1] for pt in panel)/4-stage.floor<1.8)

    def test_handle_and_ik_use_same_frame_after_cut(self):
        cast,w,t=door_story.fixture()
        cast,raw,offset=shot_maps(cast,w,t)
        runtime=World(w)
        track=door.Track(t,30,{w['id']:runtime})
        a,b,c=t['shots']
        samples=[(a,1.16),(b,1.6),(c,.0)]
        states=[]
        leaf,=runtime.doors.values()
        for s,local in samples:
            elapsed=offset[s['id']][0]/30+local
            states.append(track.sample(runtime,s,elapsed)[0][leaf.stage.source['id']][0])
        self.assertEqual(states[0],0.)
        self.assertGreater(states[1],0.)
        self.assertLess(states[1],78.)
        self.assertEqual(states[2],78.)
        elapsed=offset[b['id']][0]/30+1.6
        leaves,hands=track.sample(runtime,b,elapsed)
        surfaces=three_geometry.movement(runtime,palette('rimba_night'),elapsed,leaves,{})
        angle,press=leaves[leaf.stage.source['id']]
        handle=leaf.handle(angle,'outside',press)
        self.assertLess(min(dist(a,handle) for face,_ in surfaces['surface'] for a in face),.045)
        c=view(1080,1920,b,1.6,runtime,cast,elapsed)
        actor=b['actors'][0]
        rig,_,_=joints(runtime,cast[actor['id']],actor,1.6,c)
        hand_continuity.assign(rig,rig['height'],hands[actor['id']])
        self.assertLess(dist(rig['hands'][0],handle),hand_continuity.CONTACT_TOLERANCE)

    def test_tracked_prop_is_skipped_in_static_and_uses_exact_moved_position(self):
        cast,w,t,_,_=continuity_rehearsal.fixture()
        cast,raw,offset=shot_maps(cast,w,t)
        runtime=World(w);track=hand_continuity.Track(t,30,raw)
        cut=t['shots'][1];time=offset[cut['id']][0]/30+.6
        moved,hand=track.sample(runtime,cut,time)
        self.assertEqual(tuple(moved['lampu_genggam']['_world_origin']),(-.09,.94,6.26))
        self.assertTrue(hand['lila'])
        p=palette('rimba_night')
        a=three_geometry.geometry(runtime,p)
        b=three_geometry.geometry(runtime,p,moved)
        skip={repr(f) for f in a['surface']}-{repr(f) for f in b['surface']}
        dyn=three_geometry.movement(runtime,p,time,{},moved)
        self.assertTrue(skip)
        self.assertFalse(skip & set(map(repr,dyn['surface'])))
        self.assertTrue(dyn['surface'])

    def test_dry_route_and_roots_and_water_limit(self):
        cast,worlds,all_shots=bentang_alam.stage()
        w=worlds[-1];s=all_shots[-2]
        runtime=World(w)
        geo=three_geometry.geometry(runtime,palette(s['palette']))
        check_slice(s,runtime,{x['id']:x for x in cast},None)
        self.assertTrue(geo['upland'])
        self.assertGreater(len(geo['terrain']),len(runtime.landform.terrain.faces))
        self.assertTrue(geo['tufts'])
        tree=next(o for o in w['objects'] if o['kind']=='tree')
        self.assertAlmostEqual(geo['plantBase'][tree['id']],runtime.path_support(tree['at']))
        self.assertGreater(geo['plantBase'][tree['id']],0.)
        wet=World(worlds[0])
        check_slice(all_shots[0],wet,{x['id']:x for x in cast},None)
        self.assertEqual(three_geometry.geometry(wet,palette('rimba_day'))['water']['patches'],
                         wet.landform.water.patches)

    def test_weather_segments_stop_outside_roof(self):
        _,w,shots,info=weather_story.data()
        world=World(w[-1]);ex=shots[-2]
        t=info['trigger']+.10
        c=view(1080,1920,ex,0.,world,{},t)
        wet=three_geometry.weather(world,c,t)
        self.assertGreater(len(wet['rain']),20)
        self.assertGreater(wet['cloud'],.50)
        self.assertGreater(wet['flash'],.70)
        self.assertEqual(len(wet['bolt']),10)
        for a,b,_ in wet['rain']:
            self.assertFalse(world.weather.sheltered(a))
            self.assertFalse(world.weather.sheltered(b))

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires verified Chromium WebGL2')
    def test_actual_webgl_wood_reverse_props_bilik_seat_weather_and_slope(self):
        p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs'}
        def run(cast,worlds,t,marks,fps=30):
            w={a['id']:a for a in worlds};c={a['id']:a for a in cast}
            offsets,_=clock(t['shots'],fps)
            with Renderer({**p,'fps':fps},c,w,treatment=t) as r:
                def render(i,s):
                    k=t['shots'][i]
                    return r.frame(k,s,offsets[k['id']][0]/fps+s,(180,320),subtitles=False)
                frames=[render(*m) for m in marks]
                self.assertIsNone(ImageChops.difference(frames[0],render(*marks[0])).getbbox())
                self.assertTrue(all(x.width==180 and x.height==320 for x in frames))
                self.assertTrue(all(ImageChops.difference(a,b).getbbox() for a,b in zip(frames,frames[1:])))
        cast,w,t=door_story.fixture()
        run(cast,[w],t,[(1,.1),(1,1.6),(2,.50)])
        cast,w,t,_,_=continuity_rehearsal.fixture()
        run(cast,[w],t,[(0,2.13),(1,.62),(3,.95)])
        run(bilik_story.CAST,[bilik_story.world()],dict(shots=bilik_story.plots()),[(0,.6),(4,.65)])
        cast,ws,shots=movement.author()
        run(cast,ws,dict(shots=shots[:1]),[(0,.23),(0,1.78),(0,3.90)])
        cast,ws,shots,info=weather_story.data()
        run(cast,ws,dict(shots=shots),[(0,.7),(1,.7),(4,1.19),(5,.7)],24)
        cast,ws,shots=bentang_alam.stage()
        run(cast,ws,dict(shots=shots[-2:]),[(0,.48),(0,1.6),(1,.67)],24)
