"""Verify real environment lettering: surface attachment, bounds, rejection and WebGL."""
from copy import deepcopy
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

import numpy as np

from examples import three_signage_story as demo
from kampung import signage,three_geometry
from kampung.camera import Camera
from kampung.model import compiled,load,plan,write
from kampung.render import Renderer
from kampung.style import ROOT,json_read,palette
from kampung.world import World


def fixture(ep):
    c,w,t=demo.stage()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_day','captions':'off'}
    for f,v in [('project',p),('cast',c),('worlds',[w]),('treatment',t),('components',demo.library())]:
        write(ep/(f+'.json'),v)
    (ep/'story.md').write_text('# Test environmental text',encoding='utf-8')
    return p,w


def region(sign,runtime,shot,t,e):
    c=Camera.at(450,800,shot['camera'],t)
    x,y=zip(*(c.point(a) for a in sign.points(runtime,e)))
    return np.s_[max(0,int(min(y))):min(800,math.ceil(max(y))),
                 max(0,int(min(x))):min(450,math.ceil(max(x)))]


class SignageTests(TestCase):
    def test_measured_faces_and_both_sides_move_with_the_same_part(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);fixture(ep)
            _,_,w,_=load(ep)
            run=World(w['gang_pasar'])
            board,wall,front,back=run.signs
            self.assertTrue(wall.receiver)
            self.assertGreater(math.dist(front.points(run,0)[0],front.points(run,1.4)[0]),.14)
            self.assertLess(math.dist(front.points(run,0)[0],back.points(run,0)[1]),.0024)
            self.assertLess(math.dist(front.points(run,1.4)[0],back.points(run,1.4)[1]),.0024)
            self.assertEqual(board.points(run,0),board.points(run,3.4))
            p=palette('rimba_day')
            geo=three_geometry.geometry(run,p)
            dynamic=three_geometry.movement(run,p,1.4,{}, {})
            self.assertEqual([q['id'] for q in geo['signs']],['nama_warung','cat_menu','spanduk','spanduk_balik'])
            self.assertEqual([q['id'] for q in dynamic['signs']],['spanduk','spanduk_balik'])
            self.assertEqual(dynamic['signs'][0]['panel'],front.points(run,1.4))
            self.assertTrue(geo['signs'][0]['map'].startswith('iVBOR'))
            moved=dict(plang={**board.host,'_world_origin':(-1.,.7,4.)})
            rows=three_geometry.movement(run,p,1.4,{},moved)
            self.assertEqual(rows['signs'][0]['panel'],board.points(run,1.4,moved))
            self.assertGreater(math.dist(rows['signs'][0]['panel'][0],board.points(run,1.4)[0]),2.)

    def test_invalid_wall_area_overlaps_faces_glyphs_and_legacy(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);p,w=fixture(ep)
            for index,key,value,error in (
                (1,'target',dict(w['signage'][1]['target'], rect=[-.7,.7,.7,1.5]),'door/window'),
                (0,'target',dict(w['signage'][0]['target'], part='wrong'),'real box'),
                (0,'target',dict(w['signage'][0]['target'], uv=[0.,.1,.95,.98]),'inside the selected face'),
                (2,'text','Pagi 🎃','unsupported glyph'),
                (2,'text','Pagi\n\nSore','nonblank'),
                (2,'text','a\x00b','left-to-right'),
                (3,'target',dict(w['signage'][2]['target']),'regions overlap'),
                (0,'script','random','Additional properties'),
            ):
                bad=deepcopy(w);bad['signage'][index][key]=value
                write(ep/'worlds.json',[bad])
                with self.subTest(error=error),self.assertRaisesRegex(ValueError,error):load(ep)
            write(ep/'worlds.json',[w])
            p.pop('renderer')
            write(ep/'project.json',p)
            with self.assertRaisesRegex(ValueError,'requires project.renderer: threejs'):load(ep)

    def test_latin_font_text_wrap_and_local_plan_fingerprint(self):
        self.assertEqual(signage._front_text('TAHU   •  ES TE\u0301H < 10','market'),'TAHU • ES TÉH < 10')
        fit=signage._layout('KOPI SUSU BAWA GELAS',1.02,.81,.46,.08,True)
        self.assertGreater(len(fit[4]),1)
        self.assertLessEqual(len(fit[4]),3)
        self.assertIsNone(signage._layout('PENGELOLAAN'*10,1.02,.81,.4,.08,True))
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);_,w=fixture(ep)
            old=plan(ep)['source_hash']
            w['signage'][0]['text']='KEDAI BU IMA'
            write(ep/'worlds.json',[w])
            with self.assertRaisesRegex(ValueError,'stale plan'):compiled(ep)
            self.assertNotEqual(plan(ep)['source_hash'],old)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL2')
    def test_real_front_letters_reverse_letters_and_post_occlusion(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);fixture(ep)
            p,c,w,t=load(ep); wid='gang_pasar'
            front,clear,reverse=t['shots']; marks=((front,1.31,1.31),(clear,1.0,3.625),(reverse,1.23,6.522))
            def frames(rows,which):
                worlds=deepcopy(w)
                change=worlds[wid]
                change['signage']=[x for x in change['signage'] if x['id'] in rows]
                if which=='no_post':
                    change['objects']=[o for o in change['objects'] if o['id']!='tiang_gang']
                with Renderer(p,c,worlds,treatment=t) as r:
                    return [np.asarray(r.frame(s,u,e,(450,800))).astype(np.int16) for s,u,e in marks]
            ids={x['id'] for x in w[wid]['signage']}
            on=frames(ids,'post');off=frames(set(),'post')
            no_post=frames(ids,'no_post');no_both=frames(set(),'no_post')
            only_front=frames({'spanduk'},'post')
            differences=[np.max(np.abs(a-b),axis=2)>5 for a,b in zip(on,off)]
            hidden=np.max(np.abs(no_post[0]-no_both[0]),axis=2)>5
            post_pixels=np.max(np.abs(no_both[0]-off[0]),axis=2)>8
            self.assertGreater(np.count_nonzero(hidden & post_pixels),15)
            # Discard mixed-coverage antialiased boundary pixels. Interior
            # post samples must never show the distant sign through the wood.
            solid_post=post_pixels[1:-1,1:-1] & post_pixels[2:,1:-1] & post_pixels[:-2,1:-1]
            solid_post &= post_pixels[1:-1,2:] & post_pixels[1:-1,:-2]
            self.assertEqual(np.count_nonzero(differences[0][1:-1,1:-1] & solid_post),0)
            run=World(w[wid])
            for sign in run.signs[:3]:
                self.assertGreater(np.count_nonzero(differences[1][region(sign,run,*marks[1])]),45,sign.id)
            self.assertGreater(np.count_nonzero(differences[2][region(run.signs[-1],run,*marks[2])]),45)
            self.assertTrue(np.array_equal(only_front[2],off[2]))
            self.assertTrue(np.array_equal(only_front[0][0:100],off[0][0:100]))

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL2')
    def test_night_text_responds_locally_to_actual_world_practical(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);fixture(ep)
            p,c,w,t=load(ep);wid='gang_pasar'
            p['palette']='rimba_night'
            shot=t['shots'][1];tm=1.23;elapsed=tm+2.625
            # One temporary exterior practical lights the wall paint from its
            # right edge, not an untethered animated flare.
            lamp=next(o for o in w[wid]['objects'] if o['id']=='lampu_warung')
            lamp['mount'].update(center=-.83,height=1.30)
            lamp.update(radius=2.18,intensity=1.60)
            run=World(w[wid]);roi=region(run.signs[1],run,shot,tm,elapsed)
            def render(states,sign):
                a=deepcopy(w)
                a[wid]['signage']=[r for r in a[wid]['signage'] if sign and r['id']=='cat_menu']
                if not states:a[wid]['objects']=[o for o in a[wid]['objects'] if o['id']!=lamp['id']]
                with Renderer(p,c,a,treatment=t) as r:
                    return np.asarray(r.frame(shot,tm,elapsed,(450,800))).astype(np.int16)[roi]
            dark=render(False,True);bare=render(False,False);lit=render(True,True)
            letters=np.max(np.abs(dark-bare),axis=2)>6
            self.assertGreater(np.count_nonzero(letters),80)
            delta=lit[:,:,0]-dark[:,:,0]
            self.assertGreater(float(np.percentile(delta[letters],75)),9.)
