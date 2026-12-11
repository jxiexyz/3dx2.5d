"""Verification at authored cut times and in the real phone pixels."""
from copy import deepcopy
import os
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase,skipUnless

from PIL import ImageChops
import numpy as np
from examples.three_phone_screen import data,author
from kampung import model,phone_screen,pov,pov_art
from kampung.cli import init
from kampung.render import Renderer
from kampung.world import World
from kampung.zoom import view


class PhoneScreenTests(TestCase):
    def setUp(self):
        self.p,c,self.world,self.t=data()
        self.cast={a['id']:a for a in c}
        self.s=self.t['shots'][0]
        self.h=self.s['pov']['hands'][0]
        self.base=self.world['handheld'][0]['screen']

    def test_keys_do_not_reveal_early_and_seeking_is_pure(self):
        keys=deepcopy(self.h['screen_timeline'])
        self.assertIsNone(phone_screen.sample(self.base,keys,.999))
        first=phone_screen.sample(self.base,keys,1.)
        center=phone_screen.sample(self.base,keys,1.25)
        result=phone_screen.sample(self.base,keys,1.50)
        last=phone_screen.sample(self.base,keys,2.70)
        self.assertEqual((first.direction,first.progress,center.progress),(1,0.,.50))
        self.assertEqual((result.page['title'],last.page['title'],last.brightness),('Pos ronda','Pesan masuk',.79))
        self.assertEqual(phone_screen.sample(self.base,keys,1.25),center)
        self.assertEqual(self.h['screen_timeline'],keys)
        self.assertEqual(phone_screen.review(self.h,24)[1]['first_shot_frame'],65)

    def test_real_loader_rejects_wrong_prop_and_unreadable_interval(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'phone'
            init(ep);author(ep);model.load(ep)
        w=World(self.world)
        p=self.p
        for reason,key,change in [
            ('not overlap',0,dict(at=-.1)),('not overlap',1,dict(at=1.4)),
            ('phone disappears',1,dict(at=4.0)),('nonblank',0,dict(title=' '))]:
            with self.subTest(reason=reason,key=key):
                s=deepcopy(self.s);s['pov']['hands'][0]['screen_timeline'][key].update(change)
                with self.assertRaisesRegex(ValueError,reason):pov.verify(s,w,self.cast,p['fps'])
        model.validate('treatment',self.t)
        bad=deepcopy(self.t);bad['shots'][0]['pov']['hands'][0]['screen_timeline'][0]['brightness']=1.15
        with self.assertRaises(ValueError):model.validate('treatment',bad)
        w=deepcopy(self.world);w['handheld'][0]['kind']='flashlight'
        # The timeline itself verifies the linked prop even if render is not called.
        with self.assertRaisesRegex(ValueError,'use a held phone'):
            phone_screen.verify(self.h,w['handheld'][0],self.s,p['fps'],0.,4.125)

    def _compare(self,backend):
        size=(450,800)
        p={**self.p,'renderer':backend}
        s=self.s
        flat=deepcopy(s);flat['pov']['hands'][0].pop('screen_timeline')
        w=World(self.world);t=1.25;c=view(*size,s,t,w,self.cast,t)
        hand=pov.hands(s,c,t,w)[0];box=pov_art._card(hand)
        with Renderer(p,self.cast,{self.world['id']:self.world},treatment=self.t) as r:
            still=r.frame(flat,.6,.6,size)
            early=r.frame(s,.6,.6,size)
            self.assertEqual(still.tobytes(),early.tobytes())
            times=(t,1.7,3.1)
            comparisons=[(r.frame(flat,k,k,size),r.frame(s,k,k,size)) for k in times]
            self.assertEqual(comparisons[0][1].tobytes(),r.frame(s,t,t,size).tobytes())
        for before,a in comparisons:
            d=ImageChops.difference(before,a);x,y,u,v=d.getbbox()
            self.assertTrue(box[0][0]<x<u<box[1][0] and box[0][1]<y<v<box[1][1])
            self.assertGreater(np.count_nonzero(np.asarray(d).max(2)>7),100)
        screen=tuple(round(j) for xy in box for j in xy)
        old_mid,new_mid=comparisons[0]
        self.assertNotEqual(new_mid.crop(screen).tobytes(),comparisons[1][1].crop(screen).tobytes())
        old,new=comparisons[-1]
        self.assertLess(np.asarray(new.crop(screen)).mean(),np.asarray(old.crop(screen)).mean())

    def test_legacy_renderer_with_no_track_and_real_local_screen_change(self):
        self._compare('legacy')

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_hybrid_screen_scroll_keeps_phone_and_world_anchored(self):
        self._compare('threejs')
