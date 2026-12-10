import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kampung import cli,narrative
from kampung.model import load,plan,write
from kampung.style import json_read
from examples.voice_first_story import author,LENGTHS


class FirstExperience(unittest.TestCase):
    def build(self,bad=None):
        folder=tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        ep=Path(folder.name)/'study'
        cli.init(ep,cinematic=True);author(ep,bad)
        return ep

    def edit(self,ep,name,change):
        p=ep/(name+'.json');x=json_read(p);change(x);write(p,x)

    def review(self,ep,checked=True):
        r=narrative.report_for(ep)
        vox={'konteks_rumah','konteks_pantangan','kacau'}
        doc=dict(schema_version=1,reviewer='Fixture Reviewer',basis=r['basis'],
            criteria={k:dict(status='pass',basis=['pulang'],notes='Fixture coverage only; not a real person approving this film.') for k in narrative.RULES},
            readthrough=[dict(cue=x['cue'],status='pass',notes='Test fixture intended to exercise exact event ordering.',
                              **({'narrator_priority':dict(beats_checked=['bersiul','balasan','nama_dipanggil'],
                                 first='First the authentic effect, then the character call and the reaction.',
                                 adds='Memory and belief provide information the image does not narrate.')}
                                 if checked and x['cue'] in vox else {})) for x in r['readthrough']])
        write(ep/'script-review.json',doc)

    def command(self,ep,*args):
        log=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep), contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            code=cli.main([args[0],'--episode','study',*args[1:]])
        return code,log.getvalue()

    def test_exact_three_bad_patterns_are_blocked_before_picture_output(self):
        for key in ('whistle','reply','call'):
            with self.subTest(key=key):
                ep=self.build(key);self.review(ep)
                self.assertEqual(plan(ep)['frames'],sum(LENGTHS))
                for action in [('narrative',),('stills',),('storyboard',),('render','--proxy'),('render',)]:
                    code,log=self.command(ep,*action)
                    self.assertEqual(code,2,log)
                    self.assertIn('VO_PREEMPTS_FIRST_EXPERIENCE',log)
                self.assertFalse((ep/'final').exists())

    def test_same_event_afterward_is_a_recap_not_a_retiming_fix(self):
        ep=self.build('recap');self.review(ep)
        r=narrative.report_for(ep,load(ep))
        codes={x['code'] for x in r['issues']}
        self.assertIn('VO_RETELLS_FIRST_EXPERIENCE',codes)
        self.assertNotIn('VO_COVERS_FIRST_EXPERIENCE',codes)

    def test_unrelated_context_cannot_talk_over_original_sound(self):
        ep=self.build('overlap');self.review(ep)
        r=narrative.report_for(ep,load(ep))
        codes={x['code'] for x in r['issues']}
        self.assertIn('VO_COVERS_FIRST_EXPERIENCE',codes)
        self.assertNotIn('VO_PREEMPTS_FIRST_EXPERIENCE',codes)
        self.assertNotIn('VO_RETELLS_FIRST_EXPERIENCE',codes)

    def test_same_window_blocks_bound_external_audio_before_export(self):
        ep=self.build('overlap')
        # A pre-existing tone WAV is a fixture for placement only, not generated
        # speech or a claim that detection decoded the content of a recording.
        def voice(s):
            next(c for c in s['cues'] if c['id']=='kacau')['playback']=dict(kind='external_vo',audio_cue=2)
        def external(t):
            t['audio'].append(dict(file='audio/siul.wav',role='vo',start=LENGTHS[0]/24+.82,duration=.43))
        self.edit(ep,'screenplay',voice);self.edit(ep,'treatment',external)
        self.review(ep)
        code,log=self.command(ep,'narrative','--action','export')
        self.assertEqual(code,2,log)
        self.assertIn('VO_COVERS_FIRST_EXPERIENCE',log)
        self.assertFalse((ep/'build/voice-external/current.json').exists())

    def test_picture_source_can_reserve_the_reaction_as_well(self):
        ep=self.build()
        self.edit(ep,'narrative',lambda d:d['first_experiences'].append(dict(beat='pulang',source='picture',
            quiet_before=.10,hold_after=.52)))
        self.review(ep)
        audit=narrative.report_for(ep,load(ep))
        self.assertTrue(any(x['code']=='VO_COVERS_FIRST_EXPERIENCE' and 'picture' in x['reason'] for x in audit['issues']))

    def test_distinct_memory_before_and_new_belief_after_are_allowed(self):
        ep=self.build();self.review(ep)
        draft=narrative.report_for(ep)
        self.assertEqual(narrative.blockers(draft),[])
        code,log=self.command(ep,'narrative','--draft','--action','approve','--by','Fixture Reviewer','--note','Regression test editorial proof.')
        self.assertEqual(code,0,log)
        plan(ep)
        r=narrative.report_for(ep,load(ep))
        self.assertEqual(narrative.blockers(r),[])
        a,b,c=r['first_experiences']
        self.assertEqual([x['source'] for x in (a,b,c)],['sound','sound','dialogue'])
        self.assertLess(a['quiet_frames'][1],b['quiet_frames'][0])
        self.assertLess(b['quiet_frames'][1],c['quiet_frames'][0])
        self.assertEqual(c['source_playback'],'timing_only') # no human recording supplied
        code,log=self.command(ep,'storyboard')
        self.assertEqual(code,0,log)
        self.assertTrue((ep/'build/storyboard.json').exists())

    def test_declared_fact_blocks_a_paraphrase_without_literal_match(self):
        ep=self.build('whistle')
        def rewrite(s):
            bad=next(c for c in s['cues'] if c['id']=='kacau')
            bad.update(text='Pakai tanda yang biasa kami gunakan.',asserts=['siul_deni'])
            beat=next(b for b in s['scenes'][0]['beats'] if b['id']=='bersiul')
            beat['learn']=[dict(actor='deni',fact='siul_deni',via='witness')]
        self.edit(ep,'screenplay',rewrite)
        r=narrative.report_for(ep)
        row=next(i for i in r['issues'] if i['code']=='VO_RETELLS_FIRST_EXPERIENCE')
        self.assertIn('siul_deni',row['reason'])

    def test_missing_editor_readthrough_and_bogus_event_are_blockers(self):
        ep=self.build();self.review(ep,checked=False)
        self.assertIn('VO_FIRST_READTHROUGH',{i['code'] for i in narrative.blockers(narrative.report_for(ep))})
        self.edit(ep,'narrative',lambda d:d['first_experiences'][-1].update(cue='konteks_rumah'))
        self.assertIn('FIRST_EXPERIENCE_SOURCE',{i['code'] for i in narrative.blockers(narrative.report_for(ep))})
