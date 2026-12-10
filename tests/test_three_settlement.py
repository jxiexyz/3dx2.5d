"""Geometry and opted-in settlement coverage in real Three.js rendering."""
from copy import deepcopy
import os
from unittest import TestCase,skipUnless

import numpy as np
from examples import bentang_alam,three_ground_story,three_hamlet_story
from kampung.model import validate
from kampung.render import Renderer
from kampung.three_geometry import geometry
from kampung.three_settlement import audit,shell_checks,validate_setting
from kampung.style import ROOT,json_read,palette
from kampung.world import World

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def project(**overrides):
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day'}
    p.update(overrides)
    return p


class SettlementTests(TestCase):
    def test_varied_scale_roofs_and_clearances_are_real_geometry(self):
        _,data,_=three_hamlet_story.village()
        validate('worlds',[data]);validate_setting(data)
        w=World(data);other=World(data); p=palette('rimba_day')
        self.assertEqual(len(w.neighbors),4)
        self.assertEqual({q.shape for q in w.neighbors.values()},{'hip','gable','shed'})
        self.assertGreater(len({q.src['yaw'] for q in w.neighbors.values()}),2)
        tinted=geometry(w,p)
        self.assertEqual(tinted,geometry(other,p))
        self.assertEqual(len([l for l in tinted['lamps'] if l.get('mount')]),2)
        for h in w.neighbors.values():
            mesh=list(h.mesh(p))
            self.assertGreater(len(mesh),22)
            self.assertGreater(max(y for f,_ in mesh for _,y,z in f),h.floor+h.height+.3)
            self.assertLessEqual(min(y for f,_ in mesh for _,y,z in f),.0)

    def test_hillside_footing_not_a_plane_and_no_water_or_path_overlap(self):
        _,worlds,_=three_ground_story.site_data()
        hillside=worlds[1]
        o=three_hamlet_story.house('rumah_lereng',[-4.1,6.0],[2.6,2.30,2.02],5.,
                                  '#917c68','#545658','shed',.36)
        hillside['objects'].append(o)
        w=World(hillside);h=w.neighbors[o['id']]; f=list(h.mesh(palette('rimba_day')))
        base=[q[1] for panel,_ in f[:4] for q in panel[:2]]
        self.assertGreater(max(base)-min(base),.22)
        for panel,_ in f[:4]:
            for x,y,z in panel[:2]:
                self.assertAlmostEqual(y,w.landform.base((x,z))-.037)
        bad=deepcopy(hillside);bad['objects'][-1]['at']=[.0,6.0]
        with self.assertRaisesRegex(ValueError,'walking route'):World(bad)
        _,r,_=bentang_alam.stage()
        water=World(r[1]).landform.water
        r[1]['objects'].append({**o,'at':tuple(np.mean(water.outline,axis=0))})
        with self.assertRaisesRegex(ValueError,'not extend into water'):World(r[1])

    def test_isolated_shot_allowed_but_false_hamlet_usage_options_flagged(self):
        people,w,t=three_hamlet_story.village(False);c={a['id']:a for a in people}
        warnings,measured=audit(project(),c,{w['id']:w},t)
        self.assertFalse(warnings)
        self.assertTrue(all(row['intent']=='isolated' for row in measured))
        w['setting']['settlement']['intent']='hamlet'
        warnings,_=audit(project(),c,{w['id']:w},t)
        self.assertIn('SETTLEMENT_UNCLEAR',{a['code'] for a in warnings})
        for s in t['shots']:s.pop('settlement_view')
        self.assertEqual(audit(project(),c,{w['id']:w},t),([],[]))
        w['setting']['settlement']['homes']=['nangka']
        with self.assertRaisesRegex(ValueError,'existing house IDs'):validate_setting(w)

    def test_background_shell_cannot_be_used_as_a_hidden_interior(self):
        _,source,t=three_hamlet_story.village()
        w=World(source)
        shot=deepcopy(t['shots'][0]);a=shot['actors'][0]
        h=w.neighbors['rumah_sela']
        a['path'][0]['at']=h.src['at']
        with self.assertRaisesRegex(ValueError,'enters a background shell'):shell_checks(w,shot)
        shot['actors']=[]
        shot['camera'][0]['eye']=[h.x,h.floor+.8,h.z]
        with self.assertRaisesRegex(ValueError,'inside a background shell'):shell_checks(w,shot)

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_grouped_real_view_differs_without_recolouring_matching_street(self):
        people,group,t=three_hamlet_story.village()
        _,single,_=three_hamlet_story.village(False);c={a['id']:a for a in people}
        s=t['shots'][0]
        def one(w):
            with Renderer(project(),c,{w['id']:w},treatment=t) as r:
                return np.asarray(r.frame(s,1.,1.,(306,544)))
        frame=one(group);before=one(single)
        d=np.max(np.abs(frame.astype(int)-before.astype(int)),axis=2)
        self.assertGreater(np.count_nonzero(d[:360]>12),750)
        self.assertLess(np.count_nonzero(d[425:]>12),8)
        warnings,views=audit(project(),c,{group['id']:group},t)
        self.assertFalse(warnings)
        self.assertTrue(all(len(r['candidates'])>=2 for r in views))

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_night_lamp_comes_from_wall_not_screen(self):
        from examples.demo import cam
        people,w,t=three_hamlet_story.village()
        c={a['id']:a for a in people}
        home=World(w).neighbors['rumah_sela']
        s={**t['shots'][0],'actors':[],'camera':[cam(0.,[-4.92,1.57,4.12],[-4.58,1.55,7.34],.52,.46)]}
        dark=deepcopy(w)
        next(x for x in dark['objects'] if x['id']==home.id)['neighbor']['porch_light']=0.
        def frame(world):
            with Renderer(project(palette='rimba_night'),c,{world['id']:world},treatment=t) as r:
                return np.asarray(r.frame(s,.2,.2,(270,480)))
        a=frame(w);b=frame(dark)
        d=np.max(np.abs(a.astype(int)-b.astype(int)),axis=2)
        self.assertGreater(np.count_nonzero(d>9),36)
        self.assertLess(np.count_nonzero(d>9),a.shape[0]*a.shape[1]*.18)
