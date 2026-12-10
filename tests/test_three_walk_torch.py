"""Ground-relative observer motion, native grip and a real depth-shadow regression."""
from copy import deepcopy
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np

from examples.three_walking_torch import fixture
from examples.continuity_rehearsal import box,prop
from kampung import pov,pov_walk,take
from kampung.camera import Camera
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.three_backend import ThreeFrames
from kampung.world import World


def props():
    c,w,t=fixture()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_night','captions':'off'}
    return p,{i['id']:i for i in c},{w['id']:w},t


def sample(s,w,c,t):
    v=take.view(1080,1920,s,t,w,c,t)
    hs=pov.hands(s,v,t,w,take.grip(s,v,t,w,c,t))
    return v,pov_walk.light(s,v,t,w,hs)


class TorchWalkTests(TestCase):
    def test_world_travel_interpolates_supported_ground_without_step_shake(self):
        p,c,world,t=props()
        s=t['shots'][0];w=World(world[s['world']])
        pov_walk.verify(s,w,c,p['fps'])
        a=pov.viewer(s);height=c[a['id']]['height']
        camera=[sample(s,w,c,j*.25)[0] for j in range(32)]
        self.assertGreater(math.dist(camera[0].eye[::2],camera[-1].eye[::2]),5.75)
        self.assertGreater(camera[-1].eye[1]-camera[0].eye[1],.15)
        for v in camera:
            self.assertAlmostEqual(v.eye[1]-w.path_support(v.eye[::2],continuous=True),.94*height,delta=.009)
        broken=deepcopy(s);broken['actors'][0]['step_m']=.31
        # A different distance/cadence has no influence on the camera.
        other=[sample(broken,w,c,j*.25)[0] for j in range(32)]
        self.assertEqual([v.eye for v in camera],[v.eye for v in other])
        self.assertEqual(camera[-1].eye,camera[-4].eye)

    def test_barrel_origin_meets_cone_direction_and_authored_mark(self):
        p,c,world,t=props()
        s=t['shots'][0];w=World(world[s['world']])
        v,low=sample(s,w,c,.90)
        mid,root=sample(s,w,c,3.08)
        after,mark=sample(s,w,c,6.40)
        self.assertLess(low['axis'][1],-.25)
        self.assertLess(root['axis'][0],-.40)
        self.assertGreater(mark['axis'][0],.08)
        for b in (low,root,mark):
            self.assertAlmostEqual(math.dist(b['origin'],b['body']),.121,places=6)
            self.assertAlmostEqual(math.hypot(*b['axis']),1.,places=6)
        self.assertEqual(sample(s,w,c,6.4),sample(s,w,c,6.4))
        self.assertEqual(mark,sample(s,w,c,7.25)[1])
        self.assertGreater(mark['power'],.75)

    def test_normal_loader_rejects_walk_without_motion_staged_pose_or_wrong_backend(self):
        p,c,world,t=props()
        s=t['shots'][0]
        validate('treatment',t)
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);(ep/'story.md').write_text('# Walk')
            for k,v in [('project',p),('cast',list(c.values())),('worlds',list(world.values())),('treatment',t)]:
                write(ep/(k+'.json'),v)
            load(ep)
            changed=deepcopy(t);a=changed['shots'][0]['actors'][0]
            a['acting'][0]['act']='idle'
            write(ep/'treatment.json',changed)
            with self.assertRaisesRegex(ValueError,'actual walk path'):load(ep)
            changed=deepcopy(t)
            changed['shots'][0]['pov']['hands'][0]['beam_walk']['keys'][1]['t']=.05
            write(ep/'treatment.json',changed)
            with self.assertRaisesRegex(ValueError,'aim keys'):load(ep)
            write(ep/'treatment.json',t)
            simple=dict(id=s['world'],objects=[next(o for o in list(world.values())[0]['objects'] if o['id']=='patok_terbalik')],
                        handheld=list(world.values())[0]['handheld'])
            write(ep/'worlds.json',[simple]);write(ep/'project.json',{**p,'renderer':'legacy'})
            with self.assertRaisesRegex(ValueError,'requires project.renderer: threejs'):load(ep)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_off_axis_camera_sees_real_shadow_not_screen_overlay(self):
        light=dict(body=(.10,.85,.379),origin=(.10,.85,.50),axis=(0.,0.,1.),
                   power=.82,reach=9.,angle=15.,visible=1.,color='#394843')
        screen=prop('braced_board',[.1,5.],[
            box('room_material','#624838',[-1.35,.04,-.081],[1.35,2.41,.081])])
        block=prop('light_stop',[.1,2.02],[
            box('panel','#484c47',[-.20,0.,-.09],[.20,1.62,.09])])
        c=Camera(300,534,(-2.0,1.14,.10),(.1,.85,4.919),.74,.46)
        u,v=(round(x) for x in c.point((.10,.85,4.919)))
        t=dict(id='wide',world='test',type='wide',actors=[],pov=dict(walk={}))
        p=palette('rimba_night')
        def frame(ob,beam):
            runner=ThreeFrames()
            try:
                w=World(dict(id='test',objects=ob))
                return np.asarray(runner.frame(t,w,c,p,{},0.,0.,None,{},0.,{}, {},walk_light=beam))
            finally:runner.close()
        lit=frame([screen],light)
        occluded=frame([screen,block],light)
        dark=frame([screen,block],dict(light,power=0.))
        def region(a):return a[v-7:v+8,u-7:u+8].astype(np.float32)
        self.assertGreater(float(np.mean(region(lit)-region(dark))),32.)
        self.assertLess(float(np.max(np.abs(region(occluded)-region(dark)))),3.)
        # Some of the environment still catches light next to the silhouette.
        self.assertGreater(float(np.max(occluded.astype(float)-dark)),25.)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_real_walk_decode_frames_have_local_ground_light_and_marker(self):
        p,c,w,t=props(); s=t['shots'][0]
        with Renderer(p,c,w,treatment=t) as r:
            early=np.asarray(r.frame(s,.62,.62,(300,534)))
            end=np.asarray(r.frame(s,6.77,6.77,(300,534)))
            self.assertTrue(np.array_equal(end,np.asarray(r.frame(s,6.77,6.77,(300,534)))))
        warm=lambda f:(f[:,:,0]>145)&(f[:,:,1]>100)&(f[:,:,2]<135)
        self.assertGreater(np.count_nonzero(warm(early)[279:390,80:210]),500)
        self.assertGreater(np.count_nonzero(warm(end)[200:270,100:210]),400)
