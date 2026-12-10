"""Rig wear and fixed civilian props across real native view changes."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import math
import os

import numpy as np

from examples import three_civilian_wardrobe
from examples.continuity_rehearsal import box,prop
from kampung.camera import Camera
from kampung import carry,character_art
from kampung.crowd import Group,_draw_stamp,atlas
from kampung.model import load,validate,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.world import World


def setup():
    c,w,t=three_civilian_wardrobe.stage()
    return ({**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
             'palette':'rimba_day','captions':'off'},
            {a['id']:a for a in c},{a['id']:a for a in w},t)


class CivilianGearTests(TestCase):
    def test_actual_wrist_and_spine_contact_and_continuity(self):
        p,c,w,t=setup(); r=carry.Registry.compile(t);w=World(next(iter(w.values())))
        s=t['shots'][1];cam=Camera.at(1080,1920,s['camera'],.71)
        gear,costumes=carry.actor_gear(w,c,s,cam,.71,{},r)
        self.assertEqual({m['id'] for m in gear},{'ransel_raka','paket_raka','keranjang_nia'})
        a=s['actors'][0];m=character_art.joints(w,c[a['id']],a,.71,cam)[0]
        by={o['id']:o for o in gear}
        self.assertAlmostEqual(math.dist(by['paket_raka']['_world_origin'],m['hands'][0]),0.)
        self.assertLess(by['ransel_raka']['_world_origin'][2],m['chest'][2]-.18)
        self.assertEqual(costumes[a['id']]['back'],'#956348')
        for a,b in zip(t['shots'],t['shots'][1:]):
            before,after=(dict((q['id'],q['_world_origin']) for q in carry.actor_gear(
                w,c,s,Camera.at(1080,1920,s['camera'],at),at,{},r)[0]) for s,at in ((a,a['duration']),(b,0.)))
            self.assertEqual(before.keys(),after.keys())
            self.assertLess(max(math.dist(x,after[k]) for k,x in before.items()),.075)
            self.assertLess(math.dist(before['ransel_raka'],after['ransel_raka']),.014)

    def test_normal_model_schema_owner_mount_conflicts_and_sized_custom_piece(self):
        p,c,w,t=setup()
        validate('cast',list(c.values()))
        validate('treatment',t)
        carry.verify(p,c,w,t)
        m=deepcopy(t);first=m['carry_items'][0];first['owner']='unknown'
        with self.assertRaisesRegex(ValueError,'illustrated human'):carry.verify(p,c,w,m)
        m=deepcopy(t);m['carry_items'].append({**m['carry_items'][0],'id':'also_a_pack'})
        with self.assertRaisesRegex(ValueError,'one item per physical mount'):carry.verify(p,c,w,m)
        m=deepcopy(t);m['carry_items'][1]['parts']=m['carry_items'][1]['parts'][:1]
        with self.assertRaisesRegex(ValueError,'touch its grip'):carry.verify(p,c,w,m)
        m=deepcopy(t); m['carry_items'][2]['mount']='back'
        with self.assertRaisesRegex(ValueError,'not authored for back'):carry.verify(p,c,w,m)
        m=deepcopy(t); m['carry_items'][2]['size']=[.58,.32,.40]
        with self.assertRaisesRegex(ValueError,'one hand supports'):carry.verify(p,c,w,m)
        m=deepcopy(t);m['shots'][0]['actors'][1]['gestures']=[dict(hand='right')]
        with self.assertRaisesRegex(ValueError,'gesture hand'):carry.verify(p,c,w,m)
        with self.assertRaisesRegex(ValueError,'requires project.renderer'):carry.verify({**p,'renderer':'legacy'},c,w,t)
        with TemporaryDirectory() as temp:
            ep=Path(temp);(ep/'story.md').write_text('# Market')
            for k,v in [('project',p),('cast',list(c.values())),('worlds',list(w.values())),('treatment',t)]:
                write(ep/(k+'.json'),v)
            pp,cc,ww,tt=load(ep)
            self.assertEqual(len(tt['carry_items']),3)
            self.assertTrue(all('wardrobe' in e for e in cc.values()))

    def test_rear_and_profile_custom_crowd_art_stable_for_each_person(self):
        p,c,w,t=setup();cfg=t['crowds'][0];world=World(next(iter(w.values())))
        a=Group(cfg,world);again=Group(deepcopy(cfg),world)
        self.assertEqual(a.pack,again.pack)
        self.assertEqual(a.people,again.people)
        self.assertGreaterEqual(len({e.style for e in a.people}),5)
        look=cfg['looks'][2];pal=palette('rimba_day')
        for i in (0,1,2,3):
            old=np.asarray(_draw_stamp(pal,2,'earth',i,3))
            v=np.asarray(_draw_stamp(pal,2,'earth',i,3,look))
            self.assertGreater(np.count_nonzero(np.max(np.abs(v.astype(int)-old),axis=2)>22),140)
        back_with=np.asarray(_draw_stamp(pal,2,'earth',2,3,look))
        back_off=np.asarray(_draw_stamp(pal,2,'earth',2,3,{k:v for k,v in look.items() if k!='carry'}))
        self.assertGreater(np.count_nonzero(np.max(np.abs(back_with.astype(int)-back_off),axis=2)>22),80)
        sheet=atlas('rimba_day',{a.pack},False)
        self.assertEqual(sheet['wardrobes'],[a.var])
        self.assertLess(max(sheet['width'],sheet['height']),4096)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_real_reverse_has_pack_and_front_no_back_panel_over_face(self):
        p,c,w,t=setup();t.pop('crowds')
        none=deepcopy(t);none.pop('carry_items')
        def pair(t):
            with Renderer(p,c,w,treatment=t) as r:
                return [np.asarray(r.frame(s,.82,.82,(360,640))) for s in (t['shots'][0],t['shots'][2])]
        front,rear=pair(t);front0,rear0=pair(none)
        self.assertGreater(np.count_nonzero(np.max(np.abs(rear.astype(int)-rear0),axis=2)>18),350)
        a=t['shots'][0]['actors'][0];c0=Camera.at(360,640,t['shots'][0]['camera'],.82)
        head=character_art.joints(World(next(iter(w.values()))),c[a['id']],a,.82,c0)[0]['head']
        x,y=(round(z) for z in c0.point(head))
        self.assertTrue(np.array_equal(front[y-7:y+6,x-7:x+6],front0[y-7:y+6,x-7:x+6]))

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_native_held_parcel_and_actor_both_hidden_by_a_solid_wall(self):
        p,c,_,t=setup();s=deepcopy(t['shots'][0]);s['actors']=s['actors'][:1];s['world']='yard'
        owner=s['actors'][0]['id']
        t=dict(shots=[s],audio=[],carry_items=[q for q in t['carry_items'] if q['owner']==owner])
        screen=prop('panel',[0,8.6],[box('opaque','#675d53',[-2.25,0,-.15],[2.25,2.43,.15])])
        w={'yard':dict(id='yard',objects=[screen])}
        with Renderer(p,c,w,treatment=t) as r:
            a=np.asarray(r.frame(s,.6,.6,(270,480)))
            empty={**s,'actors':[]}
            b=np.asarray(r.frame(empty,.6,.6,(270,480)))
        self.assertTrue(np.array_equal(a,b))
