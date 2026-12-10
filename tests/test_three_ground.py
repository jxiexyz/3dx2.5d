"""World-space contact and browser tests for the optional Hybrid ground kit."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np

from examples import bentang_alam, three_ground_story
from kampung.character_art import joints
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.three_geometry import geometry
from kampung.three_ground import intersect,terrain_polygons
from kampung.world import World
from kampung.zoom import view

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def project(**kwargs):
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs',**kwargs}


class GroundTests(TestCase):
    def setUp(self):
        self.cast,self.sites,self.t=three_ground_story.site_data()
        self.c={q['id']:q for q in self.cast}

    def test_real_relief_bond_exact_surface_and_worn_lane(self):
        w=World(self.sites[0]); r=w.paving['jalur_bata']
        self.assertTrue(r.support((0.,3.25)) and r.support((.61,3.25)))
        self.assertIsNone(r.support((0.,-.41)))    # not a rounded cap hidden beneath the floor
        self.assertIsNone(r.support((.88,3.25)))   # soil after the edge
        self.assertAlmostEqual(w.path_support((0.,5.)),r.rise)
        self.assertAlmostEqual(w.path_support((2.3,2.)),0.)
        pieces=list(r.mesh(palette('rimba_day')))
        heights={round(v[1],6) for f,_ in pieces for v in f}
        self.assertIn(round(r.rise-r.relief,6),heights) # real grout bed
        self.assertIn(round(r.rise,6),heights)          # real brick face
        self.assertTrue(any(r.rise-r.relief < y < r.rise-1e-6 for y in heights))
        self.assertGreater(len(r.tiles),150)
        rows=sorted({round(brick[2],5) for brick in r.tiles})
        first=[(a,b) for a,b,l,_,_ in r.tiles if round(l,5)==rows[0]]
        second=[(a,b) for a,b,l,_,_ in r.tiles if round(l,5)==rows[1]]
        self.assertGreater(abs(first[0][1]-second[0][1]),.07)
        packet=geometry(w,palette('rimba_day'))
        self.assertTrue(packet['grassBlades'] and packet['verges'])
        self.assertFalse(packet['tufts'])
        for patch in w.cover.patches:
            self.assertTrue(r.allows_grass(patch.center[::2],patch.radius))
        self.assertTrue(all(r.support(q[::2]) is None for f,_,_ in packet['grassBlades'] for q in f))

    def test_yard_slope_and_supported_heel_are_not_screen_effects(self):
        w=World(self.sites[1]); terrain=w.landform.terrain
        packet=geometry(w,palette('rimba_day'))
        self.assertTrue(packet['nativeEarth'] and packet['earthFaces'])
        for (x,y,z),_,_ in packet['verges']:
            self.assertAlmostEqual(y,terrain.height((x,z))+.005,places=6)
        old=w.path_support((0.,6.08))
        self.assertGreater(w.path_support((0.,7.8)),old+.2)
        worn=w.paving['jalan_injak']
        p=(0.,6.08)
        self.assertAlmostEqual(worn.support(p),terrain.height(p)+worn.rise,places=5)
        edge=worn.point(1,5.7,-worn.width/2)
        self.assertAlmostEqual(worn.support(edge),terrain.height(edge),places=5)
        worn_rows=list(worn.worn_mesh(w,palette('rimba_day')))
        self.assertGreater(len(worn_rows),25)
        self.assertTrue(any(len(set(cols))>1 for _,cols in worn_rows))
        for s in (self.t['shots'][0],self.t['shots'][2]):
            world=World(next(v for v in self.sites if v['id']==s['world']))
            a=s['actors'][0]
            for t in (.19,.62,1.29,s['duration']-.20):
                camera=view(270,480,s,t,world,self.c,t)
                q,_,_=joints(world,self.c[a['id']],a,t,camera)
                for i,(x,_,z) in enumerate(q['feet']):
                    y=world.path_support((x,z))
                    self.assertGreaterEqual(q['heel_y'][i],y-.033)
                    self.assertLess(q['heel_y'][i],y+.27)
                self.assertLess(min(abs(q['heel_y'][i]-world.path_support(foot[::2]))
                                    for i,foot in enumerate(q['feet'])),.055)

    def test_crosswise_paving_drapes_on_an_independently_authored_slope(self):
        spec=deepcopy(self.sites[1])
        spec['paths'][0].pop('worn')
        spec['paths'][0].update(rise=.030,paving=dict(lay='crosswise',color='#946849'))
        w=World(spec);r=next(iter(w.paving.values()));tr=w.landform.terrain
        self.assertAlmostEqual(r.support((0.,6.02)),tr.height((0.,6.02))+.030)
        panel=((-1.,3.8),(1.,3.8),(1.,8.3),(-1.,8.3))
        self.assertGreater(len(list(terrain_polygons(panel,tr))),4)
        faces=list(r.mesh(palette('rimba_night')))
        highest=[v for f,_ in faces if all(abs(v[1]-tr.height(v[::2])-.030)<1e-6 for v in f) for v in f]
        self.assertGreater(len(highest),100)
        self.assertGreater(max(x[1] for x in highest)-min(x[1] for x in highest),1.28)

    def test_reject_paving_in_water_or_occupying_the_same_route(self):
        _,w,_=bentang_alam.stage()
        wet=w[0]
        b=wet['landform']['bridge']['ends']
        wet['paths']=[dict(id='bata',points=b,width=1.20,rise=.03,paving={})]
        with self.assertRaisesRegex(ValueError,'paving cannot occupy water'):World(wet)
        d=deepcopy(self.sites[0]);r=deepcopy(d['paths'][0]);r['id']='lapis'
        d['paths'].append(r)
        with self.assertRaisesRegex(ValueError,'two paved paths overlap'):World(d)
        r=d['paths'][0]
        r['points']=[[0,0],[0,3],[0,-1]]
        with self.assertRaisesRegex(ValueError,'sharp turn'):World(d)

    def test_crosswise_tile_bounds_reject_invalid_parameters_and_legacy_declares_no_support(self):
        bad=deepcopy(self.sites)
        bad[0]['paths'][0]['worn']=True
        with self.assertRaisesRegex(ValueError,'choose worn dirt or paving'):World(bad[0])
        bad[0]['paths'][0].pop('worn')
        bad[0]['paths'][0]['paving']['joint']=.08
        with self.assertRaisesRegex(ValueError,'joint'):validate('worlds',bad)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            for k,v in [('project',project()),('cast',self.cast),('worlds',self.sites),('treatment',self.t)]:write(p/(k+'.json'),v)
            (p/'story.md').write_text('# Live world\n')
            loaded=load(p)
            self.assertEqual(loaded[0]['renderer'],'threejs')
            write(p/'project.json',project(renderer='legacy'))
            with self.assertRaisesRegex(ValueError,'need project.renderer: threejs'):load(p)

    def test_city_kerb_has_its_own_geometry_and_asphalt_cannot_seed_grass(self):
        spec=deepcopy(self.sites[2]);w=World(spec);r=w.paving['trotoar']
        self.assertGreater(len(r.kerbs),8)
        self.assertTrue(all(a[2]<-.62 for a in r.kerbs))
        self.assertAlmostEqual(w.path_support((-.80,4.2)),r.rise)
        mesh=list(r.mesh(palette('rimba_day')))
        self.assertTrue(any(v[0]<-.81 and v[1]>.060 for face,_ in mesh for v in face))
        self.assertTrue(w.cover.allows((1.72,4.0)))
        self.assertFalse(w.cover.allows((1.62,6.44))) # clearing above drive/entry
        # An overbroad growth region still cannot grow roots on sealed asphalt.
        spec['ground_cover']['regions'].append([[-4.,2.],[-1.50,2.],[-1.50,9.],[-4.,9.]])
        planted=World(spec)
        self.assertFalse(planted.cover.allows((-2.1,4.2),.01))
        self.assertGreater(len(planted.cover.patches),1)
        self.assertTrue(all(a.center[0]>.85 for a in planted.cover.patches))

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_fixed_camera_reads_paving_and_verges_without_time_flicker(self):
        _,before,_=three_ground_story.site_data(False)
        s=deepcopy(self.t['shots'][0]);s['camera']=s['camera'][:1];s['actors']=[]
        def start(w):
            return Renderer(project(),self.c,{q['id']:q for q in w},treatment=self.t)
        with start(before) as r:
            bare=np.asarray(r.frame(s,.65,.65,(306,544)))
        with start(self.sites) as r:
            a=np.asarray(r.frame(s,.65,.65,(306,544)))
            b=np.asarray(r.frame(s,1.65,1.65,(306,544)))
            self.assertTrue(np.array_equal(a,b))
            difference=np.max(np.abs(a.astype(int)-bare.astype(int)),axis=2)
            self.assertGreater(np.count_nonzero(difference[310:]>9),2200)
            self.assertLess(np.count_nonzero(difference[:135]>9),20)
