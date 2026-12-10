"""Composition, source receipts, path guard, and real native still proof."""
from contextlib import redirect_stderr,redirect_stdout
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from unittest.mock import patch

from PIL import Image

from examples import editorial_story,three_production_places as study
from kampung import contact_sheet
from kampung.cli import init,main
from kampung.model import plan,write
from kampung.style import json_read


class FakeNative:
    def __init__(self,project,*a,**kw):
        self.size=(project['width'],project['height'])
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def frame(self,shot,t,elapsed):
        return Image.new('RGB',self.size,(18,159+round(t*4)%90,62))


def execute(ep,args):
    out=io.StringIO();err=io.StringIO()
    with patch('kampung.cli.episode',return_value=ep),redirect_stdout(out),redirect_stderr(err):
        result=main(args+['--episode',ep.name])
    return result,out.getvalue(),err.getvalue()


class ContactSheetTests(TestCase):
    def test_binds_every_shot_and_merges_same_frame_marks_at_uniform_fps(self):
        p=dict(fps=24)
        shots=[
            dict(id='a',world='room',duration=1.6,set_view=dict(near='near',attention='actor',deep='deep',why='Show direction from workbench',sample=.5)),
            dict(id='b',world='room',duration=2,activity_view=dict(why='Show the two different functions',expects=['wait'],sample=1.)),
        ]
        compiled=dict(fps=24,frames=86,timeline=[dict(id='a',frames=38,index=0,first_frame=0),dict(id='b',frames=48,index=1,first_frame=38)])
        e=[dict(beat='discovery',shot='a',time=.79,must_read='See the note',target=dict(kind='prop',id='note'),issues=[])]
        rows=contact_sheet.timing(p,dict(shots=shots),compiled,e,proof=True)
        self.assertEqual([row['frame'] for row in rows],[19,62,85])
        self.assertEqual([m['kind'] for m in rows[0]['marks']],['shot','depth','beat'])
        self.assertEqual(rows[0]['marks'][2]['target']['id'],'note')
        self.assertEqual(rows[-1]['marks'][0]['authored_s'],2.)
        self.assertEqual(rows[-1]['local_s'],47/24)
        compiled['timeline'][1]['first_frame']=37
        with self.assertRaisesRegex(ValueError,'invalid frame plan'):
            contact_sheet.timing(p,dict(shots=shots),compiled,e,proof=True)

    def test_cli_proof_keeps_existing_editorial_binding_and_never_approves(self):
        with TemporaryDirectory() as tmp,patch('kampung.contact_sheet.Renderer',FakeNative):
            ep=Path(tmp)/'evidence';init(ep);editorial_story.seed(ep)
            p=plan(ep);code,out,err=execute(ep,['contact-sheet','--proof'])
            self.assertEqual(code,0,err)
            doc=json.loads(out)
            mark=next(m for f in doc['frames'] for m in f['marks'] if m.get('id')=='kertas')
            self.assertEqual(mark['kind'],'beat')
            self.assertIn('EVIDENCE_TOO_SMALL',mark['issues'])
            self.assertEqual(p['source_hash'],doc['source_hash'])
            self.assertEqual(doc['capture_size'],[1080,1920])
            self.assertFalse(doc['approval'])
            self.assertFalse((ep/'build'/'approval.json').exists())
            self.assertFalse((ep/'final').exists())
            code,out,err=execute(ep,['contact-sheet','--proof','--verify'])
            self.assertEqual((code,json.loads(out)),(0,doc),err)
            page=ep/doc['directory']/doc['pages'][0]['file']
            with Image.open(page) as image:self.assertGreater(image.size[1],600)
            page.write_bytes(page.read_bytes()+b'change')
            self.assertIn('page has changed',execute(ep,['contact-sheet','--proof','--verify'])[2])
            (ep/'story.md').write_text((ep/'story.md').read_text()+'\nA revised scene.\n')
            self.assertIn('stale plan',execute(ep,['contact-sheet','--proof'])[2])

    def test_preserves_legacy_initialization_and_managed_narrative_gate(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'managed'
            code,out,err=execute(ep,['init','--living','--renderer','threejs'])
            self.assertEqual(code,0,err)
            cfg=json_read(ep/'project.json')
            self.assertEqual(cfg['renderer'],'threejs')
            self.assertTrue(cfg['living_scene'])
            other=Path(tmp)/'plain'
            self.assertEqual(execute(other,['init'])[0],0)
            self.assertNotIn('renderer',json_read(other/'project.json'))
            # Lay out a valid small source then opt it into narrative without
            # pretending to possess the required screenplay/approval.
            study.author(ep,'clinic')
            with (ep/'project.json').open('r') as f:story_cfg=json.load(f)
            story_cfg.update(script_gate='cinematic',script_causality=True,living_scene=True,opening_gate=True,scene_start_gate=True)
            write(ep/'project.json',story_cfg)
            plan(ep)
            with patch('kampung.contact_sheet.Renderer',side_effect=AssertionError('should not render')):
                result,out,err=execute(ep,['contact-sheet','--proof'])
            self.assertEqual(result,2)
            self.assertIn('narrative.json',err)
            self.assertFalse((ep/'build'/'contact-sheet').exists())

    def test_symlink_and_fake_approval_are_not_trusted(self):
        with TemporaryDirectory() as tmp,patch('kampung.contact_sheet.Renderer',FakeNative):
            ep=Path(tmp)/'place';init(ep);study.author(ep,'clinic');plan(ep)
            local=Path(tmp)/'not-episode';local.mkdir()
            symlink=ep/'build'/'contact-sheet';symlink.symlink_to(local,target_is_directory=True)
            self.assertIn('no symlink',execute(ep,['contact-sheet'])[2])
            self.assertFalse(list(local.iterdir()))
            symlink.unlink()
            code,data,err=execute(ep,['contact-sheet'])
            self.assertEqual(code,0,err)
            doc=json.loads(data);dir=ep/doc['directory']
            receipt=json_read(dir/'sheet.json')
            receipt['approval']=True
            write(dir/'sheet.json',receipt)
            self.assertEqual(execute(ep,['contact-sheet','--verify'])[0],2)
            receipt['approval']=False
            receipt['pages'][0]['file']='../secret.jpg'
            write(dir/'sheet.json',receipt)
            self.assertIn('invalid page coverage or path',execute(ep,['contact-sheet','--verify'])[2])

    def test_pagination_and_no_invented_profile_for_plain_studies(self):
        with TemporaryDirectory() as tmp,patch('kampung.contact_sheet.Renderer',FakeNative):
            ep=Path(tmp)/'many';init(ep);study.author(ep,'terminal')
            t=json_read(ep/'treatment.json');first=t['shots'][0]
            t['shots']=[dict(first,id=f'wide_{i}') for i in range(7)]
            write(ep/'treatment.json',t);plan(ep)
            code,data,err=execute(ep,['contact-sheet'])
            self.assertEqual(code,0,err)
            doc=json.loads(data)
            self.assertEqual([len(p['frames']) for p in doc['pages']],[6,1])
            self.assertEqual({m['kind'] for f in doc['frames'] for m in f['marks']},{'shot'})

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL')
    def test_two_independent_cases_native_no_video_and_distinct_geometry(self):
        with TemporaryDirectory() as tmp:
            seen=[]
            for kind in ('clinic','terminal'):
                ep=Path(tmp)/kind
                init(ep);study.author(ep,kind);plan(ep)
                code,doc,err=execute(ep,['review'])
                self.assertEqual(code,0,err)
                self.assertFalse(json.loads(doc)['warnings'])
                ret,doc,err=execute(ep,['contact-sheet','--proof'])
                self.assertEqual(ret,0,err)
                doc=json.loads(doc)
                self.assertEqual(doc['renderer'],'threejs')
                self.assertEqual(doc['capture_size'],[1080,1920])
                self.assertEqual(doc['display_size'],[342,608])
                expected={'dari_halaman','dari_teras','lihat_balik_gang'} if kind=='clinic' else {'mendekati_terminal','sisi_angkot'}
                self.assertEqual({f['shot'] for f in doc['frames']},expected)
                self.assertGreaterEqual(sum(any(m['kind']=='place' for m in f['marks']) for f in doc['frames']),2)
                if kind=='clinic':
                    self.assertTrue(any(m['kind']=='settlement' for f in doc['frames'] for m in f['marks']))
                self.assertFalse((ep/'final').exists())
                with Image.open(ep/doc['directory']/doc['pages'][0]['file']) as im:
                    self.assertEqual(im.width,726)
                    self.assertGreater(len(im.resize((72,80)).getcolors(72*80)),250)
                seen.extend(f['native_rgb_sha256'] for f in doc['frames'])
            self.assertEqual(len(set(seen)),len(seen))
            self.assertGreaterEqual(len(seen),5)
