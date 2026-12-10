"""Metric arrangement and true WebGL visibility of reusable 2-D background extras."""
from copy import deepcopy
from pathlib import Path
import os
import math
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np
from kampung.camera import Camera
from kampung.crowd import Group,atlas,audit,verify
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World
from examples import three_crowd_story,bentang_alam
from examples.continuity_rehearsal import box,prop


def setup():
    c,w,t=three_crowd_story.stage()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day',
       'fps':24,'captions':'off'}
    return p,{i['id']:i for i in c},{i['id']:i for i in w},t


class CrowdTests(TestCase):
    def test_seeded_formation_motion_and_ground_support(self):
        p,cast,ws,t=setup();s=t['shots'][1];cfg=t['crowds'][1]
        w=World(ws[s['world']]);a=Group(cfg,w);b=Group(cfg,w)
        self.assertEqual(a.people,b.people)
        self.assertEqual(sum(x.placard for x in a.people),14)
        self.assertEqual(len({x.style for x in a.people}),6)
        beginning=np.asarray(list(a.positions(3.08)))
        end=np.asarray(list(a.positions(6.67)))
        np.testing.assert_allclose(end-beginning,np.tile([.14,-1.84],(39,1)),atol=.001)
        c=Camera.at(1080,1920,s['camera'],1.50);rows=list(a.sample(c,4.6))
        self.assertGreater(len(rows),22)
        self.assertTrue(all(r[1]==w.path_support((r[0],r[2]),continuous=True) for r in rows))
        self.assertTrue(any(10<=r[7]<16 for r in rows))
        self.assertEqual(rows,list(b.sample(c,4.6)))
        self.assertNotEqual([r[7] for r in rows],[r[7] for r in a.sample(c,4.94)])
        self.assertTrue(any(g['groups'][0]['count']==39 for g in audit(p,cast,ws,t)[1]))

    def test_spread_distances_not_collapsed_and_state_survives_cuts(self):
        p,cast,ws,t=setup();s=t['shots'][1];g=t['crowds'][1]
        del g['signs'];g.update(mode='disperse',count=13,columns=5,spread=.43,spacing=[.89,.98],at=[.52,11.5])
        w=World(ws[s['world']]);a=Group(g,w)
        left0=np.asarray(list(a.positions(3.08)))
        right=np.asarray(list(a.positions(7.)))
        again=np.asarray(list(a.positions(3.08)))
        np.testing.assert_array_equal(left0,again)
        self.assertGreater(np.ptp(right[:,0]),np.ptp(left0[:,0])*1.36)
        middle=tuple(a.positions(4.15))
        self.assertEqual(middle,tuple(Group(g,w).positions(4.15)))
        verify(p,cast,ws,t,{})

    def test_conventional_way_through_water_routes_and_featured_cast_refused(self):
        p,cast,ws,t=setup()
        a=deepcopy(t);a['crowds'][0]['at']=[.72,5.03]
        a['crowds'][0].update(count=1,columns=1)
        with self.assertRaisesRegex(ValueError,'featured actor'):verify(p,cast,ws,a,{})
        a=deepcopy(t);a['crowds'][0].update(at=[-2.8,4.5],count=1,columns=1)
        with self.assertRaisesRegex(ValueError,'protected path'):verify(p,cast,ws,a,{})
        a=deepcopy(t);lake=bentang_alam.lake();k=lake['id']
        b=a['crowds'][0];b.update(world=k,at=[0.,15.],count=1,columns=1);b.pop('keep_clear')
        a['shots'][0].update(world=k,actors=[]);ws[k]=lake
        with self.assertRaisesRegex(ValueError,'open water'):verify(p,cast,ws,a,{})

    def test_cli_legacy_budget_and_source_validation(self):
        p,c,w,t=setup()
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);(ep/'story.md').write_text('# Villagers')
            for k,v in [('project',p),('cast',list(c.values())),('worlds',list(w.values())),('treatment',t)]:
                write(ep/(k+'.json'),v)
            load(ep)
            # Legacy doesn't ignore crowd rows simply because the background is quiet.
            pp={**p,'renderer':'legacy'}
            simple=[dict(id=k,objects=[]) for k in w]
            write(ep/'project.json',pp);write(ep/'worlds.json',simple)
            with self.assertRaisesRegex(ValueError,'crowds require'):load(ep)
        over=deepcopy(t);g=over['crowds'][1]
        over['crowds'].append(dict(g,id='other',count=34))
        with self.assertRaisesRegex(ValueError,'maximum 72'):verify(p,c,w,over,{})
        bad=deepcopy(t);g=bad['crowds'][0];g['signs']=.4
        with self.assertRaisesRegex(ValueError,'signs are for peaceful'):verify(p,c,w,bad,{})
        a=atlas('rimba_day',{'earth','muted','village'},True)
        self.assertLessEqual(max(a['width'],a['height']),4096)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_actual_extra_hidden_by_foreground_not_projection_overlay(self):
        p,c,_,_=setup()
        occluder=prop('low_shell',[0.,2.81],[
            box('face','#715c4f',[-.56,0.,-.08],[.56,2.5,.08])])
        w=dict(id='yard',extent=20,objects=[occluder])
        this=dict(id='one',world='yard',duration=3.,type='wide',actors=[],
            camera=[dict(t=0.,eye=[0.,1.28,-.18],look=[0.,1.22,5.],lens=.57,anchor=.48)])
        sim=dict(shots=[this],audio=[],crowds=[dict(id='here',mode='residents',world='yard',at=[.0,5.],
                                                  count=1,columns=1,spacing=[.86,.89],heading=180.)])
        blank=dict(shots=[this],audio=[])
        def view(d,objects):
            with Renderer(p,c,{'yard':{**w,'objects':objects}},treatment=d) as r:
                return np.asarray(r.frame(this,.63,.63,(270,480)))
        hidden=view(sim,[occluder]);normal=view(blank,[occluder])
        self.assertTrue(np.array_equal(hidden,normal))
        open_scene=view(sim,[]);empty=view(blank,[])
        self.assertGreater(np.count_nonzero(np.max(np.abs(open_scene.astype(int)-empty),axis=2)>11),640)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_72_extras_render_repeatably_without_reseek_changes(self):
        p,c,w,t=setup()
        tx=dict(id='square',duration=2.6,world='test',type='wide',actors=[],camera=[
             dict(t=0,eye=[0,3.,-4.],look=[0,1.6,10.],lens=.42,anchor=.49)])
        t=dict(shots=[tx],audio=[],crowds=[
             dict(id='left',world='test',mode='residents',count=36,columns=6,at=[-3.55,14.]),
             dict(id='right',world='test',mode='residents',count=36,columns=6,at=[3.55,14.],wardrobe='earth',
                  travel=[dict(t=0.,offset=[0,0]),dict(t=2.4,offset=[.12,-.82])])])
        world={'test':dict(id='test',extent=50.)}
        verify(p,c,world,t,{})
        with Renderer(p,c,world,treatment=t) as r:
            a=np.asarray(r.frame(tx,.4,.4,(300,534)))
            later=np.asarray(r.frame(tx,1.1,1.1,(300,534)))
            b=np.asarray(r.frame(tx,.4,.4,(300,534)))
            self.assertTrue(np.array_equal(a,b))
            self.assertTrue(np.any(a!=later))
            rows=list(r.crowds['test'][0].sample(Camera.at(300,534,tx['camera'],.4),.4))
            self.assertGreaterEqual(len(rows),32)
