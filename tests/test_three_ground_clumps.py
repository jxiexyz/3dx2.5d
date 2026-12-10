"""Intentional grass locations are playable geometry, not a green screen layer."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np

from examples import three_ground_story, three_production_places as example
from kampung.cli import init
from kampung.model import load, plan, validate, write
from kampung.render import Renderer
from kampung.style import json_read, palette
from kampung.three_geometry import geometry
from kampung.world import World
from test_contact_sheet import execute

WEBGL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))


class ClumpTests(TestCase):
    def test_flexible_independent_slope_and_sealed_ground(self):
        _,sites,_=three_ground_story.site_data()
        slope=deepcopy(sites[1])
        slope['ground_cover']=dict(context='trail',seed=19,grass=dict(clumps=[
          dict(at=[1.8,3.20],radius=.36,height=.09),
          dict(at=[1.8,6.80],radius=.25,height=.13)]))
        validate('worlds',[slope])
        w=World(slope)
        self.assertTrue(all(p.authored for p in w.cover.patches))
        self.assertEqual([p.center[::2] for p in w.cover.patches],[(1.8,3.20),(1.8,6.80)])
        y=[q.center[1] for q in w.cover.patches]
        self.assertGreater(y[1]-y[0],.47)
        self.assertEqual(w.cover.patches,World(deepcopy(slope)).cover.patches)
        native=geometry(w,palette('rimba_day'))
        self.assertGreater(len(native['grassBlades']),100)
        for face,_,root_y in native['grassBlades']:
            for x,y,z in face:
                if abs(y-root_y)<1.e-8:
                    self.assertLess(abs(w.path_support((x,z))-y),.025)
                    self.assertTrue(w.cover.allows((x,z)))
        city=deepcopy(sites[2])
        city['ground_cover']['grass']['clumps']=[dict(at=[-2.10,4.2],radius=.23)]
        with self.assertRaisesRegex(ValueError,'protected footprints'):World(city)
        yard=deepcopy(sites[0])
        yard['ground_cover']['grass']['clumps']=[dict(at=[.80,4.2],radius=.23)]
        with self.assertRaisesRegex(ValueError,'paved routes'):World(yard)
        wet=deepcopy(sites[0])
        wet['fields']=[dict(id='paddy',bounds=[[2.8,3.1],[4.0,4.9]])]
        wet['ground_cover']['grass']['clumps']=[dict(at=[3.3,4.0],radius=.23)]
        with self.assertRaisesRegex(ValueError,'protected footprints'):World(wet)

    def test_clearance_validation_and_intentional_bare(self):
        _,sites,_=three_ground_story.site_data()
        site=deepcopy(sites[0]);g=site['ground_cover']
        g['grass']['clumps']=[dict(at=[1.4,3.],radius=.29)]
        g['exclude']=[[[1.18,2.86],[1.6,2.86],[1.6,3.19],[1.18,3.19]]]
        with self.assertRaisesRegex(ValueError,'protected footprints'):World(site)
        g['exclude']=[]
        g['grass']['clumps'].append(dict(at=[1.49,3.10],radius=.27))
        with self.assertRaisesRegex(ValueError,'overlapping clumps'):World(site)
        g['grass'].pop('clumps');g['density']=0
        self.assertEqual(World(site).cover.patches,())
        with self.assertRaisesRegex(ValueError,'growth region or an explicit'):
            World(dict(id='bad',ground_cover=dict(context='trail',grass={})))

    def test_actual_cli_review_detects_distant_existing_cover_not_a_bare_site(self):
        with TemporaryDirectory() as path:
            ep=Path(path)/'test'
            init(ep);example.author(ep,'clinic',p18_ground=True)
            plan(ep)
            code,report,err=execute(ep,['review']);self.assertEqual(code,0,err)
            self.assertEqual([a['shot'] for a in json.loads(report)['warnings']
                              if a['code']=='GROUND_COVER_DISTANT'],['dari_halaman'])
            data=json_read(ep/'worlds.json');data[0]['ground_cover']['density']=0
            write(ep/'worlds.json',data);plan(ep)
            code,report,err=execute(ep,['review']);self.assertEqual(code,0,err)
            self.assertNotIn('GROUND_COVER_DISTANT',report)

    @skipUnless(WEBGL,'requires local Chromium WebGL2')
    def test_posyandu_front_and_reverse_gain_real_grass_keep_upper_frame(self):
        with TemporaryDirectory() as path:
            tmp=Path(path)
            def stills(ep,old):
                init(ep);example.author(ep,'clinic',p18_ground=old)
                p,c,w,t=load(ep)
                result=[]
                with Renderer(p,c,w,treatment=t) as native:
                    for i in (0,2):
                        s=t['shots'][i]
                        result.append(np.asarray(native.frame(s,1.,i*2.+1.,(342,608))))
                return result
            old=stills(tmp/'prior',True);new=stills(tmp/'clumps',False)
            for i,(a,b) in enumerate(zip(old,new)):
                self.assertTrue(np.array_equal(a[:175],b[:175]))
                pixels=np.max(np.abs(a.astype(int)-b.astype(int)),axis=2)
                self.assertGreater(np.count_nonzero(pixels[330:]>12),(900,240)[i])
                # Do not merely recolor dirt, reuse stable shades in real leaves.
                aa=a[330:].astype(int);bb=b[330:].astype(int)
                greens=lambda x: int(np.count_nonzero((x[:,:,1]-x[:,:,0])>=3))
                self.assertGreater(greens(bb)-greens(aa),(420,100)[i])
