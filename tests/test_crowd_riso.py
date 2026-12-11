"""Riso crowd tests use the ordinary art selector and actual atlas builder."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
import os

import numpy as np
from kampung import crowd, crowd_riso as art, model
from kampung.camera import Camera
from kampung.cli import init
from kampung.render import Renderer
from kampung.style import ROOT, json_read, palette
from kampung.world import World
from examples.continuity_rehearsal import prop,box
from test_three_crowd import setup


def delta(a,b):
    return np.abs(np.asarray(a).astype(int)-np.asarray(b)).max(2)


class CrowdRisoTests(TestCase):
    def test_new_projects_get_riso_without_retroactive_look_change(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'new'
            init(ep)
            p=json_read(ep/'project.json')
            self.assertEqual(p['crowd_art'],crowd.RISO)
            model.validate('project',p)
        p,c,w,t=setup()
        w0=World(w[t['crowds'][1]['world']])
        cfg=t['crowds'][1]
        legacy=crowd.Group(cfg,w0)
        modern=crowd.Group(cfg,w0,crowd.RISO)
        pinned=crowd.Group({**cfg,'art':'legacy'},w0,crowd.RISO)
        self.assertEqual(legacy.pack,pinned.pack)
        self.assertNotEqual(legacy.var,modern.var)
        self.assertEqual(legacy.people,modern.people)
        camera=Camera.at(1080,1920,t['shots'][1]['camera'],1.1)
        self.assertEqual([r[:4]+r[5:] for r in legacy.sample(camera,4.0)],
                         [r[:4]+r[5:] for r in modern.sample(camera,4.0)])
        self.assertEqual(crowd.audit({**p,'crowd_art':'kampung_riso'},c,w,t)[1][1]['groups'][0]['art'],crowd.RISO)

    def test_schema_and_keep_unimplemented_wardrobe_explicit(self):
        p,c,w,t=setup()
        p['crowd_art']='kampung_riso'
        safe={'hair':'short_part','pattern':'plain','garment':'trousers','face_shape':'round',
              'shirt':'#82715f','carry':{'kind':'backpack','mount':'back','color':'#594337'}}
        bads=[{'hair':'scarf'},{'garment':'shorts'},{'pattern':'dots'},
              {'wardrobe':{'outer':{'kind':'jacket','color':'#663b33'}}}]
        for bad in bads:
            q=deepcopy(t)
            q['crowds'][0]['looks']=[{**safe,**bad}]
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError,'select art: legacy'):
                crowd.verify(p,c,w,q,{})
            q['crowds'][0]['art']='legacy'
            model.validate('treatment',q); crowd.verify(p,c,w,q,{})
        t['crowds'][0]['looks']=[safe]
        model.validate('treatment',t); crowd.verify(p,c,w,t,{})
        for obj,key,kind in [(p,'crowd_art','project'),(t['crowds'][0],'art','treatment')]:
            old=obj.get(key); obj[key]='imagined'
            with self.assertRaises(ValueError):model.validate(kind,p if kind=='project' else t)
            if old is None:obj.pop(key)
            else:obj[key]=old

    def test_six_profiles_differ_and_have_consistent_new_views(self):
        p=palette('rimba_day')
        before=crowd._draw_stamp(p,1,'village',0,0)
        sig=set()
        for i in range(6):
            views=[crowd._draw_stamp(p,i,'village',f,0,art=crowd.RISO) for f in range(4)]
            sig.add(views[0].tobytes())
            self.assertGreater(np.count_nonzero(delta(views[0],before)>14),500)
            self.assertNotEqual(views[0].tobytes(),views[2].tobytes())
            self.assertNotEqual(views[1].tobytes(),views[3].tobytes())
            self.assertTrue(all(v.getchannel('A').getbbox() for v in views))
        self.assertEqual(len(sig),6)
        base=dict(skin='#ab8977',shirt='#a99d81')
        m=art.design(base,0,'village',{'hair':'long','shirt':'#586187','face_shape':'round'},base['shirt'])
        self.assertEqual(m['illustration']['model'],'ika')
        self.assertEqual(m['illustration']['palette']['shirt_base'],'#586187')
        self.assertEqual(m['face_shape'],'round')

    def test_props_follow_hand_and_rear_pack_from_supported_stamp(self):
        p=palette('rimba_day')
        def image(face,pose,look=None):
            return crowd._draw_stamp(p,0,'village',face,pose,look,art=crowd.RISO,scale=2)
        for pose in (2,6):
            with self.subTest(pose=pose):
                carry={'carry':dict(kind='basket',mount='right_hand',color='#ae9460')}
                self.assertGreater(np.count_nonzero(delta(image(1,pose,carry),image(1,pose))>18),210)
        pack={'carry':dict(kind='backpack',mount='back',color='#a99577')}
        self.assertGreater(np.count_nonzero(delta(image(2,0,pack),image(2,0))>18),230)
        self.assertGreater(np.count_nonzero(delta(image(0,8),image(0,0))>18),120)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_real_riso_depth_and_mixed_family_selectors(self):
        p,c,_,_=setup()
        p.update(crowd_art='kampung_riso')
        shot=dict(id='yard',world='test',duration=2.,type='wide',actors=[],camera=[
             dict(t=0,eye=[0.,1.28,-.18],look=[0.,1.22,5.],lens=.57,anchor=.48)])
        base=dict(id='resident',world='test',mode='residents',count=1,columns=1,at=[0.,5.],heading=180.)
        old=dict(base,id='pinned',art='legacy',at=[1.30,5.])
        occluder=prop('wall',[0.,2.81],[box('opaque','#62554e',[-.68,0,-.08],[.68,2.5,.08])])
        w={'test':dict(id='test',extent=15.,objects=[occluder])}
        wo={'test':{**w['test'],'objects':[]}}
        def draw(groups,world=w):
            t=dict(shots=[shot],audio=[],crowds=groups)
            with Renderer(p,c,world,treatment=t) as r:
                a=r.frame(shot,.63,.63,(360,640))
                return a
        self.assertTrue(np.array_equal(draw([base]),draw([])))
        riso,legacy=draw([base],wo),draw([{**base,'art':'legacy'}],wo)
        self.assertGreater(np.count_nonzero(delta(riso,legacy)>12),200)
        both=draw([base,old],wo)
        self.assertGreater(np.count_nonzero(delta(riso,both)>12),200)
