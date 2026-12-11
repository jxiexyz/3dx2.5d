"""Shared terrain, water, planting, and actual environmental picture tests."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np

from examples import environment_studio as example
from kampung import environment, model, place
from kampung.character_art import joints
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.three_geometry import geometry
from kampung.world import World
from kampung.zoom import view
from test_contact_sheet import execute

PUBLISHED=json_read(ROOT/'configs/campaign.json')
GL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))


class EnvironmentTests(TestCase):
    def test_sculpt_paddy_an_exact_shared_surface_and_bounded_levels(self):
        cc,dd,ed=example.data()
        a,b=dd
        exact=deepcopy(a)
        w=World(a)
        self.assertEqual(a,exact) # compilation does not write author input
        self.assertEqual(environment.grow(a),environment.grow(a))
        self.assertLess(max(w.landform.terrain.grades),.70)
        m=geometry(w,palette('rimba_day'))
        self.assertTrue(m['nativeEarth'])
        self.assertEqual([f['level'] for f in m['environment']['paddies']],[.32,.36,.39])
        self.assertTrue(m['water']['flow'])
        for row in m['environment']['paddies']:
            self.assertTrue(all(w.landform.wet((x,z)) and w.landform.base((x,z))<row['level']
                                for x,z,_,_,_ in row['plants']))
        self.assertTrue(all(not w.landform.wet(a.center[::2]) for a in w.cover.patches))
        self.assertTrue(all(not w.landform.wet((r['x'],r['z'])) for r in w.environment.growth))
        self.assertTrue(any(len(q[1])==4 for q in m['terrain'])) # actual sloped clay bank surfaces
        self.assertGreater(abs(w.path_support((-0.06,9.20))-w.path_support((-.22,.25))),.07)
        cast={a['id']:a for a in cc}
        s=ed['shots'][0];a=s['actors'][0]
        for t in (.22,.58,1.13,1.59):
            q,_,_=joints(w,cast[a['id']],a,t,view(270,480,s,t,w,cast,t))
            self.assertLess(min(abs(y-w.path_support(f[::2])) for y,f in zip(q['heel_y'],q['feet'])),.055)
        self.assertEqual(World(b).landform.water,None)
        self.assertGreaterEqual(len(World(b).neighbors),3)

    def test_invalid_plots_route_declared_look_and_actor(self):
        cc,dd,ed=example.data()
        a=deepcopy(dd[0]); source=a['environment']
        source['paddies'][0]['outline'][1]=[-30.,9.]
        with self.assertRaisesRegex(ValueError,'paddy outline'):World(a)
        a=deepcopy(dd[0]);a['environment']['look']['fog']=[26.,1.]
        with self.assertRaisesRegex(ValueError,'ordered near/far'):World(a)
        a=deepcopy(dd[0]);a['paths'][0]['points']=[[-.70,3.],[-4.2,4.9]]
        with self.assertRaisesRegex(ValueError,'dry paddy'):World(a)
        w=World(dd[0]);s=deepcopy(ed['shots'][0])
        s['actors'][0]['path'][0]['at']=[-5.,5.]
        with self.assertRaisesRegex(ValueError,'dry actor blocking'):w.environment.validate_shot(s)
        a=deepcopy(dd[1]);a['environment']['groves'].append(a['environment']['groves'][0])
        with self.assertRaisesRegex(ValueError,'distinct group IDs'):World(a)

    def test_reuses_groves_at_different_dry_places_and_without_look(self):
        _,dd,_=example.data()
        a,b=map(World,dd)
        for w in (a,b):
            seeds={r['seed'] for r in w.environment.growth}
            self.assertGreater(len(seeds),9)
            self.assertTrue(all(row['y']==w.path_support((row['x'],row['z'])) for row in w.environment.growth))
            self.assertEqual(w.environment.growth,World(next(v for v in dd if w.data['id']==v['id'])).environment.growth)
        self.assertTrue({'bamboo','banana','broadleaf'}<=({r['kind'] for w in (a,b) for r in w.environment.growth}))
        _,base,_=example.data('unlit')
        self.assertEqual(World(base[0]).environment.growth,a.environment.growth)

    def test_cli_requires_hybrid_and_warns_no_false_approval(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'test'
            code,*_=execute(ep,['init','--renderer','threejs']);self.assertEqual(code,0)
            example.author(ep,'enhanced')
            code,_,err=execute(ep,['plan']);self.assertEqual(code,0,err)
            code,out,err=execute(ep,['review']);self.assertEqual(code,0,err)
            self.assertFalse(json.loads(out)['manual_approval'])
            p=json_read(ep/'project.json');p['renderer']='legacy'
            model.write(ep/'project.json',p)
            self.assertEqual(execute(ep,['plan'])[0],2)

    @skipUnless(GL,'Requires local Chromium WebGL2')
    def test_actual_directional_shadow_on_geometry_and_water_phase(self):
        people,w,t=example.data()
        cast={x['id']:x for x in people}
        loc={x['id']:x for x in w}
        p={**PUBLISHED,'renderer':'threejs','palette':'rimba_day','captions':'off','fps':24}
        ground=deepcopy(t['shots'][3]);ground['camera']=ground['camera'][:1]
        def picture(worlds,s,t0=1.):
            with Renderer(p,cast,worlds,treatment=t) as renderer:
                return np.asarray(renderer.frame(s,t0,t0,(270,480))).astype(int)
        with_shadow=picture(loc,ground)
        same=deepcopy(loc);same[ground['world']]['environment']['look']['shadows']=False
        without=picture(same,ground)
        delta=np.max(without-with_shadow,axis=2)
        self.assertGreater(np.count_nonzero(delta[220:]>9),120)
        self.assertEqual(np.count_nonzero(delta[:85]),0)
        stream=deepcopy(t['shots'][2])
        pool=deepcopy(loc);pool[stream['world']]['environment']['look']['drift']=0.
        with Renderer(p,cast,pool,treatment=t) as renderer:
            a=np.asarray(renderer.frame(stream,.15,.15,(270,480))).astype(int)
            b=np.asarray(renderer.frame(stream,.91,.91,(270,480))).astype(int)
        self.assertGreater(np.count_nonzero(np.max(abs(a[245:]-b[245:]),axis=2)>1),90)
        self.assertTrue(np.array_equal(a[:55,:85],b[:55,:85]))
