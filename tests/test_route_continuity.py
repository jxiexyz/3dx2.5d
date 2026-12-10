"""Optional real route continuation and review across camera directions."""
from copy import deepcopy
import os
from unittest import TestCase,skipUnless

import numpy as np

from examples import three_ground_story,three_road_story
from examples.demo import cam
from kampung.model import validate
from kampung.render import Renderer
from kampung.route_continuity import audit,edge,expand
from kampung.style import ROOT,json_read,palette
from kampung.world import World

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def project():
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24}


class RouteContinuityTests(TestCase):
    def test_authored_marks_extend_real_tiles_and_actor_contact_without_mutating_source(self):
        _,src,_=three_road_story.fixture()
        begin=deepcopy(src)
        validate('worlds',src)
        w=World(src[0]);r=w.paving['jalur_bata']
        self.assertEqual(begin,src)
        self.assertEqual(r.centres[0],(-31.55,-17.30))
        self.assertEqual(r.centres[-1],(5.70,28.1))
        self.assertGreater(len(r.tiles),1000)
        self.assertIsNotNone(r.support((.81,23.8)))
        self.assertAlmostEqual(w.path_support((.81,23.8)),r.rise)
        self.assertFalse(w.cover.allows((.0,1.0),.05))
        self.assertTrue(any(abs(x[2])>22. for f,_ in r.mesh(palette('rimba_day')) for x in f))
        self.assertEqual(src[0]['paths'][0]['points'][-1],[.37,10.93])

    def test_connected_t_borders_are_not_blunt_gap_or_step(self):
        src,_=three_road_story.branch_zone()
        w=World(src)
        a=w.paving['jalan_utara'];b=w.paving['jalan_kebun']
        for mark in edge(b,'end'):
            self.assertAlmostEqual(mark[0],-.8)
            self.assertAlmostEqual(a.support(mark),b.support(mark))
        for x in (-.81,-.8,-.79):
            self.assertAlmostEqual(w.path_support((x,6.1)),.034)
            self.assertFalse(w.cover.allows((x,6.1),0.))
        gap=deepcopy(src);gap['paths'][1]['points'][-1][0]=-.91
        with self.assertRaisesRegex(ValueError,'within 2 cm'):World(gap)
        step=deepcopy(src);step['paths'][1]['rise']=.077
        with self.assertRaisesRegex(ValueError,'abrupt step'):World(step)
        wrong=deepcopy(src);wrong['paths'][1]['endings']['end']['route']='not_a_road'
        with self.assertRaisesRegex(ValueError,'different authored native route'):World(wrong)

    def test_kerbs_remain_the_same_course_along_extended_route(self):
        _,src,_=three_ground_story.site_data()
        w=src[2]; before=World(w).paving['trotoar']
        route=w['paths'][0]
        route['endings']=dict(start=dict(kind='continue',why='Continue the pavement and its kerb beyond the picture.',via=[[0.,-1.9],[0.,-4.5]]))
        after=World(w).paving['trotoar']
        self.assertGreater(len(after.kerbs),len(before.kerbs)+2)
        self.assertGreater(len(after.tiles),len(before.tiles)+10)
        self.assertAlmostEqual(after.support((.0,-2.4)),before.rise)
        self.assertTrue(all(e[2]<-.6 for e in after.kerbs))

    def test_visible_cap_warning_reverse_and_intentional_end(self):
        # The camera facing into the lane sees its literal far cap. A reverse
        # aimed the other way does not hide the same actual endpoint check.
        r=dict(id='lane',points=[[0.,0.],[0.,5.]],width=1.4,rise=.03,worn=True,
            endings=dict(end=dict(kind='continue',via=[[0.,6.8]],why='Supposedly continuing to the next garden.')))
        w=dict(id='field',extent=30.,paths=[r],objects=[])
        a=dict(id='near',world='field',type='wide',duration=1.25,actors=[],
               camera=[cam(0.,[-.8,1.82,.6],[0.,.37,5.25],.44,.47)])
        rev={**a,'id':'reverse','camera':[cam(0.,[-.8,1.78,6.0],[0.,.44,1.5],.45,.47)]}
        t=dict(shots=[a,rev]);warnings,rows=audit(project(),{}, {'field':w},t)
        self.assertEqual([q['shot'] for q in warnings],['near'])
        self.assertTrue(rows[0]['visible_cuts']);self.assertFalse(rows[1]['visible_cuts'])
        r['endings']['end']=dict(kind='dead_end',why='This frame is intentionally the old gate and the route really ends here.')
        self.assertFalse(audit(project(),{}, {'field':w},t)[0])
        r.pop('worn')
        with self.assertRaisesRegex(ValueError,'require native worn or paving'):expand(w)

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_real_picture_extends_in_both_views(self):
        cast,w,t=three_road_story.fixture(True);m={a['id']:a for a in cast}
        _,base,_=three_road_story.fixture(False)
        def shots(worlds):
            out=[]
            with Renderer(project(),m,{a['id']:a for a in worlds},treatment=t) as r:
                for i in range(2):
                    s=t['shots'][i]
                    out.append(np.asarray(r.frame(s,1.0,1.0+i*2.625,(306,544))))
            return out
        for a,b in zip(shots(w),shots(base)):
            d=np.max(np.abs(a.astype(int)-b.astype(int)),axis=2)
            self.assertGreater(np.count_nonzero(d[235:]>9),260)
            self.assertLess(np.count_nonzero(d[:130]>9),10)
        warnings,_=audit(project(),m,{a['id']:a for a in w},t)
        self.assertFalse(warnings)
