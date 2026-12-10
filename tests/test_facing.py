import math
import tempfile
import unittest
from pathlib import Path
from kampung.camera import Camera
from kampung.character_art import joints
from kampung.cli import init
from kampung.facing import MAX_GLANCE,rig_state,wrap,check_actor
from kampung.model import load,plan,write
from kampung.review import issues
from kampung.style import json_read
from kampung.world import World
from examples.rimba_story import author,CAST,WORLD

def entry(t,act,**kw):return dict(t=t,act=act,face='front',**kw)
def point(t,x,z):return dict(t=t,at=[x,z])
def body(path,*ev,**kw):return dict(id='lira',path=path,acting=list(ev),**kw)
def cam(az=0.):
    a=math.radians(az)
    return Camera(1080,1920,(math.sin(a)*6.,1.6,3.+math.cos(a)*6.),(0.,1.3,3.),.69,.47)
def stub():return dict(id='flat',extent=35,objects=[])
def distance(a,b):return math.dist(a,b)

class DirectionLogicTests(unittest.TestCase):
    def setUp(self):
        self.design=CAST[0]
        self.world=World(stub())
    def m(self,a,t,az=180.):return joints(self.world,self.design,a,t,cam(az))[0]
    def test_backward_glance_is_relative_bounded_and_cannot_turn_body_or_feet(self):
        a=body([point(0,0.,3.)],entry(0,'idle'),entry(.4,'look',glance=32),heading=0.)
        before,after=[self.m(a,t) for t in (.3,.82)]
        self.assertAlmostEqual(before['body_yaw'],after['body_yaw'])
        self.assertEqual(before['feet'],after['feet'])
        self.assertAlmostEqual(wrap(after['head_yaw']-after['body_yaw']),32.)
        self.assertLessEqual(abs(wrap(after['head_yaw']-after['body_yaw'])),MAX_GLANCE)
        recovered=self.m(dict(a,acting=a['acting']+[entry(.9,'idle')]),1.15)
        self.assertAlmostEqual(recovered['head_yaw'],recovered['body_yaw'])
    def test_camera_reverse_switches_visible_view_not_actual_body(self):
        a=body([point(0,0.,3.)],entry(0,'idle'),heading=0.)
        ab=self.m(a,.45,0.);ba=self.m(a,.45,180.)
        self.assertEqual(ab['view'],'front');self.assertEqual(ba['view'],'rear')
        self.assertEqual(ab['body_yaw'],ba['body_yaw'])
        self.assertEqual(ab['feet'],ba['feet'])
    def test_walk_uses_physical_route_even_if_hint_is_front(self):
        a=body([point(0,0.,2.7),point(1.9,.0,4.7)],
            entry(0,'walk',glance=-24.),heading=175.)
        m=self.m(a,.9)
        self.assertAlmostEqual(m['body_yaw'],0.)
        self.assertAlmostEqual(m['head_yaw'],-24.)
        self.assertEqual(m['view'],'rear')
        self.assertNotEqual(m['head_view'],'front')
    def test_profile_look_is_not_a_reverse_of_its_torso(self):
        a=body([point(0,0.,3.)],entry(0,'idle'),entry(.2,'look',glance=29),
               heading=90.)
        p=self.m(a,.7)
        self.assertEqual(p['view'],'right')
        self.assertIn(p['head_view'],('right','rear','front'))
        self.assertLessEqual(abs(wrap(p['head_yaw']-p['body_yaw'])),32.)
    def test_one_foot_loaded_and_real_steps_in_about_face(self):
        a=body([point(0,0.,3.)],entry(0,'idle'),entry(.5,'turn',turn_to=180,turn_seconds=1.41),heading=0.)
        motion=[self.m(a,.5+i/55.) for i in range(80)]
        self.assertGreater(abs(wrap(motion[-1]['body_yaw']-motion[0]['body_yaw'])),155.)
        self.assertTrue(all(any(row['planted']) for row in motion))
        for row in motion:
            self.assertLessEqual(abs(wrap(row['head_yaw']-row['body_yaw'])),MAX_GLANCE+1e-6)
            self.assertTrue(all(abs(y)<1e-6 for y,ok in zip(row['heel_y'],row['planted']) if ok))
        for k in (0,1):
            self.assertTrue(any(not fr['planted'][k] for fr in motion))
            peak=max(distance(a['feet'][k],b['feet'][k]) for a,b in zip(motion,motion[1:]))
            self.assertLess(peak,.057)
        for a,b in zip(motion,motion[1:]):
            self.assertLess(abs(wrap(b['body_yaw']-a['body_yaw'])),5.)
    def test_support_contact_survives_a_seated_glance(self):
        w=stub();w['objects']=[dict(id='kursi',kind='chair',at=[0.,4.],dimensions=[.55,.45,.41],yaw=0.)]
        world=World(w);anchor=[0.,3.62]
        a=body([point(0,*anchor)],dict(t=0,act='seated',face='rear',target='kursi',glance=16.))
        m,_,_=joints(world,self.design,a,.8,cam(180.))
        self.assertEqual(m['body_yaw'],-180.)
        self.assertAlmostEqual(wrap(m['head_yaw']-m['body_yaw']),16.)
        self.assertTrue(all(abs(y)<.002 for y in m['heel_y']))
    def test_no_discrete_face_switch_or_u_turn_during_walk(self):
        q=dict(id='x',duration=3.2)
        a=body([point(0,0.,2.7),point(1.9,.0,4.7)],entry(0,'walk'),dict(t=2.1,act='idle',face='rear'))
        with self.assertRaisesRegex(ValueError,'whole-body turn'):check_actor(q,a,self.design,self.world)
        a=body([point(0,0.,2.7),point(1.1,0.,4.7),point(2.7,.0,2.9)],entry(0,'walk'))
        with self.assertRaisesRegex(ValueError,'reversing'):check_actor(q,a,self.design,self.world)
    def test_changing_heading_while_moving_or_occupied_is_rejected(self):
        q=dict(id='staging',duration=2.9)
        a=body([point(0,0.,2.7),point(1.9,.0,4.7)],entry(0,'walk'),entry(.38,'turn',turn_to=100.))
        with self.assertRaisesRegex(ValueError,'settle.*step|stop walking'):check_actor(q,a,self.design,self.world)
        b=body([point(0,0.,3.7)],dict(t=0.,act='sleep',face='front',target='bed',glance=24))
        with self.assertRaisesRegex(ValueError,'beds keep'):check_actor(q,b,self.design,self.world)
        real=World(WORLD[0]);d=real.decks[0]
        q0=d.point(0.,0.,d.base+.4)
        a=body([point(0,q0[0],q0[2])],entry(0,'idle'),entry(.3,'turn',turn_to=90.))
        with self.assertRaisesRegex(ValueError,'level ground or landing'):check_actor(q,a,self.design,real)
    def test_reverse_cut_detection_in_world_not_screen_sign(self):
        a=body([point(0,0.,3.)],entry(0,'idle'),heading=0.)
        def s(id,x,heading):
            C=cam(x)
            return dict(id=id,type='wide',duration=1.2,world='flat',actors=[dict(a,heading=heading)],
             camera=[dict(t=0,eye=list(C.eye),look=list(C.look),lens=C.lens,anchor=C.anchor)])
        p=dict(fps=30,caption_limit_cps=19)
        test=lambda seq: {i['code'] for i in issues(p,{'lira':self.design},{'flat':stub()},{'shots':seq})}
        self.assertNotIn('BODY_HEADING_ACROSS_CUT',test([s('one',0,0), s('two',180,0)]))
        self.assertIn('BODY_HEADING_ACROSS_CUT',test([s('one',0,0), s('two',180,180)]))
    def test_current_pelita_cues_validate_without_a_flip(self):
        with tempfile.TemporaryDirectory() as d:
            ep=Path(d)/'pelita';init(ep);author(ep)
            p=plan(ep)
            self.assertEqual(p['frames'],415)
            self.assertEqual(issues(*load(ep)),[])
