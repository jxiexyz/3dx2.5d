"""Migration and approval regressions for the ordinary local CLI."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from examples import demo, tutup_kaleng
from kampung import cli
from kampung.model import compiled, load, source_hash, write
from kampung.style import json_read


class LocalWorkflow(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)/'a_film'

    def run_cli(self,*args):
        log=StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),redirect_stdout(log),redirect_stderr(log):
            status=cli.main([*args,'--episode','a_film'])
        return status,log.getvalue()

    def legacy(self):
        cli.init(self.ep,living=True)
        tutup_kaleng.author(self.ep)
        filename=self.ep/'project.json'
        write(filename,{**json_read(filename),'studio_gate':True})
        archive=self.ep/'build/studio'
        archive.mkdir(parents=True,exist_ok=True)
        artifacts=[archive/'state.json',self.ep/'lean-research.json',self.ep/'lean-sound.json']
        for i,item in enumerate(artifacts):item.write_bytes(f'inert archived rehearsal data: {i}'.encode())
        return [filename,*artifacts]

    def test_only_local_commands_have_cli_entrypoints(self):
        helptext=cli.build_parser().format_help()
        self.assertNotIn('studio',helptext)
        self.assertIn('storyboard',helptext)
        self.assertIn('learn',helptext)
        with self.assertRaises(SystemExit) as fail:
            self.run_cli('studio')
        self.assertEqual(fail.exception.code,2)

    def test_stale_managed_receipts_rebuild_without_reading_or_rewriting_archive(self):
        files=self.legacy()
        before={p:p.read_bytes() for p in files}
        self.assertNotIn('studio_gate',load(self.ep)[0])
        ok,log=self.run_cli('plan')
        self.assertEqual(ok,0,log)
        current=compiled(self.ep)
        self.assertEqual(current['frames'],345)
        self.assertEqual([s['id'] for s in current['timeline']],['scoop','runoff','roof_leak','lid','drop'])
        # Reconstruct the older hash exactly: the removed sidecar bytes contributed
        # after other optional sources and before recorded audio bytes.
        h=sha256()
        for name in ('project.json','cast.json','worlds.json','treatment.json','story.md',
                     'editorial.json','dialogue.json','screenplay.json','narrative.json','script-review.json',
                     'lean-research.json','lean-sound.json'):
            f=self.ep/name
            if f.exists():h.update(name.encode()+b'\0'+f.read_bytes()+b'\0')
        for cue in json_read(self.ep/'treatment.json')['audio']:
            h.update(cue['file'].encode()+b'\0'+(self.ep/cue['file']).read_bytes())
        write(self.ep/'build/plan.json',{**current,'source_hash':h.hexdigest()})
        rc,log=self.run_cli('review')
        self.assertEqual(rc,2); self.assertIn('stale plan',log)
        self.assertEqual(self.run_cli('plan')[0],0)
        self.assertEqual(compiled(self.ep)['source_hash'],current['source_hash'])
        self.assertEqual({p:p.read_bytes() for p in files},before)

    def test_legacy_marker_does_not_disable_cinematic_script_gate(self):
        self.legacy()
        self.assertEqual(self.run_cli('plan')[0],0)
        rc,log=self.run_cli('render','--proxy')
        self.assertEqual(rc,2)
        self.assertIn('REVIEW_REQUIRED',log)
        self.assertFalse((self.ep/'build/approval.json').exists())

    def test_sources_changed_during_proxy_do_not_receive_a_receipt(self):
        demo.demo(self.ep)
        self.assertEqual(self.run_cli('plan')[0],0)
        before=source_hash(self.ep)
        def change(ep,p,*args,**kwargs):
            (ep/'story.md').write_text('# Source edited during this fixture render',encoding='utf8')
            return ep/'final/preview.mp4'
        with patch('kampung.cli.render_video',side_effect=change):
            rc,log=self.run_cli('render','--proxy')
        self.assertNotEqual(before,source_hash(self.ep))
        self.assertEqual(rc,2)
        self.assertIn('sources changed during render',log)
        self.assertFalse((self.ep/'build/proxy-render.json').exists())
