import copy
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from examples.movement import author,demo
from kampung.camera import Camera
from kampung.model import load,write,plan
from kampung.poses import MOTIONS,DURATIONS,Support,pose
from kampung.render import Renderer
from kampung.review import issues
from kampung.style import ROOT,json_read
from kampung.world import World

class PoseGeometryTests(unittest.TestCase):
    def setUp(self):
        cast,worlds,self.shots=author()
        self.design=cast[0];self.data=worlds[0];self.world=World(self.data)
    def rig(self,index,t):
        s=self.shots[index]
        return pose(self.world,self.design,s["actors"][0],t,Camera.at(1080,1920,s["camera"],t))
    def test_seat_plants_feet_and_uses_target_height(self):
        support=Support.create(self.world.objects["bangku"],self.world)
        ps=[self.rig(0,t) for t in (.02,.68,1.22,1.85,2.70,3.31,4.12)]
        for q in ps:
            self.assertTrue(all(math.dist(a,b)<.004 for a,b in zip(q["feet"],ps[0]["feet"])),q["feet"])
            self.assertTrue(all(abs(y-support.base)<.001 for y in q["heel_y"]),q["heel_y"])
        self.assertAlmostEqual(ps[3]['hip'][1],support.base+support.top+self.design['height']*.052)
        self.assertGreater(ps[0]['head'][1]-ps[3]['head'][1],.22)
        self.assertAlmostEqual(ps[0]['head'][1],ps[-1]['head'][1],places=3)
    def test_sleep_breathes_but_remains_on_mattress(self):
        a,b=[self.rig(1,t) for t in (2.15,2.81)]
        s=Support.create(self.world.objects['dipan'],self.world)
        self.assertTrue(a['closed'] and b['closed'])
        self.assertEqual(a['contact'],'mattress')
        self.assertEqual(a['hip'],b['hip']);self.assertEqual(a['feet'],b['feet'])
        self.assertAlmostEqual(a['head'][1],b['head'][1],delta=.025)
        self.assertNotEqual(a['chest'],b['chest'])
        self.assertLess(abs(a['head'][1]-a['hip'][1]),.085)
        self.assertTrue(all(y>=s.base+s.top-.001 for y in a['heel_y']))
        self.assertLess(a['head'][0],a['hip'][0]-.40)
    def test_wake_then_lower_feet_before_standing(self):
        a,b,c,d=[self.rig(1,t) for t in (2.6,4.32,5.53,6.33)]
        self.assertTrue(a['closed']);self.assertFalse(b['closed'])
        self.assertEqual(b['contact'],'mattress')
        self.assertGreater(b['head'][1]-a['head'][1],.30)
        self.assertEqual(c['contact'],'feet')
        self.assertAlmostEqual(c['heel_y'][0],0.0,places=3)
        self.assertGreater(d['hip'][1]-c['hip'][1],.23)
        self.assertTrue(all(math.dist(x,y)<.005 for x,y in zip(c['feet'],d['feet'])))
    def test_foot_transfer_clears_edge_and_does_not_teleport(self):
        s=Support.create(self.world.objects['dipan'],self.world)
        points=[self.rig(1,t/60.) for t in range(20,376)]
        for a,b in zip(points,points[1:]):
            self.assertLess(max(math.dist(q,r) for q,r in zip(a['feet'],b['feet'])),.083)
        for p in points:
            if p['contact']=='transfer':
                for x,y,z in p['feet']:
                    if abs(z-s.origin[2])<s.deep*.5-.005:
                        self.assertGreater(y,s.base+s.top-.015)
    def test_ground_variants_change_joints_without_moving_feet(self):
        a,b,c,d=[self.rig(2,t) for t in (.10,1.16,3.45,4.89)]
        for q in (b,c,d):self.assertEqual(a['feet'],q['feet'])
        self.assertGreater(a['hip'][1]-b['hip'][1],.30)
        self.assertLess(c['hands'][1][1],.24)
        self.assertGreater(d['hands'][1][1]-a['hands'][1][1],.09)
    def test_front_rear_same_chair_different_silhouette(self):
        s=copy.deepcopy(self.shots[0]);s['camera'][0].update(eye=[-1.18,1.50,5.03],look=[-1.36,.79,9.23])
        data=copy.deepcopy(self.data)
        d=next(o for o in data['objects'] if o['id']=='bangku')
        d.update(kind='chair',dimensions=[.50,.46,.45])
        p=json_read(ROOT/'configs/campaign.json')
        render=Renderer(p,{self.design['id']:self.design},{data['id']:data})
        s['captions']=[]
        s['actors'][0]['acting'][2]['face']='front'
        a=np.asarray(render.frame(s,1.85,1.85,(270,480)))
        s['actors'][0]['acting'][2]['face']='rear'
        b=np.asarray(render.frame(s,1.85,1.85,(270,480)))
        self.assertGreater(np.count_nonzero(a!=b),180)
        self.assertTrue(np.array_equal(a[:128],b[:128]))
    def test_rotated_chair_moves_shared_foot_mark(self):
        for yaw in (0.,90.):
            d=copy.deepcopy(self.data)
            d['objects'].append(dict(id='chair',kind='chair',at=[-2.,9.],dimensions=[.50,.46,.44],yaw=yaw))
            w=World(d);f=Support.create(w.objects['chair'],w)
            if yaw==0.:self.assertAlmostEqual(f.contact_mark[1],8.615)
            else:self.assertAlmostEqual(f.contact_mark[0],-1.615)

class PoseContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.ep=Path(self.tmp.name)/'motion';demo(self.ep)
        self.treat=json_read(self.ep/'treatment.json')
    def tearDown(self):self.tmp.cleanup()
    def alter(self):write(self.ep/'treatment.json',self.treat)
    def test_motion_schema_and_plan(self):
        raw=json_read(ROOT/'schemas/treatment.schema.json')
        o=raw['properties']['shots']['items']['properties']['actors']['items']['properties']['acting']['items']['properties']['act']['enum']
        self.assertTrue(set(o).issuperset(set(MOTIONS)|DURATIONS.keys()))
        self.assertEqual(plan(self.ep)['frames'],502)
        self.assertEqual(issues(*load(self.ep)),[])
    def test_invalid_anchor_reports_shared_mark(self):
        self.treat['shots'][0]['actors'][0]['path'][0]['at']=[-1.36,9.4];self.alter()
        with self.assertRaisesRegex(ValueError,'foot mark.*9.015'):load(self.ep)
    def test_bed_and_bench_are_not_interchangeable(self):
        self.treat['shots'][1]['actors'][0]['acting'][0]['target']='bangku';self.alter()
        with self.assertRaisesRegex(ValueError,'expected bed, got bench'):load(self.ep)
    def test_seat_must_be_reachable_given_height(self):
        c=json_read(self.ep/'cast.json');c[0]['height']=1.09;write(self.ep/'cast.json',c)
        with self.assertRaisesRegex(ValueError,'seat height or width'):load(self.ep)
    def test_cut_off_transition_and_illegal_pose_jump(self):
        a=self.treat['shots'][0]['actors'][0]['acting']
        saved=a[1]['seconds'];a[1]['seconds']=1.64;self.alter()
        with self.assertRaisesRegex(ValueError,'transition is cut off'):load(self.ep)
        a[1]['seconds']=saved;a[2]['act']='ready';self.alter()
        with self.assertRaisesRegex(ValueError,'previous action ends in seat'):load(self.ep)
    def test_legacy_walk_cannot_start_from_seated_without_standing(self):
        a=self.treat['shots'][0]['actors'][0]['acting']
        a[3]={'t':a[3]['t'],'act':'walk','face':'left'}
        self.alter()
        with self.assertRaisesRegex(ValueError,'previous action ends in seat'):load(self.ep)
    def test_unmotivated_supported_pose_change_warns_on_cut(self):
        p,c,w,t=load(self.ep);del t['shots'][1]['continuity_reason']
        self.assertIn('POSE_JUMP',{o['code'] for o in issues(p,c,w,t)})
