import copy
import math
import unittest

from kampung.camera import Camera
from kampung.model import validate
from kampung.style import ROOT,json_read
from kampung.world import World
from kampung.render import Renderer
from kampung import timber,bilik,pov,editorial
from examples.timber_story import fixture

class TimberTests(unittest.TestCase):
    def setUp(self):
        people,self.data,self.treat=fixture()
        self.cast={p['id']:p for p in people}
        self.world=World(self.data)
        self.deck=self.world.decks[0]

    def test_both_episode_local_sets_validate(self):
        for day in (False,True):
            a,d,t=fixture(day)
            for k,value in [('cast',a),('worlds',[d]),('treatment',t)]:validate(k,value)
            world=World(d)
            self.assertEqual(timber.KIND,world.decks[0].source['kind'])
            for shot in t['shots']:
                bilik.check_shot(world,shot,{p['id']:p for p in a})
                timber.shot_checks(world,shot)

    def test_same_triangles_supply_ground_and_real_steps(self):
        for strip in self.world.yard.strips:
            for tri,_ in strip:
                x,y,z=(sum(p[i] for p in tri)/3 for i in range(3))
                u,observed,v=self.world.yard.point((x,y,z))
                self.assertAlmostEqual(self.world.path_support((u,v)),observed,places=6)
        d=self.deck
        def at(v):a,_,b=d.point(0,0,v);return a,b
        self.assertLess(self.world.path_support(at(d.base-.002)),.001)
        self.assertAlmostEqual(self.world.path_support(at(d.base+.002)),d.floor/d.steps)
        self.assertAlmostEqual(self.world.path_support(at(d.edge+.01)),d.floor)
        self.assertAlmostEqual(self.world.path_support(at(-d.hd+.01)),d.floor)

    def test_land_validation_bad_slope_and_flat_intersection(self):
        other=copy.deepcopy(self.data);other['yard']['sections'][1]['crown']=.54
        with self.assertRaisesRegex(ValueError,'climb'):World(other)
        other=copy.deepcopy(self.data)
        other['paths']=[dict(id='old_flat',points=[[.3,1.],[.3,7.]],width=.8)]
        with self.assertRaisesRegex(ValueError,'overlaps'):World(other)

    def test_optional_bend_moves_real_support(self):
        data=copy.deepcopy(self.data); sections=data['yard']['sections']
        sections[1]['offset']=.36
        sections[2]['offset']=1.09
        yard=World(data).yard
        self.assertAlmostEqual(yard.rows[2][2][0],1.09-sections[2]['half_width'])
        self.assertAlmostEqual(yard.support((self.deck.x+1.09,self.deck.z+self.deck.base-sections[2]['distance'])),
                               sections[2]['crown'])
        sections[0]['offset']=.1
        with self.assertRaisesRegex(ValueError,'stair toe'):World(data)

    def test_mount_uses_shell_point_visible_from_only_the_right_face(self):
        lamp=self.world.objects['pelita_serambi'];d=self.deck;m=lamp['_mount']
        x,y,z=lamp['_world_origin']
        self.assertAlmostEqual(y,d.floor+m['height'])
        self.assertAlmostEqual(d.inverse(x,z)[1],-d.hd-.235)
        front=Camera(450,800,(-.34,1.,5.),(0,1.,8.),.5,.5)
        inside=Camera(450,800,(-.34,1.75,10.),(0,1.,8.),.5,.5)
        self.assertTrue(timber.lamp_facing(d,m,front))
        self.assertFalse(timber.lamp_facing(d,m,inside))
        self.assertEqual(lamp['_world_origin'],editorial.points_for({},self.world,{},0,0,
                         dict(kind='prop',id=lamp['id']),front)[0])
        a=copy.deepcopy(self.data)
        a['objects'][1]['mount']['center']=0
        with self.assertRaisesRegex(ValueError,'overlaps a real wall opening'):World(a)

    def test_only_actual_apertures_transmit_sight(self):
        d=self.deck
        def xyz(a,y,b):return d.point(a,y+d.floor,b)
        center_out=xyz(0,1.,-d.hd-1)
        center_in=xyz(0,1.,-d.hd+1)
        wall_out=xyz(-1.28,1.,-d.hd-1)
        wall_in=xyz(-1.28,1.,-d.hd+1)
        self.assertIsNone(pov.solid_between(self.world,center_out,center_in))
        self.assertIsNotNone(pov.solid_between(self.world,wall_out,wall_in))
        a=copy.deepcopy(self.data);a['objects'][0]['timber']['door']='closed'
        other=World(a)
        self.assertIsNotNone(pov.solid_between(other,center_out,center_in))

    def test_real_entrance_passes_and_teleport_is_blocked(self):
        timber.entrance_checks(self.treat,{self.data['id']:self.world},self.cast,30)
        t=copy.deepcopy(self.treat)
        t['shots'][1]['actors'][0]['path'][0]['at'][0]+=.46
        with self.assertRaisesRegex(ValueError,'jumps'):
            timber.entrance_checks(t,{self.data['id']:self.world},self.cast,30)
        t=copy.deepcopy(self.treat);t['shots'][0]['actors']=[]
        with self.assertRaisesRegex(ValueError,'before and after'):
            timber.entrance_checks(t,{self.data['id']:self.world},self.cast,30)

    def test_reject_crossing_stairs_from_beside_them(self):
        s=copy.deepcopy(self.treat['shots'][0]);a=s['actors'][0];d=self.deck
        def at(u,v):x,_,z=d.point(u,0,v);return [x,z]
        for off in (1.27,-1.27):
            a['path']=[dict(t=0,at=at(off,d.edge-.22)),dict(t=2,at=at(off,d.edge+.22))]
            with self.assertRaisesRegex(ValueError,'stair width'):timber.shot_checks(self.world,s)
        a['path']=[dict(t=0,at=at(d.hw+.19,d.edge+.34)),dict(t=2,at=at(d.hw-.35,d.edge+.34))]
        with self.assertRaisesRegex(ValueError,'raised side'):timber.shot_checks(self.world,s)

    def test_frame_responds_to_bound_lamp_power_not_just_prose(self):
        project=json_read(ROOT/'configs/campaign.json')
        project['palette']='rimba_night'
        oth=copy.deepcopy(self.data);oth['objects'][1]['intensity']=0
        shot=self.treat['shots'][0];t=.15
        make=lambda w:Renderer(project,self.cast,{w['id']:w}).frame(shot,t,t,(360,640))
        a,b=make(self.data),make(oth)
        c=Camera.at(360,640,shot['camera'],t)
        x,y=c.point(bilik.p(self.deck,'front',-1.12,1.10))
        count=0
        for dx in range(-6,7):
            for dy in range(-6,7):
                q=(round(x+dx),round(y+dy))
                if a.getpixel(q)[0]>b.getpixel(q)[0]+4:count+=1
        self.assertGreater(count,80)
        self.assertEqual(a.getpixel((0,0)),b.getpixel((0,0)))

if __name__=='__main__':unittest.main()
