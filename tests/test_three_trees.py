"""Geometry, scale and real browser proof for optional old-growth trees."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import numpy as np

from examples import bentang_alam,three_old_tree_story
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.three_geometry import geometry
from kampung.three_trees import free_ground
from kampung.world import World

REAL=bool(os.getenv('KITKAMPUNG_TEST_WEBGL'))

def project(**overrides):
    return {**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day',**overrides}


class OldGrowthTests(TestCase):
    def setUp(self):
        self.cast,self.src,self.shots=three_old_tree_story.setup()

    def test_tapered_connected_stems_roots_and_seed_are_real_geometry(self):
        for spec in self.src:
            with self.subTest(world=spec['id']):
                w=World(spec);tree=next(iter(w.old_trees.values()))
                p=palette('rimba_day');mesh=list(tree.mesh(p))
                self.assertEqual(mesh,list(next(iter(World(spec).old_trees.values())).mesh(p)))
                self.assertGreater(len(tree.root_runs),4)
                self.assertEqual(len(tree.limbs),21)
                self.assertGreater(len(mesh),300)
                self.assertGreater(len(w.canopies),3) # Ordinary green trees coexist.
                self.assertEqual(w.path_support(tree.base[::2]),tree.base[1])
                root_vertices=[v for f,_,_,flag in mesh if flag<0. for v in f]
                self.assertTrue(any(v[1]>w.path_support(v[::2])+.05 for v in root_vertices))
                for path,_ in tree.root_runs:
                    self.assertAlmostEqual(path[-1][1],w.path_support(path[-1][::2]),delta=.033)
                    self.assertTrue(all(free_ground(w,q[::2],.04) for q in path[1:]))
                for v in mesh[0][0][:2]: # base of trunk: embedded on the actual grade
                    self.assertAlmostEqual(w.path_support(v[::2])-v[1],.07)
                self.assertGreater(max(q[1] for f,_,_,_ in mesh for q in f),tree.base[1]+tree.height*.95)
                self.assertTrue(geometry(w,p)['oldTrees'])

    def test_bare_versus_full_and_exclusion_on_path_or_water(self):
        spec=deepcopy(self.src[0]);item=spec['objects'][-1]
        item['old_growth']['crown']='bare'
        a=next(iter(World(spec).old_trees.values()))
        bare=list(a.mesh(palette('rimba_day')))
        item['old_growth']['crown']='full'
        b=next(iter(World(spec).old_trees.values()))
        full=list(b.mesh(palette('rimba_day')))
        self.assertTrue(len(full)>len(bare)*2 and bare==full[:len(bare)])
        item['at']=[0.,5.30]
        with self.assertRaisesRegex(ValueError,'dry open ground'):World(spec)
        _,water,shots=bentang_alam.stage()
        w=water[1]; lake=World(w).landform.water; wet=tuple(np.mean(lake.outline,axis=0))
        w['objects'].append({**item,'id':'tree_in_water','at':wet})
        with self.assertRaisesRegex(ValueError,'dry open ground'):World(w)

    def test_validated_opt_in_and_legacy_cannot_ignore_new_dimensions(self):
        validate('worlds',self.src)
        bad=deepcopy(self.src)
        bad[0]['objects'][-1]['kind']='bamboo'
        with self.assertRaisesRegex(ValueError,'tree'):validate('worlds',bad)
        # Exclude other new picture features so this test reaches the tree gate, not paving.
        s=deepcopy(self.src[1]);s['paths']=[];s.pop('ground_cover');s.pop('landform')
        s['setting']['landmark']='randu_tua';s['setting']['context']='forest'
        with TemporaryDirectory() as temp:
            e=Path(temp)
            for k,v in [('project',project(renderer='legacy')),('cast',self.cast),
                        ('worlds',[s]),('treatment',dict(shots=self.shots['shots'][-1:],audio=[]))]:
                write(e/(k+'.json'),v)
            (e/'story.md').write_text('# A large tree')
            with self.assertRaisesRegex(ValueError,'old_growth requires'):load(e)

    @skipUnless(REAL,'requires local Chromium WebGL2')
    def test_old_brown_trunk_is_visible_under_the_same_lens_and_wind_does_not_move_roots(self):
        _,old,shots=three_old_tree_story.setup()
        _,regular,_=three_old_tree_story.setup(False)
        cast={k['id']:k for k in self.cast}
        s=deepcopy(shots['shots'][0]);s['actors']=[];s['camera']=s['camera'][:1]
        def renderer(worlds):
            return Renderer(project(),cast,{a['id']:a for a in worlds},treatment=shots)
        with renderer(regular) as r:
            no=np.asarray(r.frame(s,.51,.51,(270,480)))
        with renderer(old) as r:
            a=np.asarray(r.frame(s,.51,.51,(270,480)))
            b=np.asarray(r.frame(s,1.51,1.51,(270,480)))
            self.assertTrue(np.array_equal(a,np.asarray(r.frame(s,.51,.51,(270,480)))))
        shift=np.max(np.abs(a.astype(int)-no.astype(int)),axis=2)
        self.assertGreater(np.count_nonzero(shift[95:390]>14),3000)
        wind=np.max(np.abs(a.astype(int)-b.astype(int)),axis=2)
        self.assertGreater(np.count_nonzero(wind[:270]>12),120)
        self.assertLess(np.count_nonzero(wind[340:]>12),20)
