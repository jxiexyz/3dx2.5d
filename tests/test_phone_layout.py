"""Local authored glass layouts, bounded scroll and actual Three.js pictures."""
from copy import deepcopy
import os
from unittest import TestCase,skipUnless

from PIL import Image, ImageChops
import numpy as np
from kampung import model,phone_layout,phone_screen,pov,pov_art
from kampung.render import Renderer
from kampung.world import World
from kampung.zoom import view
from examples.three_phone_layouts import data,family,weather


class PhoneLayoutTests(TestCase):
    def test_distinct_data_routes_and_seekable_scroll(self):
        doc,keys=family()
        a=phone_screen.sample(doc,keys,.4); b=phone_screen.sample(doc,keys,1.49)
        z=phone_screen.sample(doc,keys,2.1)
        self.assertEqual(a.offsets,{})
        self.assertAlmostEqual(b.offsets['messages'],.215)
        self.assertEqual(z.offsets,{'messages':.43})
        self.assertEqual(phone_screen.sample(doc,keys,1.49),b)
        doc,keys=weather()
        a=phone_screen.sample(doc,keys,1.499)
        b=phone_screen.sample(doc,keys,1.50); c=phone_screen.sample(doc,keys,3.1)
        self.assertIs(a.page,doc['pages']['weather'])
        self.assertIs(b.page,doc['pages']['map'])
        self.assertAlmostEqual(c.brightness,.79)
        self.assertTrue(phone_screen.touch_frame(keys,1.5).pressed)
        self.assertFalse(phone_screen.touch_frame(keys,1.4).pressed)
        self.assertEqual(len(phone_screen.review(dict(screen_timeline=keys),24)),2)

    def test_schema_closes_unknown_inputs_and_model_checks_linked_bounds(self):
        p,c,w,t=data('weather');model.validate('worlds',[w]);model.validate('treatment',t)
        c={a['id']:a for a in c}
        doc=w['handheld'][0]['screen']
        for alias in ('version','initial','pages'):
            q=deepcopy(w); x=q['handheld'][0]['screen']
            if alias=='version':x['version']=99
            if alias=='initial':x['initial']='unknown'
            if alias=='pages':x['pages']['weather']['layers'][0]['network']='https://example.invalid'
            with self.subTest(alias=alias), self.assertRaises(ValueError):
                model.validate('worlds',[q]);World(q)
        bad=deepcopy(w);bad['handheld'][0]['screen']['pages']['weather']['layers'][0]['box'][3]=2.
        with self.assertRaisesRegex(ValueError,'inside their canvas'):World(bad)
        s=deepcopy(t['shots'][0]);s['pov']['hands'][0]['screen_timeline'][0]['page']='missing'
        with self.assertRaisesRegex(ValueError,'unknown phone page'):pov.verify(s,World(w),c,24)
        p,c,w,t=data('chat');c={a['id']:a for a in c};s=t['shots'][0]
        for val,msg in [({'id':'missing','to':.43,'duration':.66},'unknown viewport'),
                        ({'id':'messages','to':2.43,'duration':.66},'overflows')]:
            q=deepcopy(s);q['pov']['hands'][0]['screen_timeline'][0]['viewport_scroll']=val
            with self.assertRaisesRegex(ValueError,msg):pov.verify(q,World(w),c,24)

    def test_real_painted_header_and_footer_are_unchanged_by_clipped_scroll(self):
        doc,keys=family()
        def pane(t):
            out=Image.new('RGB',(300,600))
            phone_layout.draw(out,phone_screen.sample(doc,keys,t))
            return out
        a,b=pane(.8),pane(2.1)
        x,y,u,v=ImageChops.difference(a,b).getbbox()
        self.assertTrue(17<=x<u<=283 and 150<=y<v<=483)
        self.assertNotEqual(pane(1.4).tobytes(),pane(.8).tobytes())

    def test_original_text_and_generic_drawn_strip_remain_supported(self):
        base={'title':'Jam','body':['Pulang.']}
        cols=[{'start':i,'cells':0,'stop':0.,'strip':['leaf','plum','bell','star']} for i in range(3)]
        q=[dict(at=.5,title='Peraga gerak',body=['Tiga strip'],reels=dict(columns=cols))]
        before=Image.new('RGB',(130,280));after=before.copy()
        pov_art._display(before,(0,0,*before.size),base,phone_screen.sample(base,q,.1))
        pov_art._display(after,(0,0,*after.size),base,phone_screen.sample(base,q,.5))
        self.assertIsNotNone(ImageChops.difference(before,after).getbbox())

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_actual_held_page_and_thumb_change_inside_phone_local_area(self):
        p,c,w,t=data('weather'); c={a['id']:a for a in c};s=t['shots'][0]
        static=deepcopy(s);static['pov']['hands'][0].pop('screen_timeline')
        with Renderer(p,c,{w['id']:w},treatment=t) as r:
            size=(450,800)
            at=2.2
            a=r.frame(static,at,at,size); b=r.frame(s,at,at,size)
            camera=view(*size,s,at,World(w),c,at)
            hand=pov.hands(s,camera,at,World(w))[0]
            left,right=pov_art._card(hand)
            x,y,u,v=ImageChops.difference(a,b).getbbox()
            self.assertTrue(left[0]<x<u<right[0] and left[1]<y<v<right[1])
            at=1.38
            a=r.frame(static,at,at,size); b=r.frame(s,at,at,size)
            d=np.asarray(ImageChops.difference(a,b)).max(2)
            yy,xx=np.nonzero(d>12)
            self.assertGreater(len(xx),20)
            self.assertGreater(yy.min(),size[1]*.58) # lower thumb only before tab cue
