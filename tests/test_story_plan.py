"""CLI acceptance: deterministic recommendations and existing evidence bindings."""
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase,skipUnless
from unittest.mock import patch

from examples import screenplay_stories,story_plan_slice
from kampung import model,story_plan
from kampung.style import ROOT,json_read
from test_contact_sheet import execute

CASES=ROOT/'examples'/'story_plan'


class StoryPlanTests(TestCase):
    def test_pasted_story_preserves_raw_bytes_and_fences_are_not_scenes(self):
        raw=b'\xef\xbb\xbf# Judul\r\n\r\n## Rumah\r\n"Punten..."  \r\n~~~txt\r\n## bukan heading\r\n~~~\r\n## Pasar\r\nMira berhenti.\r\n'
        with TemporaryDirectory() as d,patch('sys.stdin',SimpleNamespace(buffer=BytesIO(raw))):
            ep=Path(d)/'from_stdin'
            self.assertEqual(execute(ep,['init','--renderer','threejs','--living'])[0],0)
            start={p.name:p.read_bytes() for p in ep.iterdir() if p.is_file()}
            ret,out,err=execute(ep,['story-plan','--input','-'])
            self.assertEqual(ret,0,err); report=json.loads(out)
            self.assertEqual(report['source']['text'].encode('utf8'),raw)
            self.assertEqual(report['source']['sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual([s['label'] for s in report['scenes']],['Rumah','Pasar'])
            self.assertTrue(all(not s['id'] and not s['setting'] for s in report['scenes']))
            self.assertIsNone(report['picture_binding'])
            self.assertEqual(start,{p.name:p.read_bytes() for p in ep.iterdir() if p.is_file()})
            self.assertFalse((ep/'build').exists())

    def test_two_unrelated_original_stories_choose_actual_different_kit_and_camera(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/'work';self.assertEqual(execute(ep,['init','--renderer','threejs','--living'])[0],0)
            def report(name):
                args=['story-plan','--input',str(CASES/(name+'.md')),'--notes',str(CASES/(name+'.notes.json'))]
                code,out,err=execute(ep,args);self.assertEqual(code,0,err)
                return json.loads(out)
            mystery=report('kain-biru');drama=report('payung-hijau')
            self.assertEqual([s['setting']['id'] for s in mystery['scenes']],['rice_fields','isolated_home'])
            self.assertEqual([s['setting']['id'] for s in drama['scenes']],['market','bilik_room'])
            self.assertEqual([s['lighting']['palette'] for s in mystery['scenes']],['magrib','rimba_night'])
            self.assertEqual([b['picture']['purpose'] for b in mystery['scenes'][0]['beats']],['place','reaction','detail'])
            self.assertEqual([b['picture']['purpose'] for b in drama['scenes'][1]['beats']],['place','exchange','hold'])
            self.assertEqual(mystery['scenes'][0]['kit'][0]['route'],'register')
            self.assertIn('external',drama['scenes'][0]['beats'][2]['sound']['proposal'])
            self.assertIsNone(drama['picture_binding'])
            self.assertFalse(mystery['approval'])

    def test_stale_source_bad_notes_and_outside_line_are_rejected(self):
        with TemporaryDirectory() as d:
            root=Path(d);ep=root/'wrong'
            self.assertEqual(execute(ep,['init','--renderer','threejs'])[0],0)
            source=root/'story.md';source.write_text('## Sore\nOrang lewat.\n',encoding='utf8')
            notes=root/'notes.json'
            def err(notes_value):
                notes.write_text(json.dumps(notes_value))
                code,_,out=execute(ep,['story-plan','--input',str(source),'--notes',str(notes)])
                self.assertEqual(code,2)
                return out
            key=dict(schema_version=1,scenes=[dict(id='work',lines=[1,2])])
            self.assertIn('different text revision',err({**key,'source_sha256':'0'*64}))
            self.assertIn('outside',err({**key,'scenes':[dict(id='work',lines=[1,6])]}))
            self.assertIn('overlap',err({**key,'scenes':[dict(id='work',lines=[1,2]),dict(id='back',lines=[2,2])]}))
            self.assertIn('needs subjective',err({**key,'scenes':[dict(id='work',lines=[1,2],
                beats=[dict(id='look',lines=[2,2],purpose='action',motion='walking_pov')])]}))
            bad={'schema_version':1,'scenes':[dict(id='work',lines=[1,2],needs=['imaginary_renderer'])]}
            self.assertIn('imaginary_renderer',err(bad))
            code,_,out=execute(ep,['story-plan','--check-picture'])
            self.assertEqual(code,2);self.assertIn('existing screenplay',out)

    def test_bound_plan_uses_existing_shots_dialogue_and_nonapproval(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/'same'
            self.assertEqual(execute(ep,['init','--renderer','threejs'])[0],0)
            screenplay_stories.author(ep,'drama')
            plan=model.plan(ep)
            before={p.name:p.read_bytes() for p in ep.iterdir() if p.is_file()}
            ret,out,err=execute(ep,['story-plan','--check-picture'])
            self.assertEqual(ret,0,err); report=json.loads(out)
            self.assertEqual(report['segmentation'],'screenplay')
            self.assertEqual(report['scenes'][0]['id'],'bilik_sore')
            beats=report['scenes'][0]['beats']
            self.assertEqual(beats[1]['bound_picture']['shot'],'dua_cangkir')
            self.assertEqual(beats[1]['picture']['shot_type'],'insert')
            self.assertEqual(beats[1]['bound_picture']['authored_shot_type'],'insert')
            self.assertEqual(report['picture_binding']['source_hash'],plan['source_hash'])
            self.assertTrue(all(x['playback']=='timing_only' and x['audio_cue'] is None
                                for x in report['picture_binding']['spoken_cues']))
            self.assertEqual(before,{p.name:p.read_bytes() for p in ep.iterdir() if p.is_file()})
            self.assertFalse((ep/'build/approval.json').exists())
            notes=Path(d)/'other.json'
            model.write(notes,dict(schema_version=1,scenes=[dict(id='bilik_sore',
                      beats=[dict(id='jawaban',lead='narration')])]))
            self.assertIn('authoritative screenplay',execute(ep,['story-plan','--notes',str(notes)])[2])
            treatment=json_read(ep/'treatment.json')
            treatment['shots'].pop()
            model.write(ep/'treatment.json',treatment)
            self.assertEqual(execute(ep,['story-plan','--check-picture'])[0],2)

    def test_recipes_resolve_local_manuals_palettes_and_supported_shot_types(self):
        from kampung.story_plan_recipes import LIGHT,COVERAGE,NEEDS,PLACES,MOTION
        palettes=json_read(ROOT/'configs/palettes.json')
        self.assertTrue(all(p[0] in palettes for p in LIGHT.values()))
        guides=[v['guide'] for v in [*PLACES.values(),*NEEDS.values()]]+[v[0] for v in MOTION.values()]
        self.assertTrue(all((ROOT/p).is_file() for p in guides))
        treatment=json_read(ROOT/'schemas/treatment.schema.json')
        kinds=treatment['properties']['shots']['items']['properties']['type']['enum']
        self.assertTrue(all(t in kinds for v in COVERAGE.values() for t in v[:2]))
        self.assertIsNone(story_plan.authored_place(dict(setting=dict(context='home'))))

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'Requires local Chromium WebGL2')
    def test_cli_native_slice_uses_exact_plan_choices_not_moving_footage(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/'proof'
            self.assertEqual(execute(ep,['init','--renderer','threejs'])[0],0)
            story_plan_slice.author(ep)
            self.assertEqual(execute(ep,['plan'])[0],0)
            code,out,err=execute(ep,['review'])
            self.assertEqual(code,0,err); review=json.loads(out)
            self.assertFalse(review['warnings'])
            self.assertEqual([x['purpose'] for x in review['coverage']],['place','reaction','detail'])
            code,out,err=execute(ep,['contact-sheet','--proof'])
            self.assertEqual(code,0,err)
            sheet=json.loads(out)
            self.assertEqual([x['frame'] for x in sheet['frames']],[24,72,120])
            self.assertEqual(sheet['capture_size'],[1080,1920])
            self.assertEqual(execute(ep,['contact-sheet','--proof','--verify'])[0],0)
            self.assertFalse((ep/'final').exists())
