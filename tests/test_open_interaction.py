"""Whole local components, ownership, real grip solve and board/route constraints."""
from copy import deepcopy
from math import dist, degrees
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
import os

from examples.three_open_interactions import carry, ride
from kampung import character_art, composition, hand_continuity, model, ride as riding
from kampung.camera import Camera
from kampung.motion import distance
from kampung.render import Renderer
from kampung.world import World


def load(build, revise=None):
    p,c,w,t,comps=build()
    if revise:revise(p,c,w,t,comps)
    with TemporaryDirectory() as d:
        ep=Path(d); (ep/'story.md').write_text('Measured interaction test.',encoding='utf-8')
        for k,v in (('project',p),('cast',c),('worlds',w),('treatment',t),
                    ('components',{'schema_version':1,'components':comps})):
            model.write(ep/(k+'.json'),v)
        return model.load(ep)


def pose(w,c,shot,t,hands):
    a=shot['actors'][0]
    c0=Camera.at(1080,1920,shot['camera'],t)
    m=character_art.joints(w,c[a['id']],a,t,c0)[0]
    return hand_continuity.assign(m,m['height'],hands[a['id']])


class OpenInteraction(TestCase):
    def test_hand_driver_keeps_actual_wrist_on_socket_through_reverse(self):
        p,c,ws,s=load(carry);w=World(ws['yard']);track=hand_continuity.Track(s,p['fps'],ws,c)
        first=s['shots'][0];second=s['shots'][1]
        f00=track.sample(w,first,0)[0]['lantern_a']
        last=track.sample(w,second,71/24)[0]['lantern_a']
        self.assertAlmostEqual(f00['_world_origin'][1],.881)
        self.assertAlmostEqual(last['_world_origin'][1],.881)
        self.assertAlmostEqual(last['_world_origin'][2],6.55)
        origins=[]
        for i in range(14,64):
            cut=0 if i<36 else 1
            here=s['shots'][cut]
            objects,hands=track.sample(w,here,i/24)
            m=pose(w,c,here,(i-36*cut)/24,hands)
            ob=objects['lantern_a'];origins.append(ob['_world_origin'])
            target=composition.transform(w,ob,ob['_component']['sockets']['handle']['at'])
            self.assertLess(dist(m['hands'][1],target),1e-6)
        self.assertGreater(dist(origins[0],origins[-1]),1.12)
        self.assertLess(max(dist(a,b) for a,b in zip(origins,origins[1:])),.10)
        # Same state, opposite cameras: handedness and measured origin do not change.
        alternate={**second,'camera':first['camera']}
        self.assertEqual(track.sample(w,second,1.5)[0],track.sample(w,alternate,1.5)[0])

    def test_wrong_socket_unreachable_and_buried_carried_object_stop_plan(self):
        def wrong(_p,_c,_w,t,_k):t['continuity']['props'][0]['grips'][0]['socket']='missing'
        with self.assertRaisesRegex(ValueError,'unknown named grip'):load(carry,wrong)
        def out(_p,_c,_w,t,_k):
            for q in t['shots'][0]['actors'][0]['path']:q['at'][0]-=.56
        with self.assertRaisesRegex(ValueError,'jumps|out of reach|passes through'):load(carry,out)
        def buried(_p,_c,_w,t,_k):t['continuity']['props'][0]['carry_height']=-.26
        with self.assertRaisesRegex(ValueError,'supporting box'):load(carry,buried)
        def duplicate(_p,_c,w,t,_k):
            second=deepcopy(w[0]['instances'][0]);second['id']='also_lamp';w[0]['instances'].append(second)
            follow=deepcopy(t['continuity']['props'][0]);follow['prop']='also_lamp'
            t['continuity']['props'].append(follow)
        with self.assertRaisesRegex(ValueError,'one hand cannot grip two props'):load(carry,duplicate)

    def test_same_ride_binding_works_on_two_actual_profiles_and_reverse(self):
        snapshots=[]
        for small in (False,True):
            p,c,ws,t=load(lambda:ride(small));w=World(ws['yard'])
            track=riding.Track(t,p['fps'],ws,c);row=t['rides'][0]
            _,a0,_=track.sample(w,t['shots'][0],.12,.12)
            self.assertNotIn('_mount',a0['actors'][0])
            v,t1,l=track.sample(w,t['shots'][0],1.,1.)
            v0=t1['actors'][0]
            m=pose(w,c,t1,1.,l)
            self.assertGreater(max(m['heel_y'])-min(m['heel_y']),.10)
            self.assertLess(dist(v['rideable']['at'],row['route'][0]['at']),1e-8)
            for j,start in ((0,0),(1,2.),(2,86/24)):
                s=t['shots'][j]; sec=(1.83 if not j else .45)
                moved,inside,grip=track.sample(w,s,sec,start+sec)
                ship=moved['rideable'];actor=inside['actors'][0]
                m=pose(w,c,inside,sec,grip)
                q=actor['_mount']['points']
                self.assertLess(abs((m['hip'][1]-q['seat'][1])-.028*m['height']),1e-6)
                for i,tag in enumerate(('left','right')):
                    self.assertLess(dist(m['hands'][i],q[f'hand_{tag}']),1e-6)
                    foot=(m['feet'][i][0],m['heel_y'][i],m['feet'][i][2])
                    self.assertLess(dist(foot,q[f'foot_{tag}']),1e-6)
                for x,y,z in actor['_ride_ground']:
                    self.assertLess(abs(y-w.path_support((x,z),continuous=True)),.01)
                part=next(p for p in ship['parts'] if p['id']==row['wheels'][0]['parts'][0])
                self.assertAlmostEqual(part['turn'][0]['deg'],
                                       degrees(distance(row['route'],start+sec)/row['wheels'][0]['radius_m']))
            a=track.sample(w,t['shots'][1],38/24,86/24);b=track.sample(w,t['shots'][2],0.,86/24)
            self.assertEqual(a[0],b[0]);self.assertEqual(a[2],b[2])
            snapshots.append(b[1]['actors'][0]['_mount']['points'])
        self.assertNotEqual(*snapshots)

    def test_rejects_moving_vehicle_while_loading_bad_mount_and_conflict(self):
        def moving(_p,_c,_w,t,_k):t['rides'][0]['route'][1]['at'][1]+=.5
        with self.assertRaisesRegex(ValueError,'park through'):load(lambda:ride(False),moving)
        def socket(_p,_c,_w,t,_k):t['rides'][0]['mounts']['hand_left']='typo'
        with self.assertRaisesRegex(ValueError,'unknown measured'):load(lambda:ride(False),socket)
        def swap(_p,_c,_w,t,_k):
            g=t['rides'][0]['mounts'];g['foot_left'],g['foot_right']=g['foot_right'],g['foot_left']
        with self.assertRaisesRegex(ValueError,'left/right'):load(lambda:ride(False),swap)
        def wrong_heading(_p,_c,_w,t,_k):t['rides'][0]['route'][-1]['at'][1]=4.
        with self.assertRaisesRegex(ValueError,'continuous forward'):load(lambda:ride(False),wrong_heading)
        def walking(_p,_c,_w,t,_k):t['shots'][1]['actors'][0]['acting'][0]['act']='walk'
        with self.assertRaisesRegex(ValueError,'no other full-body pose'):load(lambda:ride(False),walking)
        def too_far(_p,_c,_w,t,c):
            for mark in c[0]['sockets']:
                if mark['id'].startswith('hand'):
                    mark['at'][2]+=.46
                    next(part for part in c[0]['parts'] if part['id']==mark['part'])['points']=[
                      [a,b,z+.46] for a,b,z in next(part for part in c[0]['parts']
                                                  if part['id']==mark['part'])['points']]
        with self.assertRaisesRegex(ValueError,'out of reachable arm length'):load(lambda:ride(False),too_far)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_native_pose_root_is_consumed_not_a_validation_only_latch(self):
        p,c,w,t=load(lambda:ride(True))
        from PIL import ImageChops
        s=t['shots'][1]
        with Renderer(p,c,w,treatment=t) as r:
            a=r.frame(s,.8,2.8,(432,768))
            self.assertEqual(a.size,(432,768))
            self.assertEqual(a.tobytes(),r.frame(s,.8,2.8,(432,768)).tobytes())
        with Renderer(p,c,w,treatment={'shots':t['shots']}) as still:
            b=still.frame(s,.8,2.8,(432,768))
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
