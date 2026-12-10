"""Continuous picture mechanics, independent beat timing and camera-relative grip regression."""
from copy import deepcopy
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np
from kampung import pov,take,zoom
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World
from examples import three_take_story
from examples.demo import person,pos,behaviour


def setup(which):
    a,w,t=which()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24}
    return p,{s['id']:s for s in a},{w['id']:w},t


def c(s,w,cast,t):
    return zoom.view(1080,1920,s,t,w,cast,t)


class ContinuousTakeTests(TestCase):
    def test_single_path_continuity_perspective_and_stationary_lens_endpoints(self):
        project,cast,world,t=setup(three_take_story.exterior)
        s=t['shots'][0]; w=World(world[s['world']])
        take.verify(s,w,cast,24,0.)
        # Meet the authored keys, with no velocity jump at any internal mark.
        for k in s['camera'][1:-1]:
            a=k['t'];dt=.0002
            v0,v1,v2=[c(s,w,cast,b) for b in (a-dt,a,a+dt)]
            self.assertEqual(tuple(k['eye']),v1.eye)
            for p0,p1,p2 in ((v0.eye,v1.eye,v2.eye),(v0.look,v1.look,v2.look)):
                v=lambda x,y:tuple((i-j)/dt for i,j in zip(x,y))
                self.assertLess(math.dist(v(p1,p0),v(p2,p1)),.028)
            self.assertAlmostEqual((v1.lens-v0.lens)/dt,(v2.lens-v1.lens)/dt,delta=.005)
        a,b=c(s,w,cast,0.),c(s,w,cast,3.45)
        self.assertGreater(math.dist(a.eye,b.eye),3.9)
        world_at=take.aim(s,w,cast,s['take']['stages'][0]['target'],a,0.,0.)
        self.assertLess(a.depth(world_at),1.0)
        self.assertGreater(math.dist(b.eye,world_at),4.5)
        entries=take.cues(project,cast,world,t)
        self.assertEqual(entries[s['id']][0]['cue_time'],4.25)
        warnings,audit=take.audit(project,cast,world,t,entries)
        self.assertFalse(warnings)
        self.assertEqual(audit[0]['camera'],'one C1 perspective path; no sub-edits')

    def test_phone_stages_world_grip_does_not_follow_the_new_sightline(self):
        p,cast,world,t=setup(three_take_story.phone)
        s=t['shots'][0];w=World(world[s['world']])
        take.verify(s,w,cast,24,0.)
        self.assertEqual(take.cues(p,cast,world,t)[s['id']][0]['cue_time'],2.125)
        frame0=c(s,w,cast,0.)
        middle=c(s,w,cast,2.59)
        after=c(s,w,cast,3.167)
        self.assertLess(math.dist(frame0.eye,after.eye),.015)
        self.assertEqual(frame0.eye,c(s,w,cast,1.2).eye)
        self.assertLess(frame0.look[1],frame0.eye[1]-.7)
        self.assertGreater(after.look[1],after.eye[1])
        grip0=take.grip(s,frame0,0.,w,cast,0.)
        grip1=take.grip(s,middle,2.59,w,cast,2.59)
        self.assertEqual(grip0.basis,grip1.basis)
        start=pov.hands(s,frame0,0.,w,grip0)[0]
        down=pov.hands(s,middle,2.59,w,grip1)[0]
        self.assertLess(down.point(0,0)[1],start.point(0,0)[1]-.06)
        self.assertGreater(middle.point(down.point(0,0))[1],1540)
        self.assertFalse(pov.hands(s,after,3.167,w,take.grip(s,after,3.167,w,cast,3.167)))
        p_mark=take.aim(s,w,cast,s['take']['stages'][2]['target'],after,3.167,0.)
        self.assertLess(math.dist(after.point(p_mark),(626.4,858.24)),.01)

    def test_protected_early_frame_late_cue_and_missing_word_fail_before_render(self):
        p,cast,world,t=setup(three_take_story.phone)
        s=t['shots'][0]
        s['camera'][0]['look']=[1.24,2.1,11.1]
        with self.assertRaisesRegex(ValueError,'before its cue'):take.cues(p,cast,world,t)
        p,cast,world,t=setup(three_take_story.exterior)
        s=t['shots'][0]
        s['captions'][0]['words'][0]['t']=4.5
        with self.assertRaisesRegex(ValueError,'at/after its cue'):take.cues(p,cast,world,t)
        del s['captions'][0]['words']
        with self.assertRaisesRegex(ValueError,'explicit word time'):take.cues(p,cast,world,t)

    def test_line_offsets_and_actual_gaze_instead_of_named_metadata_only(self):
        p,cast,world,t=setup(three_take_story.exterior)
        s=t['shots'][0];w=World(world[s['world']])
        spec=dict(kind='line',id='place_vo',offset=.25)
        schedule=[dict(id='place_vo',first_frame=96,end_frame_exclusive=155)]
        self.assertEqual(take.cue_time(spec,s,24,0.,None,schedule)[0],4.25)
        self.assertEqual(take.cue_time(spec,s,24,0.,
            dict(lines=[dict(id='place_vo',shot=s['id'],start=4.,end=6.)]),())[0],4.25)
        s['take']['stages'][4]['target']=dict(kind='prop',id='pita_gang',part='pita_lilit')
        s['take']['stages'][4]['cue']=dict(kind='gaze',actor='raka',action=1)
        a=person('raka',[pos(0.,.05,2.40)],behaviour(0.,'idle','front'),
                  dict(t=4.07,act='look',face='front',target='pita_gang',glance=-25.))
        a.update(heading=-22.,contact='terrain')
        a['id']=next(iter(cast))
        s['take']['stages'][4]['cue']['actor']=a['id'];s['actors']=[a]
        self.assertTrue(take.cues(p,cast,world,t))
        a['acting'][-1].pop('glance')
        with self.assertRaisesRegex(ValueError,'head must visibly turn'):take.cues(p,cast,world,t)

    def test_schema_and_normal_model_reject_bad_camera_owner(self):
        p,cast,world,t=setup(three_take_story.phone)
        s=t['shots'][0]
        validate('treatment',t)
        with TemporaryDirectory() as td:
            dest=Path(td);(dest/'story.md').write_text('# One held look')
            for k,v in [('project',p),('cast',list(cast.values())),('worlds',list(world.values())),('treatment',t)]:
                write(dest/(k+'.json'),v)
            load(dest)
            s['camera'][1]['ease']='hold'
            write(dest/'treatment.json',t)
            with self.assertRaisesRegex(ValueError,'hard hold is a jump'):load(dest)
            del s['camera'][1]['ease']
            s['zoom']=dict(start=0.,end=3.,to_lens=.73,target=dict(kind='prop',id='pelita_teras'))
            write(dest/'treatment.json',t)
            with self.assertRaisesRegex(ValueError,'cannot combine'):load(dest)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_real_portrait_frame_phone_lowers_and_practical_headline_appears(self):
        p,cast,world,t=setup(three_take_story.phone)
        p['palette']='rimba_night'
        s=t['shots'][0]
        with Renderer(p,cast,world,treatment=t) as r:
            a=np.asarray(r.frame(s,1.,1.,(270,480)))
            b=np.asarray(r.frame(s,4.2,4.2,(270,480)))
            again=np.asarray(r.frame(s,1.,1.,(270,480)))
        self.assertTrue(np.array_equal(a,again))
        # Cool bright screen saturates a large connected reading area only first.
        cool=lambda f:(f[:,:,0]>176)&(f[:,:,1]-f[:,:,0]>10)&(f[:,:,2]>155)
        self.assertGreater(np.count_nonzero(cool(a)[150:350]),4500)
        self.assertLess(np.count_nonzero(cool(b)[150:350]),8)
        warm=lambda f:(f[:,:,0]>184)&(f[:,:,1]>108)&(f[:,:,2]<125)
        self.assertGreater(np.count_nonzero(warm(b)[202:232,145:175]),55)
        self.assertLess(np.count_nonzero(warm(a)[202:232,145:175]),8)
