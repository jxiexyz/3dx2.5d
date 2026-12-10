"""The optional cinematic gate uses real script and picture entry points."""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.narrative_rehearsals import author
from kampung import cli, narrative
from kampung.model import load, plan, write
from kampung.style import json_read

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ep=Path(self.tmp.name)/'production'
        cli.init(self.ep,cinematic=True)

    def author(self,kind='room'):
        author(self.ep,kind)

    def cmd(self,*a):
        log=io.StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            code=cli.main([a[0],'--episode','production',*a[1:]])
        return code,log.getvalue()

    def file(self,name,change):
        p=self.ep/(name+'.json');value=json_read(p);change(value);write(p,value)

    def draft(self):return narrative.report_for(self.ep)
    def picture(self):return narrative.report_for(self.ep,load(self.ep))

    def codes(self,picture=True):
        r=self.picture() if picture else self.draft()
        return {i['code'] for i in r['issues']+r['review_issues']}

    def review(self):
        r=self.draft();s=json_read(self.ep/'screenplay.json')
        id0=s['scenes'][0]['beats'][0]['id']
        kinds={c['channel'] for c in s['cues'] if c['display']!='written_only'}
        criteria={}
        for k in narrative.RULES:
            skip=(k=='dialogue' and k not in kinds) or (k=='vo' and 'narration' not in kinds)
            criteria[k]=dict(status='not_applicable' if skip else 'pass',
                             basis=[] if skip else [id0],notes='Synthetic machine-check fixture; not an actual creative approval.')
        doc=dict(schema_version=1,reviewer='Fixture Reviewer',basis=r['basis'],criteria=criteria,
                 readthrough=[dict(cue=q['cue'],status='pass',notes='This is test data for one-line coverage.')
                              for q in r['readthrough']])
        write(self.ep/'script-review.json',doc)

    def sign(self):
        sign=self.cmd('narrative','--draft','--action','approve','--by','Fixture Reviewer','--note','Fixture sign-off.')
        self.assertEqual(sign[0],0,sign)

    def test_weak_narration_blocked_through_all_render_routes(self):
        self.author('weak');self.review();plan(self.ep)
        self.assertIn('VO_RESTATES_PICTURE',self.codes())
        for cmd in [('stills',),('storyboard',),('render','--proxy'),('render',),('validate',)]:
            code,log=self.cmd(*cmd)
            self.assertEqual(code,2,(cmd,log))
            self.assertIn('VO_RESTATES_PICTURE',log)
        self.assertFalse((self.ep/'final').exists())

    def test_script_signoff_allows_picture_rehearsal_but_not_final_approval_bypass(self):
        self.author();self.review();plan(self.ep)
        code,log=self.cmd('storyboard')
        self.assertEqual(code,2);self.assertIn('approval missing',log)
        self.sign()
        code,log=self.cmd('storyboard')
        self.assertEqual(code,0,log)
        code,log=self.cmd('render')
        self.assertEqual(code,2);self.assertIn('approval.json',log)
        self.assertFalse((self.ep/'final/episode.mp4').exists())

    def test_fingerprint_invalidates_review_after_new_dialogue_intent(self):
        self.author();self.review();self.sign();plan(self.ep)
        self.file('narrative',lambda n:n['lines'][0].update(adds='A different line interpretation after the review.'))
        plan(self.ep)
        code,log=self.cmd('render','--proxy')
        self.assertEqual(code,2);self.assertIn('SCRIPT_REVIEW_STALE',log)

    def test_new_review_needs_new_signoff_even_with_same_script(self):
        self.author();self.review();self.sign()
        self.file('script-review',lambda n:n['criteria']['coherence'].update(notes='Changed reviewer decision evidence.'))
        plan(self.ep)
        code,log=self.cmd('storyboard')
        self.assertEqual(code,2);self.assertIn('approval stale',log)

    def test_removing_sidecar_does_not_drop_project_opt_in(self):
        self.author();self.review();self.sign()
        (self.ep/'narrative.json').unlink();(self.ep/'script-review.json').unlink()
        plan(self.ep)
        code,log=self.cmd('stills')
        self.assertEqual(code,2);self.assertIn('narrative.json',log)

    def test_picture_revalidates_offscreen_actor_even_after_approved_script(self):
        self.author();self.review();self.sign()
        old=json_read(self.ep/'treatment.json')
        ibu=deepcopy(old['shots'][3]['actors'][1])
        self.file('treatment',lambda n:n['shots'][2]['actors'].append(ibu))
        plan(self.ep)
        code,log=self.cmd('storyboard')
        self.assertEqual(code,2);self.assertIn('OFFSCREEN_SPEAKER_VISIBLE',log)

    def test_nonlinear_bridge_and_withheld_audience_knowledge(self):
        self.author('trail')
        rows=self.picture()['knowledge']
        self.assertNotIn('ada_penjaga',rows[0]['audience_after'])
        self.assertNotIn('ada_penjaga',rows[1]['audience_after'])
        self.assertIn('ada_penjaga',rows[2]['released'])
        self.file('narrative',lambda n:n['scenes'][1].pop('timeline_bridge'))
        self.assertIn('NONLINEAR_ORIENTATION',self.codes(False))

    def test_target_must_not_be_staged_early_unless_authored_hint(self):
        self.author('trail')
        t=json_read(self.ep/'treatment.json')
        early=deepcopy(t['shots'][2]['actors'][0])
        early['apparition']=dict(stage='glimpse',start=.40,end=1.10,fragment='edge_left')
        # Keep actual cast continuity valid for the draft: both named scene participants.
        self.file('screenplay',lambda s:s['scenes'][0]['cast'].append('simpul'))
        self.file('treatment',lambda t:t['shots'][0]['actors'].append(early))
        self.file('narrative',lambda n:n['scenes'][0]['wants'].append(dict(actor='simpul',goal='Watch the marked boundary quietly.')))
        self.assertIn('GUARDED_TARGET_STAGED_EARLY',self.codes())
        def motivate(n):
            n['beats'][0]['hints'].append('ada_penjaga')
            n['guards'][0]['hints']=[dict(beat='lampu_memanggil',reason='Distant silhouette is an intentionally ambiguous glimpse behind the marker.')]
        self.file('narrative',motivate)
        self.assertNotIn('GUARDED_TARGET_STAGED_EARLY',self.codes())

    def test_silence_cannot_copy_spoken_line_and_deliberate_pause_is_real(self):
        self.author('trail')
        # Retiming this narration into the last shot (and its scene) leaves a hold covered:
        # mark it as a cue to the silent beat itself, then the draft already fails.
        self.file('screenplay',lambda s:s['cues'][0].update(beat='putuskan_tidak'))
        self.assertIn('SILENCE_HAS_DIALOGUE',self.codes(False))
        self.author('trail')
        self.file('screenplay',lambda s:s['scenes'][-1]['beats'][-1]['evidence'].update(hold=0.))
        self.assertIn('SILENCE_NO_HOLD',self.codes())

    def test_manual_readthrough_and_reject_cannot_be_skipped(self):
        self.author();self.review()
        self.file('script-review',lambda n:n['readthrough'].pop())
        self.assertIn('READTHROUGH_COVERAGE',self.codes())
        code,text=self.cmd('narrative','--draft','--action','approve','--by','Fixture Reviewer','--note','A check.')
        self.assertEqual(code,2);self.assertIn('READTHROUGH_COVERAGE',text)
        self.review()
        self.file('script-review',lambda n:n['criteria']['culture'].update(status='revise'))
        self.assertIn('EDITOR_REVISION',self.codes())

    def test_caption_repair_preserves_performed_words_and_exports_separate_directions(self):
        self.author()
        self.file('treatment',lambda t:t['shots'][2]['captions'][0].update(text='Yang  kiri buat kamu. Masih anget.'))
        before=(self.ep/'screenplay.json').read_bytes()
        self.assertFalse(narrative.repairs(self.ep)['applied'])
        self.assertTrue(narrative.repairs(self.ep,apply=True)['applied'])
        self.assertEqual(before,(self.ep/'screenplay.json').read_bytes())
        exported=narrative.export(self.ep,self.picture())
        words=(self.ep/exported['current']['ibu']).read_text().strip()
        labels=(self.ep/exported['notes']).read_text()
        self.assertEqual(words,'Yang kiri buat kamu. Masih anget.')
        self.assertIn('pronunciation: anget',labels)
        self.assertNotIn('a-nget',words)

    def test_generated_review_packet_can_never_self_approve(self):
        self.author()
        r=self.draft()
        pack=json_read(self.ep/'build'/'script-review-template.json')
        self.assertEqual(pack['basis'],r['basis'])
        self.assertEqual(pack['reviewer'],'')
        self.assertTrue(all(x['status']=='revise' for x in pack['criteria'].values()))
        self.assertFalse((self.ep/'script-review.json').exists())

    def test_keeps_legal_legacy_project_usable_without_new_receipt(self):
        self.author()
        self.file('project',lambda p:p.pop('script_gate'))
        (self.ep/'narrative.json').unlink()
        plan(self.ep)
        code,log=self.cmd('storyboard')
        self.assertEqual(code,0,log)

if __name__=='__main__':unittest.main()
