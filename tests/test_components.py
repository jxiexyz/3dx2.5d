"""Local reusable components: schema, material variants, and actual moving contact."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import math

import numpy as np

from examples import three_component_workshop as demo
from kampung import components,composition,gesture,character_art,hand_continuity
from kampung.camera import Camera
from kampung.model import load,write,plan,compiled,source_hash
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World


def seed(ep):
    c,w,t=demo.stage()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_day','captions':'off'}
    for k,v in [('project',p),('cast',c),('worlds',w),('treatment',t),('components',demo.library())]:
        write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Local scenery kit')
    return p,c,w,t


class LocalComponentsTests(TestCase):
    def test_one_definition_multiple_in_scene_placements_and_precise_inventory(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);seed(ep)
            p,cast,ws,t=load(ep)
            inv=components.inventory(ep)
            self.assertEqual(len(inv['components']),2)
            self.assertEqual(len(inv['placements']),4)
            items={d['id']:d for d in inv['placements']}
            self.assertEqual(items['bangku_cap']['component'],items['cap_kedua']['component'])
            a=ws['tepian_cap']['objects'][-2];b=ws['halaman_pahat']['objects'][-2]
            self.assertEqual(len(a['parts']),len(b['parts']))
            self.assertNotEqual(a['parts'][0]['color'],b['parts'][0]['color'])
            self.assertAlmostEqual(items['bangku_cap']['sockets_m']['handle_contact'][0],.518,places=5)
            b1=components.socket(World(ws['halaman_pahat']),dict(object='cap_kedua',socket='handle_contact'),0)
            self.assertEqual(list(b1),list(items['cap_kedua']['sockets_m']['handle_contact']))
            self.assertGreater(math.dist(b1,items['bangku_cap']['sockets_m']['handle_contact']),4.)

    def test_named_contact_recomputes_through_the_actual_part_turn_and_rig(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);seed(ep)
            p,cast,ws,t=load(ep)
            s=t['shots'][0];a=s['actors'][0]; w=World(ws['tepian_cap'])
            key=a['gestures'][0]['socket']
            top=components.socket(w,key,1.05)
            down=components.socket(w,key,1.68)
            self.assertAlmostEqual(top[1]-down[1],.15,delta=.007)
            self.assertEqual(components.socket(w,key,2.7),top)
            for f in (27,33,39,45,53,61):
                tm=f/24;aim=components.socket(w,key,tm)
                m=character_art.joints(w,cast[a['id']],a,tm,Camera.at(1080,1920,s['camera'],tm))[0]
                got=gesture.targets(a,tm,w,tm)
                self.assertEqual(got[1][0],aim)
                self.assertAlmostEqual(got[1][1],1.)
                hand_continuity.assign(m,m['height'],got)
                self.assertLess(math.dist(aim,m['hands'][1]),.018)
            moved={key['object']:{}}
            with self.assertRaisesRegex(ValueError,'handoff grip'):
                components.socket(w,key,1.24,moved)

    def test_reject_dangling_actor_source_motions_materials_and_illegal_metadata(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);p,c,w,t=seed(ep)
            bad=deepcopy(w);bad[0]['instances'][0]['component']='imaginary'
            write(ep/'worlds.json',bad)
            with self.assertRaisesRegex(ValueError,'unknown component'):load(ep)
            bad=deepcopy(w);bad[0]['instances'][1]['materials']={'missing':'#000000'}
            write(ep/'worlds.json',bad)
            with self.assertRaisesRegex(ValueError,'unknown material overrides'):load(ep)
            bad=deepcopy(w);bad[0]['instances'][0]['motion']['leeever']=bad[0]['instances'][0]['motion']['lever']
            write(ep/'worlds.json',bad)
            with self.assertRaisesRegex(ValueError,'unknown parts'):load(ep)
            bad=deepcopy(w);bad[0]['instances'][0]['motion']['lever']['turn'][-1]['t']=11.
            write(ep/'worlds.json',bad)
            with self.assertRaisesRegex(ValueError,'past the episode'):load(ep)
            write(ep/'worlds.json',w)
            bad=deepcopy(t);bad['shots'][0]['actors'][0]['gestures'][0]['socket']['socket']='imaginary'
            write(ep/'treatment.json',bad)
            with self.assertRaisesRegex(ValueError,'unknown component socket'):load(ep)
            write(ep/'treatment.json',t)
            bad=demo.library();bad['components'][0]['script']='not supported'
            write(ep/'components.json',bad)
            with self.assertRaisesRegex(ValueError,'Additional properties'):load(ep)
            bad=demo.library();bad['components'][0]['sockets'][0]['at']=[7.,7.,7.]
            write(ep/'components.json',bad)
            with self.assertRaisesRegex(ValueError,'touch its owning part'):load(ep)

    def test_local_material_edit_reopens_plan_approval_fingerprint_and_rejects_symlinks(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);seed(ep)
            old=plan(ep)['source_hash'];self.assertEqual(old,source_hash(ep))
            data=demo.library();data['components'][0]['materials']['paper']='#eeccaa'
            write(ep/'components.json',data)
            self.assertNotEqual(old,source_hash(ep))
            with self.assertRaisesRegex(ValueError,'stale plan'):compiled(ep)
            f=ep/'components.json';alternate=ep/'alternate.json'
            f.rename(alternate);f.symlink_to(alternate)
            with self.assertRaisesRegex(ValueError,'symlink not allowed'):load(ep)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL2')
    def test_real_webgl_frame_moves_held_lever_and_reuses_the_same_model_in_second_view(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);seed(ep)
            p,c,w,t=load(ep)
            s=t['shots'][0]; still=deepcopy(s);still['actors'][0].pop('gestures')
            q=dict(id='bangku_cap',socket='handle_contact')
            def location(tm):
                c0=Camera.at(450,800,s['camera'],tm)
                x,y=c0.point(components.socket(World(w[s['world']]),dict(object=q['id'],socket=q['socket']),tm))
                return round(x),round(y)
            with Renderer(p,c,w,treatment=t) as r:
                a=np.asarray(r.frame(s,1.28,1.28,(450,800)))
                b=np.asarray(r.frame(still,1.28,1.28,(450,800)))
                self.assertTrue(np.array_equal(a,np.asarray(r.frame(s,1.28,1.28,(450,800)))))
                sec=np.asarray(r.frame(t['shots'][1],.74,4.115,(450,800)))
            x,y=location(1.28)
            delta=np.max(np.abs(a[y-22:y+32,x-22:x+35].astype(int)-b[y-22:y+32,x-22:x+35]),axis=2)
            self.assertGreater(np.count_nonzero(delta>18),25)
            compare=deepcopy(w);state=compare['halaman_pahat']
            state['objects']=[o for o in state['objects'] if o['id']!='cap_kedua']
            with Renderer(p,c,compare,treatment=t) as r:
                no=np.asarray(r.frame(t['shots'][1],.74,4.115,(450,800)))
            self.assertGreater(np.count_nonzero(np.max(np.abs(sec.astype(int)-no),axis=2)>15),750)
