import copy
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from examples import rimba_story as ex
from kampung.camera import Camera
from kampung.model import load,write,plan
from kampung.cli import init
from kampung.render import Renderer
from kampung.review import issues
from kampung.style import palette
from kampung.stilt_stage import Deck,checks
from kampung import rimba_look,terrain_motion
from kampung.world import World

class RaisedStageTests(unittest.TestCase):
    def setUp(self):
        self.world=World(ex.WORLD[0]);self.deck=self.world.decks[0];self.height=ex.CAST[0]['height']
        self.a=ex.shots()[1]['actors'][0]
        self.camera=Camera.at(1080,1920,ex.shots()[1]['camera'],0.)
    def test_stairs_and_platform_share_exact_contact_height(self):
        d=self.deck
        top=[self.world.path_support([d.x,d.z+d.base+(n+.5)*d.run/d.steps]) for n in range(d.steps)]
        for i,y in enumerate(top,1):
            self.assertAlmostEqual(y,i*d.floor/d.steps)
        self.assertAlmostEqual(self.world.path_support([d.x,d.z+d.edge+.008]),top[-1])
        self.assertAlmostEqual(self.world.path_support([d.x,d.z]),d.floor)
        self.assertLess(self.world.path_support([d.x+d.sw*.57,d.z+d.base+.3]),.10)
    def test_treads_rotate_with_house(self):
        o=dict(ex.HUT,yaw=39.);d=Deck.from_obj(o)
        q=d.point(0.,0.,d.base+d.run*.49)
        self.assertAlmostEqual(d.support((q[0],q[2])),d.floor*3/6)
    def test_invalid_drop_per_step_is_rejected(self):
        o=copy.deepcopy(ex.HUT);o.update(elevation=1.55)
        o['stairs']['steps']=4
        with self.assertRaisesRegex(ValueError,'stair rise'):checks([o])
    def test_foot_stances_hold_and_follow_tread_height(self):
        h=self.height;a=self.a;d=self.deck
        t=[i*.018 for i in range(58,215)]
        rows=[terrain_motion.pose(self.world,ex.CAST[0],a,x,self.camera) for x in t]
        same=0;levels=set()
        for row in rows:
            for j,z in enumerate(row['feet']):
                if row['planted'][j]:
                    q=self.world.path_support((z[0],z[2]))
                    self.assertAlmostEqual(q,row['heel_y'][j])
                    if q>.1:levels.add(round(q,3))
        for left,right in zip(rows,rows[1:]):
            for j in (0,1):
                if left['planted'][j] and right['planted'][j] and math.dist(left['feet'][j],right['feet'][j])<.001:
                    same+=1
        self.assertGreater(same,74)
        self.assertGreaterEqual(len(levels),5)
    def test_entry_check_flags_solid_wall_but_not_door(self):
        a=dict(self.a,path=[dict(t=0,at=[.72,11.55]),dict(t=1,at=[.72,14.3])])
        self.assertEqual(terrain_motion.entries_through_walls(self.world,a,1),[])
        a['path'][0]['at']=[-3.,14.1]
        self.assertEqual(terrain_motion.entries_through_walls(self.world,a,1),['rumah_papan'])

class NativeLookTests(unittest.TestCase):
    def setUp(self):
        self.world=ex.WORLD[0]; self.cast={a['id']:a for a in ex.CAST}
        self.p=dict(width=270,height=480,palette='rimba_night',captions='off')
    def test_moon_is_a_world_direction_and_has_measurable_glow(self):
        p=palette('rimba_night');W=dict(atmosphere=dict(moon_yaw=0,moon_elevation=18,moon_strength=1.))
        c1=Camera.at(270,480,[ex.cam(0,[0,1.4,0],[0,1.4,10])],0.)
        c2=Camera.at(270,480,[ex.cam(0,[3,1.4,0],[3,1.4,10])],0.)
        A=np.asarray(rimba_look.sky_plate(c1,p,W));B=np.asarray(rimba_look.sky_plate(c2,p,W))
        self.assertTrue(np.array_equal(A,B))
        W['atmosphere']['moon_strength']=0
        self.assertGreater(A.max()-np.asarray(rimba_look.sky_plate(c1,p,W)).max(),55)
    def test_night_table_light_local_not_full_screen(self):
        s=ex.shots()[0]; a=copy.deepcopy(self.world);b=copy.deepcopy(a)
        for o in b['objects']:
            if o['kind']=='practical':o['intensity']=0.
        x=Renderer(self.p,self.cast,{a['id']:a});y=Renderer(self.p,self.cast,{b['id']:b})
        A=np.asarray(x.frame(s,1.4,1.4));B=np.asarray(y.frame(s,1.4,1.4))
        self.assertTrue(np.array_equal(A[:130],B[:130]))
        self.assertGreater(np.count_nonzero(A!=B),300)
        self.assertLess(np.count_nonzero(A!=B),A.size*.14)
    def test_exterior_foliage_does_not_paint_over_interior_walls(self):
        s=ex.shots()[2]; a=copy.deepcopy(self.world);b=copy.deepcopy(a)
        b['objects']=[o for o in b['objects'] if o['kind'] not in ('tree','bamboo')]
        x=Renderer(self.p,self.cast,{a['id']:a});y=Renderer(self.p,self.cast,{b['id']:b})
        A=np.asarray(x.frame(s,1.4,8.88));B=np.asarray(y.frame(s,1.4,8.88))
        self.assertTrue(np.array_equal(A[35:360,35:245],B[35:360,35:245]))
    def test_same_house_different_actual_day_and_night_colors(self):
        a=ex.shots()[0];b=dict(a,palette='rimba_day')
        x=Renderer(self.p,self.cast,{self.world['id']:self.world})
        A=np.asarray(x.frame(a,1.4,1.4)).astype(float)
        B=np.asarray(x.frame(b,1.4,1.4)).astype(float)
        self.assertGreater(B[:155].mean()-A[:155].mean(),69)
        self.assertGreater(B[330:].mean()-A[330:].mean(),35)
    def test_original_demo_plan_and_review(self):
        with tempfile.TemporaryDirectory() as fd:
            ep=Path(fd)/'pelita';init(ep);ex.author(ep)
            self.assertEqual(plan(ep)['frames'],415)
            self.assertEqual(issues(*load(ep)),[])
