import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kampung import cli,narrative
from kampung.model import load,write
from kampung.render import Renderer
from kampung.style import json_read
from examples.opening_home import author


class OpeningHandoff(unittest.TestCase):
    def command(self,ep,command,*args):
        log=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep),contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            result=cli.main([command,'--episode','opening',*args])
        return result,log.getvalue()

    def build(self,author_sources=True,option='--living'):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        e=Path(temp.name)/'shot'
        status,log=self.command(e,'init',option);self.assertEqual(status,0,log)
        if author_sources:author(e)
        return e

    def edit(self,ep,name,fn):
        p=ep/(name+'.json');row=json_read(p);fn(row);write(p,row)

    def test_recommended_init_sets_the_gate_before_any_assets(self):
        a=self.build(False);b=self.build(False,'--causal')
        self.assertIs(json_read(a/'project.json')['opening_gate'],True)
        self.assertNotIn('opening_gate',json_read(b/'project.json'))

    def test_normal_place_voice_title_and_actual_intro_walk_share_a_clock(self):
        e=self.build()
        report=narrative.report_for(e,load(e))
        self.assertEqual(report['issues'],[])
        p=report['opening'];self.assertTrue(p['title_over_place'])
        self.assertEqual(p['place_vo'][0]['cue'],'kenalkan_kampung')
        self.assertEqual(p['entry']['first_frame'],p['entry']['first_vo_frame'])
        self.assertLess(p['place_vo'][0]['end_frame'],p['entry']['first_vo_frame'])
        self.assertEqual([a['id'] for a in p['entry']['actors']],['deni','laras'])
        self.assertTrue(all(x['ongoing'] and x['visible_projection'] for x in p['entry']['actors']))
        self.assertTrue(p['ambient_during_place'])
        vo={x['cue']:x for x in report['living']['narration']}
        self.assertEqual(vo['kenalkan_kampung']['stage'],'place')
        self.assertGreater(vo['intro_kota']['overlap_frames'],70)

    def test_new_gate_is_not_skipped_when_opening_declaration_is_omitted(self):
        ep=self.build();self.edit(ep,'narrative',lambda d:d.pop('opening'))
        result,log=self.command(ep,'narrative','--draft')
        self.assertEqual(result,2,log)
        self.assertIn('OPENING_REQUIRED',log)

    def test_intro_narration_cannot_start_over_title_with_place_label(self):
        ep=self.build()
        def voices(s):
            opening=s['cues'][0]
            s['cues'][1].update(beat='suasana_awal',
                timing=dict(shot='suasana',start=.12,end=2.19),
                text='Sore itu, Deni dan Laras baru pulang dari kota.')
            # Role IDs remain truthful; this bad cut sends the people line early.
            opening.update(beat='jalan_dulu',timing=dict(shot='pematang',start=0.,end=3.35))
        def captions(t):
            c1,c2=[x['captions'][0] for x in t['shots'][:2]]
            c1['text'],c2['text']=c2['text'],c1['text']
        self.edit(ep,'screenplay',voices);self.edit(ep,'treatment',captions)
        rc,log=self.command(ep,'plan');self.assertEqual(rc,0,log)
        for command,args in [('narrative',()),('render',('--proxy',))]:
            rc,log=self.command(ep,command,*args)
            self.assertEqual(rc,2,log)
            self.assertIn('OPENING_INTRO_VO_TOO_EARLY',log)
        self.assertFalse((ep/'final/preview.mp4').exists())

    def test_wide_label_cannot_hide_a_foreground_hero(self):
        ep=self.build();vals=load(ep)
        # Boundary point close to the first camera's aim and visible through
        # the image; measure the real frame projection, not this shot's name.
        f=vals[3]['shots'][0];eye=f['camera'][0]['eye'];look=f['camera'][0]['look']
        x=eye[0]+(look[0]-eye[0])*.30;z=eye[2]+(look[2]-eye[2])*.30
        f['actors'][0]['path']=[dict(t=0.,at=[x,z])]
        report=narrative.report_for(ep,vals)
        self.assertIn('OPENING_FOREGROUND_PERSON',{i['code'] for i in report['issues']})

    def test_camera_moving_does_not_count_when_players_start_after_intro(self):
        ep=self.build()
        def slide(t):
            t.pop('continuity')
            s=t['shots'][1]
            for a in s['actors']:
                key=a['path'][0]
                a['path'].insert(1,{**key,'t':1.0})
                a['acting']=[dict(t=0.,act='idle',face='rear'),dict(t=1.0,act='walk',face='rear')]
        self.edit(ep,'treatment',slide)
        r=narrative.report_for(ep,load(ep))
        self.assertEqual({i['id'] for i in r['issues'] if i['code']=='OPENING_ENTRY_NOT_ONGOING'},
                         {'deni','laras'})

    def test_intentional_exception_does_not_gate_wide_or_overwrite_title(self):
        ep=self.build()
        def exception(n):
            n['opening']=dict(mode='cold_open',evidence='suasana_awal',
                              reason='A close clue is the dramatic opening; the viewer gets the wider geography at the next cut.')
            n['lines']=[x for x in n['lines'] if x['id']!='kenalkan_kampung']
        self.edit(ep,'narrative',exception)
        self.edit(ep,'screenplay',lambda s:s.update(cues=s['cues'][1:]))
        def focus(t):
            f=t['shots'][0];f['type']='reveal';f['focus']='deni';f['captions']=[]
        self.edit(ep,'treatment',focus)
        r=narrative.report_for(ep,load(ep))
        self.assertEqual(r['issues'],[])
        self.assertEqual(r['opening']['policy'],'cold_open')
        self.edit(ep,'narrative',lambda n:n['opening'].update(mode='motivated_pov'))
        r=narrative.report_for(ep,load(ep))
        self.assertIn('OPENING_EXCEPTION_POV',{i['code'] for i in r['issues']})

    def test_title_pixels_are_composited_over_picture_not_into_speech_caption(self):
        ep=self.build();p,c,w,t=load(ep)
        from kampung.captions import srt
        renderer=Renderer(p,c,w,treatment=t)
        shot=t['shots'][0]
        a=renderer.frame(shot,1.12,1.12,(450,800))
        b=renderer.frame({**shot,'title_overlay':None},1.12,1.12,(450,800))
        self.assertNotEqual(a.crop((50,210,400,380)).tobytes(),b.crop((50,210,400,380)).tobytes())
        self.assertEqual(a.crop((0,570,450,765)).tobytes(),b.crop((0,570,450,765)).tobytes())
        out=ep/'opening.srt'
        srt(out,dict(timeline=[dict(start=0.,end=2.30)]),t['shots'][:1])
        self.assertNotIn('Jalan Pulang',out.read_text())
        self.assertNotIn('Sebelum Magrib',out.read_text())
        self.assertIn('pelita',out.read_text())

    def test_composed_locked_place_view_needs_no_overlay_or_camera_move(self):
        ep=self.build()
        def locked(t):
            s=t['shots'][0]
            s['camera']=s['camera'][:1]
            s.pop('title_overlay')
            s['cut']='fade_from_black' # keep the legacy authored transition
        self.edit(ep,'treatment',locked)
        self.edit(ep,'screenplay',lambda s:s['scenes'][0].update(entry_cut='fade_from_black'))
        r=narrative.report_for(ep,load(ep))
        self.assertEqual(r['issues'],[])
        self.assertFalse(r['opening']['title_over_place'])
        self.assertEqual(r['opening']['place_vo'][0]['cue'],'kenalkan_kampung')

    def test_horror_face_is_the_packaged_creepster_and_not_subtitle_face(self):
        from kampung.captions import title_font, font
        from importlib.resources import files
        from hashlib import sha256
        asset=files('kampung').joinpath('assets','fonts','Creepster-Regular.ttf')
        self.assertEqual(sha256(asset.read_bytes()).hexdigest(),
                         '402aeb734586c74aecd3dbdc454589b1fb12e2e1c71f782fd019ae68066d9f44')
        horror=title_font(84,'horror')
        self.assertEqual(horror.getname(),('Creepster','Regular'))
        self.assertEqual(title_font(84).getname(),title_font(84,'plain').getname())
        self.assertNotEqual(horror.getname(),font(84).getname())
        self.assertNotEqual(bytes(horror.getmask('Jalan Pulang')),
                            bytes(title_font(84).getmask('Jalan Pulang')))

    def test_horror_overlay_changes_title_only_before_the_same_cut(self):
        ep=self.build();p,c,w,t=load(ep)
        renderer=Renderer(p,c,w,treatment=t)
        shot=t['shots'][0]
        self.assertEqual(shot['title_overlay']['style'],'horror')
        plain={**shot,'title_overlay':{**shot['title_overlay'],'style':'plain','size':'classic'}}
        a,b=[renderer.frame(s,1.10,1.10,(450,800)) for s in (shot,plain)]
        self.assertNotEqual(a.crop((50,210,400,380)).tobytes(),b.crop((50,210,400,380)).tobytes())
        self.assertEqual(a.crop((0,570,450,765)).tobytes(),b.crop((0,570,450,765)).tobytes())
        self.assertEqual(*(renderer.frame(s,2.27,2.27,(450,800)).tobytes() for s in (shot,plain)))
        proof=narrative.report_for(ep,(p,c,w,t))['opening']
        self.assertEqual(proof['entry']['first_frame'],69)
        self.assertEqual(proof['entry']['first_vo_frame'],69)

    def test_prominent_title_and_tagline_have_distinct_safe_rendered_bounds(self):
        from PIL import Image,ImageChops
        from kampung.captions import paint_title
        args=dict(text='Jalan Pulang',start=.14,end=2.24,style='horror')
        old=dict(args,color='#c95a49'); big=dict(args,size='large')
        tagged=dict(big,subtitle='Sebelum Magrib')
        base=Image.new('RGB',(360,640),'#302030')
        def paint(row,t=1.2):
            img=base.copy();paint_title(img,row,t);return img
        legacy,large,new=[paint(x) for x in (old,big,tagged)]
        old_box=ImageChops.difference(legacy,base).getbbox()
        big_box=ImageChops.difference(large,base).getbbox()
        tag_box=ImageChops.difference(large,new).getbbox()
        self.assertGreater(big_box[2]-big_box[0],1.4*(old_box[2]-old_box[0]))
        self.assertIn((239,54,57),set(large.getdata()))
        self.assertIn((247,226,207),set(new.getdata()))
        self.assertGreater(tag_box[1],big_box[3])
        self.assertLessEqual(tag_box[3],.56*base.height)
        self.assertGreaterEqual(tag_box[0],.14*base.width)
        self.assertLessEqual(tag_box[2],.86*base.width)
        self.assertEqual(paint(tagged,2.30).tobytes(),base.tobytes())
        self.assertEqual(paint(tagged,.13).tobytes(),base.tobytes())

    def test_plan_rejects_a_tagline_token_that_overflows(self):
        ep=self.build()
        self.edit(ep,'treatment',lambda t:t['shots'][0]['title_overlay'].update(subtitle='W'*56))
        rc,log=self.command(ep,'plan')
        self.assertEqual(rc,2,log)
        self.assertIn('short, readable title subtitle',log)

    def test_legacy_title_still_passes_without_new_fields(self):
        ep=self.build()
        self.edit(ep,'treatment',lambda t:t['shots'][0].update(
            title_overlay=dict(text='Jalan Pulang',start=.14,end=2.24,style='plain')))
        rc,log=self.command(ep,'plan')
        self.assertEqual(rc,0,log)
