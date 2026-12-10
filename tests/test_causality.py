import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kampung import cli, narrative, screenplay
from kampung.model import load, write
from kampung.style import json_read
from examples.causal_rehearsal import author


class CausalGate(unittest.TestCase):
    def build(self, kind='room'):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        ep = Path(folder.name) / 'set'
        code, log = self.command(ep, 'init', '--causal')
        self.assertEqual(code, 0, log)
        self.assertTrue(json_read(ep/'project.json')['script_causality'])
        author(ep, kind)
        return ep

    def change(self, ep, name, fn):
        file = ep / f'{name}.json'
        content = json_read(file)
        fn(content)
        write(file, content)

    def command(self, ep, command, *args):
        log = io.StringIO()
        with patch('kampung.cli.episode', return_value=ep), contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            code = cli.main([command, '--episode', 'set', *args])
        return code, log.getvalue()

    def review(self, ep, causal=True):
        narrative.report_for(ep)
        p = json_read(ep/'build/script-review-template.json')
        doc = json_read(ep/'screenplay.json')
        basis = doc['scenes'][0]['id']
        p['reviewer'] = 'Fixture Editor'
        for k, row in p['criteria'].items():
            row.update(status=('not_applicable' if {'dialogue':not any(c['channel']=='dialogue' for c in doc['cues']),
                       'vo':not any(c['channel']=='narration' for c in doc['cues'])}.get(k) else 'pass'),
                       basis=[basis], notes='Regression fixture; not creative approval by anyone.')
        for row in p['readthrough']:
            row.update(status='pass', notes='Fixture records intentional speech only.')
        if causal:
            for row in p['causal_readthrough']['drivers']:
                row.update(status='pass', routine='The pair would still sit down for tea at home.',
                           first='The invitation is spoken by the actual character first.',
                           why_now='She is surprised that a cup was set aside earlier.',
                           consequence='Instead of leaving she becomes willing to stay.')
            for row in p['causal_readthrough']['topic_bridges']:
                row.update(status='pass', notes='The spare cup in her words makes the new subject understandable.')
        else:
            del p['causal_readthrough']
        write(ep/'script-review.json', p)

    def approve(self, ep):
        return self.command(ep, 'narrative', '--draft', '--action', 'approve',
                            '--by', 'Fixture Editor', '--note', 'Regression fixture approval only.')

    def test_real_cli_declared_motive_bridge_and_existing_picture_storyboard(self):
        ep = self.build()
        self.review(ep)
        code, log = self.approve(ep)
        self.assertEqual(code, 0, log)
        code, log = self.command(ep, 'narrative')
        self.assertEqual(code, 0, log)
        r = json_read(ep/'build/narrative.json')['causality']
        self.assertEqual(r['drivers'][0]['trigger']['cue'], 'teh_untukmu')
        self.assertLess(r['drivers'][0]['trigger']['ready_frame'], r['drivers'][0]['action_frame'])
        self.assertEqual(r['topic_transitions'][0]['cue'], 'belum_tidur')
        self.assertEqual(r['topic_transitions'][0]['source']['cue'], 'teh_untukmu')
        self.assertEqual(self.command(ep, 'plan')[0], 0)
        code, log = self.command(ep, 'storyboard')
        self.assertEqual(code, 0, log)
        self.assertTrue((ep/'build/storyboard.json').exists())

    def test_topic_jump_draft_cannot_enter_actual_picture_or_preview(self):
        ep = self.build('jump')
        self.review(ep)
        self.assertEqual(self.command(ep, 'plan')[0], 0)
        for command, extra in [('narrative', ('--draft',)), ('stills', ()), ('storyboard', ()), ('render', ('--proxy',))]:
            code, log = self.command(ep, command, *extra)
            self.assertEqual(code, 2, log)
            self.assertIn('CAUSAL_TOPIC_JUMP', log)
        self.assertFalse((ep/'final').exists())

    def test_missing_contract_cannot_bypass_the_strict_project(self):
        ep = self.build()
        self.change(ep, 'narrative', lambda s: s.pop('causality'))
        r = narrative.report_for(ep)
        self.assertEqual(r['status'], 'blocked')
        self.assertIn('CAUSALITY_REQUIRED', {i['code'] for i in narrative.blockers(r)})

    def test_requires_concrete_causal_review_even_with_general_script_pass(self):
        ep = self.build()
        self.review(ep, causal=False)
        code, log = self.approve(ep)
        self.assertEqual(code, 2, log)
        self.assertIn('CAUSAL_READTHROUGH_REQUIRED', log)
        self.review(ep)
        self.change(ep, 'script-review', lambda r:r['causal_readthrough']['drivers'][0].update(status='revise'))
        code, log = self.approve(ep)
        self.assertEqual(code, 2, log)
        self.assertIn('CAUSAL_REVIEW_REVISION', log)
        self.assertFalse((ep/'build/script-approval.json').exists())

    def test_narrator_is_not_a_causal_via_dialogue_shortcut(self):
        ep = self.build('trail')
        # The original knot is on screen; try to substitute remembered VO.
        self.change(ep, 'narrative', lambda s:s['causality']['drivers'][0]['trigger'].update(channel='dialogue', cue='cold_hands'))
        r = narrative.report_for(ep, load(ep))
        self.assertIn('CAUSAL_SOURCE', {i['code'] for i in narrative.blockers(r)})

    def test_real_edited_dialogue_can_show_a_draft_bridge_was_late(self):
        ep = self.build()
        def delay(script):
            script['cues'][0]['timing'].update(shot='pilih_duduk', start=1.8, end=3.45)
        def captions(t):
            c = t['shots'][2]['captions'].pop()
            t['shots'][3]['captions'].append({**c, 'start':1.8, 'end':3.45})
        self.change(ep,'screenplay',delay)
        self.change(ep,'treatment',captions)
        # Move only the dialogue evidence target to the later shot; the edit
        # still orders the authored cause beat before the seated choice.
        def move(script):
            b = script['scenes'][0]['beats'][2]
            b['evidence'].update(shot='pilih_duduk',time=0.,target=dict(kind='actor',id='mira'))
        self.change(ep,'screenplay',move)
        draft = narrative.report_for(ep)
        self.assertNotIn('CAUSAL_TOPIC_BRIDGE_TIMING', {i['code'] for i in draft['issues']})
        # Reverse the actual cue order; no single replacement bridge can still
        # represent the originally tagged cause as preceding the reply.
        r = narrative.report_for(ep,load(ep))
        codes={i['code'] for i in r['issues']}
        self.assertTrue({'CAUSAL_TOPIC_BRIDGE_TIMING','CAUSAL_TOPIC_BRIDGE_ORPHAN'} & codes,r['issues'])
        self.assertIn('CAUSAL_TRIGGER_TOO_LATE',codes)

    def test_future_or_circular_story_causes_never_get_a_review_waiver(self):
        ep = self.build()
        self.change(ep, 'screenplay', lambda s:s['scenes'][0]['beats'][2]['because'].append('duduk'))
        with self.assertRaisesRegex(screenplay.StoryError, 'CAUSAL_CLOCK'):
            narrative.report_for(ep)

    def test_direct_story_link_and_actual_downstream_result_are_checked(self):
        ep = self.build()
        def change(n):
            n['causality']['drivers'][0].update(trigger=dict(beat='cangkir_lebih',channel='picture'),
                                               consequences_in=['sampai_sore'])
        self.change(ep, 'narrative', change)
        r = narrative.report_for(ep)
        self.assertTrue({'CAUSAL_DRIVER_LINK','CAUSAL_CONSEQUENCE_LINK'} <= {i['code'] for i in r['issues']})

    def test_undeclared_choice_blocks_but_not_every_scene_or_ordinary_beat_needs_a_driver(self):
        ep = self.build()
        self.change(ep, 'screenplay', lambda s:s['scenes'][0]['beats'][1].update(choice='Mira sengaja memeriksa cangkir kedua.'))
        r = narrative.report_for(ep)
        self.assertEqual([i['id'] for i in r['issues'] if i['code']=='CAUSAL_CHOICE_UNREVIEWED'], ['cangkir_lebih'])

    def test_nonlinear_cause_and_unspoken_decision_are_valid_not_fixed_formula(self):
        ep = self.build('trail')
        self.review(ep)
        code, log = self.approve(ep)
        self.assertEqual(code, 0, log)
        r = narrative.report_for(ep,load(ep))
        self.assertEqual(r['issues'], [])
        a, b = r['causality']['drivers']
        self.assertEqual(a['presentation'], 'withheld')
        self.assertGreater(a['trigger']['frame'], a['action_frame'])
        self.assertLess(b['trigger']['ready_frame'], b['action_frame'])
        self.assertEqual(r['causality']['topic_transitions'], [])
        self.change(ep, 'narrative', lambda s:s['causality']['drivers'][0].update(presentation='witnessed'))
        r = narrative.report_for(ep)
        self.assertIn('CAUSAL_TRIGGER_TOO_LATE',{i['code'] for i in r['issues']})

    def test_shared_known_fact_is_a_human_review_prompt_not_an_automatic_prose_ban(self):
        ep = self.build()
        def apply(s):
            s['facts'].append(dict(id='nasi',statement='Nasi di meja.',known_to=['ibu','mira'],audience=True))
            s['cues'][0].update(asserts=['nasi'],listener='mira')
        self.change(ep,'screenplay',apply)
        r = narrative.report_for(ep)
        self.assertEqual([q['severity'] for q in r['issues'] if q['code']=='CAUSAL_SHARED_EXPOSITION'],['review'])
        self.assertNotIn('CAUSAL_SHARED_EXPOSITION',{i['code'] for i in narrative.blockers(r)})

    def test_untagged_line_cannot_hide_a_topic_change_from_review(self):
        ep = self.build()
        self.change(ep, 'narrative', lambda s:s['causality']['topics'].pop())
        r = narrative.report_for(ep)
        self.assertIn('CAUSAL_TOPIC_UNTAGGED',{i['code'] for i in r['issues']})

    def test_earlier_routine_and_genuine_silence_can_drive_without_dialogue(self):
        ep = self.build('trail')
        def ending(s):
            s['scenes'][-1]['beats'].append(dict(id='turun',at=9.,because=['putuskan_tidak'],
                action='Lepaskan pandangan dari batas setelah tidak ada tanda yang meyakinkan.',
                change='Sekarang Dani membiarkan jalur sebelumnya tanpa ia lewati.',channel='body'))
        def direction(n):
            # Keep this test draft-only: the existing last shot would need a
            # later separate proof frame for the additional action.
            n['beats'].append(dict(id='turun',lead='action',reason='Kembali ke arah yang dikenalnya.',rhythm='aftermath'))
            n['causality']['drivers'].insert(1,dict(beat='kenal_tanda', actor='dani', presentation='established',
                result='material',routine='Dia menandai jalur yang biasa dilewati.',
                why_now='Buat jejak saat masih cukup terang untuk melihat talinya.'))
            n['causality']['drivers'].append(dict(beat='turun', actor='dani', presentation='witnessed',
                result='choice',routine='Biasanya ia memilih jalur dengan tanda yang dikenali.',
                why_now='Tak ada jawaban setelah ia menunggu, sehingga ia tidak mau maju lagi.',
                trigger=dict(beat='putuskan_tidak',channel='silence')))
        self.change(ep,'screenplay',ending)
        self.change(ep,'narrative',direction)
        r = narrative.report_for(ep)
        self.assertEqual(r['issues'],[])
        self.assertEqual(r['causality']['drivers'][-1]['trigger']['channel'],'silence')
