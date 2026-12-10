import copy
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from kampung.camera import Camera
from kampung.character_art import joints
from kampung.cli import init,main
from kampung.design_review import rehearsal,render_cell,views,POSES
from kampung.model import validate,plan
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World

def actor(**mods):
    raw=json_read(ROOT/'configs'/'character-presets.json')['musim_panen']
    raw.update(id='rina',name='Rina',**mods)
    return raw

class CharacterContractTests(unittest.TestCase):
    def test_published_presets_validate_with_real_design_fields(self):
        presets=json_read(ROOT/'configs'/'character-presets.json')
        for k,v in presets.items():validate('cast',[dict(v,id=k,name=k)])
    def test_missing_and_invented_appearance_values_are_rejected(self):
        for a in (dict(actor(),face_shape='soft-anime'),dict(actor(),rig='robot'),dict(actor(),hair='scarf',scarf_color='brown chestnut')):
            with self.assertRaisesRegex(ValueError,'cast'):validate('cast',[a])
        a=actor();del a['face_shape']
        with self.assertRaisesRegex(ValueError,'required'):validate('cast',[a])
        with self.assertRaisesRegex(ValueError,'cast'):validate('cast',[actor(rig='legacy')])
    def test_old_cast_without_rig_is_still_valid_and_keeps_default(self):
        a=actor()
        for f in ('rig','face_shape','pattern'):a.pop(f,None)
        validate('cast',[a])
        k=('front','front','idle',1.0)
        self.assertEqual(render_cell(a,k,'rimba_day').tobytes(),
            render_cell(dict(a,rig='legacy'),k,'rimba_day').tobytes())
    def test_design_reads_cast_without_validating_story_or_shot(self):
        with tempfile.TemporaryDirectory() as d:
            ep=Path(d)/'sandbox';init(ep)
            (ep/'treatment.json').write_text('{invalid',encoding='utf-8')
            a=json_read(ep/'cast.json')[0]
            with patch('kampung.cli.episode',return_value=ep):
                self.assertEqual(main(['design','--episode','sandbox','--character',a['id']]),0)
            q=json_read(ep/'build'/'design'/(a['id']+'.json'))
            self.assertEqual(q['height_m'],a['height'])
            self.assertEqual({b['face'] for b in q['coverage']},{'front','rear','left','right'})
            self.assertEqual({b['action'] for b in q['coverage']},{'idle','walk','point','seated','sleep'})
    def test_default_new_sample_and_plan_win_without_rewriting_old_defaults(self):
        with tempfile.TemporaryDirectory() as t:
            ep=Path(t)/'fresh';init(ep)
            self.assertEqual(json_read(ep/'cast.json')[0]['rig'],'illustrated')
            self.assertEqual(plan(ep)['frames'],60)

class AppearanceTests(unittest.TestCase):
    def setUp(self):self.a=actor()
    def cell(self,row,a=None):
        a=a or self.a
        w,s=rehearsal(*row,a)
        r=Renderer(dict(width=405,height=720,captions='off',palette='rimba_day'),
                   {a['id']:a},{w['id']:w})
        t=row[-1]
        cam=Camera.at(405,720,s['camera'],t)
        m,_,_=joints(World(w),a,s['actors'][0],t,cam)
        im=r.frame(s,t,t,(405,720))
        return im,m,cam
    def test_all_facings_share_height_and_have_distinct_actual_renders(self):
        variants={};span=[]
        for row in views():
            im,m,c=self.cell(row);variants[row[1]]=im.tobytes()
            self.assertEqual(m['height'],self.a['height'])
            head=c.point(m['head'])[1]
            ground=max(c.point((x,m['heel_y'][i],z))[1] for i,(x,y,z) in enumerate(m['feet']))
            span.append(ground-head)
        self.assertEqual(len(set(variants.values())),4)
        self.assertLess(max(span)-min(span),max(span)*.08)
    def test_face_rear_is_hair_not_facial_skin_facing_wrong_way(self):
        one=views()[0];two=views()[2]
        share=[]
        for v in (one,two):
            im,m,c=self.cell(v)
            x,y=c.point(m['head']); k=c.pixels(m['hip'])*m['height']
            a=np.asarray(im.crop(tuple(map(round,(x-k*.053,y-k*.026,x+k*.053,y+k*.067)))))
            warm=(a[:,:,0].astype(float)-a[:,:,2])>23
            share.append(warm.mean())
        self.assertGreater(share[0],share[1]+.36)
    def test_outfit_only_changes_color_inside_staged_figure_area(self):
        row=views()[0]
        src,_,_=self.cell(row);other,_,_=self.cell(row,dict(self.a,shirt='#476d8e'))
        x=np.asarray(src);y=np.asarray(other)
        self.assertGreater(np.count_nonzero(x!=y),550)
        self.assertTrue(np.array_equal(x[:170],y[:170]))
        self.assertTrue(np.array_equal(x[:, :115],y[:, :115]))
        self.assertTrue(np.array_equal(x[:, 286:],y[:, 286:]))
    def test_raised_sitting_and_sleep_keep_contact_and_differ_in_image(self):
        one,two=POSES[-2],POSES[-1]
        render=[]
        for v in (one,two):
            frame,a,c=self.cell(v);render.append(frame.tobytes())
            w,s=rehearsal(*v,self.a)
            self.assertEqual(a['height'],self.a['height'])
            y=w['objects'][0]['dimensions'][2]
            self.assertLess(abs(a['hip'][1]-(y+.057*self.a['height'])),.02)
            self.assertTrue(all(abs(hh)<.002 for hh in a['heel_y']) if v==one else all(hh>=y for hh in a['heel_y']))
        self.assertNotEqual(*render)
    def test_theme_brush_does_not_change_existing_grounded_joint_positions(self):
        from kampung.terrain_motion import pose
        from examples import rimba_story
        s=rimba_story.shots()[1];w=World(rimba_story.WORLD[0])
        c=Camera.at(1080,1920,s['camera'],0.0)
        for i in range(17,110):
            t=i/30.0;a=s['actors'][0]
            legacy=pose(w,actor(rig='legacy'),a,t,c)
            new,_,_=joints(w,self.a,a,t,c)
            self.assertEqual(new['feet'],legacy['feet'])
            self.assertEqual(new['heel_y'],legacy['heel_y'])
