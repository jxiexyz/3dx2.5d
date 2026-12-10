import copy
import unittest
from pathlib import Path
import tempfile
from PIL import Image,ImageDraw
import numpy as np

from kampung import weather,bilik
from kampung.model import validate,plan
from kampung.cli import init
from kampung.camera import Camera
from kampung.render import Renderer
from kampung.style import palette
from kampung.world import World
from examples.weather_story import data,author,FRAMES,FPS


class Weather(unittest.TestCase):
    def test_playable_cli_fixture_and_delayed_thunder(self):
        with tempfile.TemporaryDirectory() as d:
            ep=Path(d)/'weather';init(ep);author(ep);result=plan(ep)
            self.assertEqual(result['frames'],sum(FRAMES))
            self.assertEqual(len(result['timeline']),6)
            import json
            spec=json.loads((ep/'treatment.json').read_text())
            cue=next(x for x in spec['audio'] if x['file']=='audio/guntur.wav')
            self.assertAlmostEqual(cue['start']-data()[3]['trigger'],.64)
            self.assertEqual(cue['role'],'fx')

    def test_profile_phase_and_key_interpolation(self):
        _,worlds,_,_=data()
        w={v['id'].split('_')[-1]:World(v) for v in worlds}
        self.assertIsNone(w['cerah'].weather)
        c={k:w[k].weather.conditions(0.) for k in ('mendung','angin','hujan','badai')}
        self.assertGreater(c['mendung'].cloud,.7)
        self.assertEqual(c['mendung'].rain,0)
        self.assertEqual(c['mendung'].wind,0)
        self.assertGreater(c['angin'].wind,.8)
        self.assertEqual(c['angin'].rain,0)
        dry=copy.deepcopy(worlds[-1])
        dry['weather']['profile']='lightning';dry['weather'].pop('bounds')
        lightning=World(dry).weather
        self.assertEqual(lightning.conditions(data()[3]['trigger']+.096).rain,0.)
        self.assertGreater(lightning.conditions(data()[3]['trigger']+.096).flash,.8)
        self.assertGreater(c['hujan'].rain,.7)
        d=copy.deepcopy(worlds[3])
        d['weather']['keys']=[dict(t=0,strength=0),dict(t=2,strength=1,ease='smooth')]
        q=World(d).weather
        self.assertEqual(q.conditions(0).wind,0)
        self.assertAlmostEqual(q.conditions(1).wind,.5)
        self.assertEqual(q.conditions(2).wind,1.)

    def test_shelter_and_rain_repeat_by_time_not_frame_order(self):
        _,worlds,shots,_=data();w=World(worlds[2]); q=w.weather;h=w.decks[0]
        # No drop heads/tails can be emitted through a roof, even before projection.
        self.assertTrue(q.sheltered((h.x,h.floor+1.,h.z)))
        self.assertTrue(q.sheltered(h.point(0.,h.floor+.30,(h.edge-h.hd)*.5)))
        self.assertFalse(q.sheltered(h.point(h.hw+1.2,.30,-h.hd)))
        c=Camera.at(450,800,shots[2]['camera'],1.)
        render=lambda t:q.streaks(w,c,t,q.conditions(t))
        a=render(4.5); self.assertTrue(a)
        self.assertGreater(sum(len(x) for _,x in a),6)
        self.assertNotEqual(a,render(4.74)); self.assertEqual(a,render(4.5))

    def test_weather_does_not_paint_rain_on_solid_interior_walls(self):
        c,worlds,shots,_=data();s=shots[-1]; w=worlds[-1]
        p=dict(width=360,height=640,fps=24,palette='rimba_night',captions='off')
        r=Renderer(p,{x['id']:x for x in c},{w['id']:w})
        total=sum(FRAMES[:-1])/FPS+.46
        a=np.array(r.frame(s,.46,total))
        wr=r.worlds[s['world']];wr.weather.rain_sources=()
        b=np.array(r.frame(s,.46,total))
        delta=np.any(a!=b,axis=-1)
        self.assertGreater(delta.sum(),12)
        cam=Camera.at(360,640,s['camera'],.46)
        self.assertTrue(wr.decks[0].inside(cam.eye))
        deck=wr.decks[0]
        mask=Image.new('L',(360,640));d=ImageDraw.Draw(mask)
        for op in bilik.openings(deck):
            if not op.open:continue
            xy=cam.polygon(bilik.rectangle(deck,op.side,*op.spans,op.bottom,op.top))
            if len(xy)>=3:d.polygon(xy,fill=255)
        self.assertFalse(np.any(delta & (np.array(mask)==0)))

    def test_real_dry_wind_moves_canopy_without_moving_tree_anchors(self):
        _,w,shots,_=data();ww=World(w[3])
        before={key:tuple(ob['at']) for key,ob in ww.objects.items()}
        cam=Camera.at(450,800,shots[3]['camera'],1.)
        p=palette('rimba_day')
        def plants(t):
            im=Image.new('RGB',(450,800));d=ImageDraw.Draw(im)
            for o in ww.objects.values():
                if o['kind'] in ('tree','bamboo'):ww.plant(d,cam,p,o,t,0)
            return np.array(im)
        a=plants(.2); b=plants(1.44)
        self.assertGreater(np.any(a!=b,axis=-1).sum(),1200)
        self.assertTrue(np.array_equal(a,plants(.2)))
        self.assertEqual(before,{key:tuple(ob['at']) for key,ob in ww.objects.items()})
        self.assertEqual(ww.weather.conditions(.2).rain,0)

    def test_single_bounded_lightning_pulse_and_timing_guard(self):
        _,worlds,takes,c=data();q=World(worlds[-1]).weather;on=c['trigger']
        measure=[q.conditions(on+i*.01).flash for i in range(90)]
        im=Image.new('RGB',(50,60),(48,65,76))
        stage=q.conditions(on+.096)
        out=np.array(weather.illuminate(im,stage)).astype('int16')
        b=np.array(weather.illuminate(im,q.conditions(on-.5))).astype('int16')
        self.assertLessEqual(abs(out-b).max(),12)
        peaks=sum(m>l and m>r for l,m,r in zip(measure,measure[1:],measure[2:]))
        self.assertEqual(peaks,1)
        self.assertEqual(measure[-1],0)
        w=copy.deepcopy(worlds[-1]);w['weather']['lightning'].append(dict(t=on+1,at=[2,12]))
        validate('worlds',[w])
        with self.assertRaisesRegex(ValueError,'at least 4 s'):weather.validate(w)
        w=copy.deepcopy(worlds[-1]);w['weather']['lightning'][0]['t']=.25
        with self.assertRaisesRegex(ValueError,'visible shot'):weather.check_timeline({w['id']:w},dict(shots=takes),24)
