from copy import deepcopy
from unittest import TestCase
from PIL import ImageChops
from examples.dialogue_story import BLUEPRINT,DIALOGUE,chapters
from kampung.design_review import render_cell,views
from kampung.model import validate
from kampung.npc import compile_blueprints

class ShowcaseCastTests(TestCase):
    def test_raka_is_authored_protagonist_and_initial_visible_speaker(self):
        cast,_=compile_blueprints(BLUEPRINT)
        people={a['id']:a for a in cast}
        self.assertEqual(set(people),{'raka','bu_ranti','iwan'})
        shot=chapters()[0]
        self.assertEqual(shot['focus'],'raka')
        self.assertEqual(DIALOGUE['lines'][0]['speaker'],'raka')
        self.assertEqual(shot['captions'][0]['speaker'],'Raka')
        self.assertEqual(people['iwan']['hair'],'short_wave')
        self.assertEqual(people['raka']['hair'],'short_part')
        self.assertIn('bu_ranti',{a['id'] for a in shot['actors']})

    def test_optional_head_traits_affect_real_front_profile_rear_without_changing_body(self):
        cast,_=compile_blueprints(BLUEPRINT)
        for a in (cast[0],cast[-1]):
            optional=deepcopy(a)
            optional.update(hair='crop',face_shape='oval',brow_shape='arched')
            for row in views():
                first=render_cell(a,row,'rimba_day',(540,960))
                other=render_cell(optional,row,'rimba_day',(540,960))
                delta=ImageChops.difference(first,other)
                bbox=delta.getbbox()
                self.assertIsNotNone(bbox,(a['id'],row[1]))
                self.assertLess(bbox[3]-bbox[1],115,(a['id'],row[1]))
                self.assertLess(bbox[2]-bbox[0],125,(a['id'],row[1]))

    def test_traits_do_not_validate_on_unillustrated_rig(self):
        illustrated,_=compile_blueprints(BLUEPRINT)
        row=illustrated[0]
        row['rig']='legacy'
        row.pop('face_shape');row.pop('portrait_age');row.pop('brow_shape')
        with self.assertRaises(ValueError):validate('cast',[row])

    def test_characters_are_not_inferred_from_role(self):
        earlier,_=compile_blueprints(BLUEPRINT)
        independent=deepcopy(BLUEPRINT)
        independent['people'][0]['role']='Meminjam ember sebelum pergi ke kebun.'
        independent['people'][0]['name']='Naya'
        result,_=compile_blueprints(independent)
        self.assertEqual({k:v for k,v in result[0].items() if k!='name'},
                         {k:v for k,v in earlier[0].items() if k!='name'})
