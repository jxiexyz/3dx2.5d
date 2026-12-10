import copy
import math
import unittest

import numpy as np
from kampung import door,earth,pov
from kampung.camera import Camera
from kampung.character_art import joints
from kampung.hand_continuity import assign
from kampung.model import validate
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.world import World
from kampung.zoom import view
from examples.door_story import fixture

def make(day=False):
    cast,world,treat=fixture(day)
    P=dict(json_read(ROOT/'configs/campaign.json'),palette='rimba_day' if day else 'rimba_night')
    return P,{o['id']:o for o in cast},world,treat

class DoorsAndEarthTest(unittest.TestCase):
    def test_complete_published_input_contract_both_hands_swing_directions(self):
        for day in (False,True):
            P,C,W,T=make(day)
            validate('worlds',[W]);validate('cast',list(C.values()));validate('treatment',T)
            world=World(W)
            door.verify(P,C,T,{W['id']:world},{W['id']:W})
            leaf=next(iter(world.doors.values()))
            self.assertEqual((leaf.side,leaf.swing),(-1,-1) if day else (1,1))

    def test_hinge_stationary_and_a_true_closed_aperture_blocks_ray(self):
        P,C,W,T=make()
        w=World(W);l=next(iter(w.doors.values()))
        self.assertEqual(l.point(0,0,.86),l.point(78,0,.86))
        a=l.stage.point(.36,l.stage.floor+1.,-l.stage.hd-1)
        b=l.stage.point(.36,l.stage.floor+1.,-l.stage.hd+1)
        self.assertTrue(l.blocks(0,a,b))
        self.assertFalse(l.blocks(78,a,b))
        self.assertEqual(pov.solid_between(w,a,b,{l.stage.source['id']:(0.,0.)}),l.stage.source['id']+'/leaf')
        self.assertIsNone(pov.solid_between(w,a,b,{l.stage.source['id']:(78.,0.)}))

    def test_absolute_motion_holds_across_picture_cut(self):
        P,C,W,T=make()
        w=World(W);track=door.Track(T,30,{W['id']:w});l=next(iter(w.doors.values()))
        pivot=track.offsets['balik'][0]
        self.assertEqual(track.at(w,l,pivot-1)[0],78.)
        self.assertEqual(track.at(w,l,pivot)[0],78.)
        # Timeline is not derived from camera or from the order of rendered frames.
        values=[track.at(w,l,j)[0] for j in (240,0,198,0,240)]
        self.assertEqual(values[0],values[-1]);self.assertEqual(values[1],values[3])
        self.assertTrue(0<values[2]<78)

    def test_full_contact_matches_actual_arm_on_each_active_frame(self):
        P,C,W,T=make()
        w=World(W);track=door.Track(T,30,{W['id']:w});count=0
        who='danu';s=T['shots'][1];base,n,_=track.offsets[s['id']]
        for k in range(n):
            t=k/30.;elapsed=(base+k)/30.
            leaves,actors=track.sample(w,s,elapsed)
            if who not in actors:continue
            pose,*_=joints(w,C[who],s['actors'][0],t,view(450,800,s,t,w,C,elapsed))
            assign(pose,pose['height'],actors[who])
            for hand,(target,weight) in actors[who].items():
                if weight>=.999:
                    count+=1
                    self.assertLess(math.dist(pose['hands'][hand],target),door.CONTACT_TOLERANCE)
        self.assertGreater(count,60)

    def test_closed_trajectory_rejected_before_render(self):
        P,C,W,T=make()
        w=World(W);T.pop('doors')
        with self.assertRaisesRegex(ValueError,'solid door leaf'):
            door.verify(P,C,T,{W['id']:w},{W['id']:W})

    def test_wrong_side_and_substitution_rejected(self):
        P,C,W,T=make();w=World(W)
        row=T['doors'][0]['actions'][0]
        row['by']['face']='inside'
        with self.assertRaisesRegex(ValueError,'out of reach|reaches through'):
            door.verify(P,C,T,{W['id']:w},{W['id']:W})
        two={'danu':{0:((0,0,0),1.)}}
        with self.assertRaisesRegex(ValueError,'tracked prop'):
            door.merge(copy.deepcopy(two),two,T['shots'][0])

    def test_invalid_edit_mark_and_time(self):
        P,C,W,T=make();w=World(W)
        T['doors'][0]['actions'][0]['start']['t']=.712
        with self.assertRaisesRegex(ValueError,'exact elapsed frame'):
            door.Track(T,30,{W['id']:w})

    def test_lit_rooms_change_with_actual_door_not_hidden_title(self):
        P,C,W,T=make();closed=copy.deepcopy(T);closed.pop('doors')
        a=Renderer(P,C,{W['id']:W},treatment=T)
        b=Renderer(P,C,{W['id']:W},treatment=closed)
        shot=T['shots'][-1];elapsed=sum(round(x['duration']*30)/30 for x in T['shots'][:-1])
        x=np.asarray(a.frame(shot,0.,elapsed,(180,320)),int)
        y=np.asarray(b.frame(shot,0.,elapsed,(180,320)),int)
        delta=np.abs(x-y).max(axis=2)
        self.assertGreater(np.count_nonzero(delta>12),280)
        self.assertLess(np.count_nonzero(delta>12),x.shape[0]*x.shape[1]//4)

    def test_material_warm_dim_at_night_and_damp_is_not_blue(self):
        P,C,W,T=make()
        k=W['earth_material'];day=palette('rimba_day');night=palette('rimba_night')
        dry=earth.tone({**k,'damp':0.},day)
        wet=earth.tone({**k,'damp':1.},day)
        dark=earth.tone(k,night)
        self.assertTrue(dry[0]>dry[1]>dry[2])
        self.assertLess(sum(wet),sum(dry));self.assertLess(sum(dark),sum(dry))
        x,z=np.linspace(-5,5,120),np.linspace(-2,3,120)
        self.assertTrue(np.array_equal(earth.field(x,z,k),earth.field(x,z,k)))
        self.assertLess(float(np.max(np.abs(earth.field(x+.01,z,k)-earth.field(x,z,k)))),.045)
        self.assertFalse(np.array_equal(earth.field(x,z,k),earth.field(x,z,{**k,'seed':4})))

    def test_ground_pixels_change_but_the_sky_does_not(self):
        P,C,W,T=make();s=T['shots'][0];w=World(W)
        raw=copy.deepcopy(W);raw.pop('earth_material')
        R=lambda ww:np.asarray(Renderer(P,C,{W['id']:ww},treatment=T).frame(s,1.5,1.5,(180,320)),int)
        a,b=R(W),R(raw)
        self.assertTrue(np.array_equal(a[:31],b[:31]))
        self.assertGreater(np.count_nonzero(np.abs(a[-70:,:,0]-b[-70:,:,0])>8),520)

if __name__=='__main__':unittest.main()
