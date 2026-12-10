"""Real authoring/CLI checks for forward ellipses and returning narration."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.time_bridge import author
from examples.demo import cap
from kampung import cli, narrative
from kampung.model import load, plan, validate, write
from kampung.style import json_read


class TemporalEdit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)/'film'
        cli.init(self.ep,living=True)

    def edit(self,name,func):
        path=self.ep/(name+'.json')
        data=json_read(path)
        func(data)
        write(path,data)

    def cmd(self,*args):
        buf=io.StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),contextlib.redirect_stdout(buf),contextlib.redirect_stderr(buf):
            ret=cli.main([args[0],'--episode','film',*args[1:]])
        return ret,buf.getvalue()

    def check_codes(self, code, draft=False):
        args=('narrative','--draft') if draft else ('narrative',)
        _, txt=self.cmd(*args)
        report=json.loads(txt)
        self.assertIn(code,{p['code'] for p in report['issues']})
        return report

    def test_living_default_can_show_night_then_resume_reflective_voice(self):
        author(self.ep)
        rc,_=self.cmd('plan')
        self.assertEqual(rc,0)
        rc,txt=self.cmd('review')
        self.assertEqual(rc,0,txt)
        out=json.loads(txt)
        self.assertEqual(out['frames'],537)
        edit=out['narrative_edit']
        row=edit['temporal_ellipses'][0]
        self.assertEqual((row['elapsed_seconds'],row['edit_cut_seconds']), (14400,12.3))
        self.assertEqual(row['palettes'],['late_dusk','rimba_night'])
        self.assertEqual(row['worlds'][0],row['worlds'][1])
        self.assertTrue(row['empty_landing_voice'])
        self.assertEqual(row['voice']['playback'],'timing_only')
        self.assertEqual(edit['narration_edit']['after_opening'],['pilih_tinggal'])
        self.assertFalse([i for i in json_read(self.ep/'build/narrative.json')['issues'] if i['severity']=='blocker'])

    def test_invalid_story_interval_and_missing_inherited_consequence(self):
        for mode, code in (('clock','ELLIPSIS_CLOCK'),('carry','ELLIPSIS_CAUSE')):
            with self.subTest(mode=mode):
                author(self.ep,mode)
                self.check_codes(code,draft=True)
        self.edit('narrative',lambda n:n['ellipses'].append(n['ellipses'][0]))
        self.check_codes('ELLIPSIS_BOUNDARY',draft=True)

    def test_false_lighting_signal_rejected_in_real_proxy_route(self):
        author(self.ep,'light')
        plan(self.ep)
        rc,txt=self.cmd('render','--proxy')
        self.assertEqual(rc,2,txt)
        self.assertIn('ELLIPSIS_UNCHANGED_LOOK',txt)
        self.assertFalse((self.ep/'final/preview.mp4').exists())

    def test_narrator_still_cannot_recap_or_spoil_on_transition(self):
        author(self.ep,'recap')
        self.check_codes('VO_RESTATES_PICTURE')
        # Foresight is still protected even if the line is dressed as an
        # otherwise valid transition and uses restrained near-cut timing.
        author(self.ep)
        def plot(s):
            s['facts'].append(dict(id='pelita_padamin',statement='The lamp is deliberately extinguished.',known_to=['deni'],audience=False))
            b=s['scenes'][-1]['beats'][0]
            b.update(reveal=['pelita_padamin'])
            s['cues'][0]['speculates']=['pelita_padamin']
        self.edit('screenplay',plot)
        def protect(n):
            n['beats'][-1]['picture_facts']=['pelita_padamin']
        self.edit('narrative', protect)
        self.check_codes('VO_PREEMPTS_FIRST_EXPERIENCE')

    def test_voice_free_ellipsis_and_unmarked_continuous_cut_are_valid(self):
        author(self.ep,'silent')
        r=narrative.report_for(self.ep,load(self.ep))
        self.assertFalse(r['issues'])
        self.assertNotIn('voice',r['temporal_ellipses'][0])
        self.edit('narrative',lambda n:n.pop('ellipses'))
        warning=self.check_codes('UNMARKED_STORY_GAP')
        self.assertEqual(warning['issues'][0]['severity'],'review')
        self.edit('screenplay',lambda s:s['scenes'][-1].update(clock=12.))
        r=narrative.report_for(self.ep,load(self.ep))
        self.assertFalse(r['issues'])
        self.assertFalse(r['temporal_ellipses'])

    def test_real_file_binding_spans_picture_cut_without_duplicate_take(self):
        author(self.ep)
        begin,end=3.01,.62
        text='Di rumah, aku nggak perlu alasan.'
        def timeline(t):
            t['shots'][-2]['captions'].append(cap(begin,4.,text))
            t['shots'][-1]['captions']=[cap(0.,end,text)]
            # A local non-voice WAV stands in for file/timing validation only.
            # Never treat it as intelligible or render it as spoken evidence.
            t['audio'].append(dict(file='audio/night-yard.wav',start=8.3+begin,
                duration=4.-begin+end,role='vo'))
        self.edit('treatment',timeline)
        def script(s):
            cue=s['cues'][-1]
            cue.update(beat='dekat_rumah',text=text,
                       timing=dict(shot='langkah',start=begin,end_shot='halaman_malam',end=end),
                       playback=dict(kind='external_vo',audio_cue=2))
        self.edit('screenplay',script)
        vals=load(self.ep)
        r=narrative.report_for(self.ep,vals)
        self.assertFalse([i for i in r['issues'] if i['severity']=='blocker'],r['issues'])
        b=r['temporal_ellipses'][0]
        self.assertEqual(b['voice']['kind'],'across_cut')
        self.assertLess(b['voice']['first_frame'],b['cut_frame'])
        self.assertGreater(b['voice']['end_frame_exclusive'],b['cut_frame'])

    def test_changed_place_needs_geometry_not_only_a_new_world_id(self):
        author(self.ep,'silent')
        from copy import deepcopy
        def places(rows):
            rows.append(dict(deepcopy(rows[0]),id='seberang'))
        self.edit('worlds',places)
        self.edit('treatment',lambda t:t['shots'][-1].update(world='seberang'))
        self.edit('narrative',lambda n:n['ellipses'][0].update(signal='place'))
        def script(s):
            scene=s['scenes'][-1]
            scene['world']='seberang'
            scene['beats'][0]['evidence']['target']['id']='seberang'
        self.edit('screenplay',script)
        self.check_codes('ELLIPSIS_UNCHANGED_PLACE')
        self.edit('worlds',lambda w:w[1]['objects'][6]['at'].__setitem__(0,-1.80))
        r=narrative.report_for(self.ep,load(self.ep))
        self.assertFalse(r['issues'],r['issues'])

    def test_same_world_return_does_not_waive_unexplained_body_shift(self):
        author(self.ep,'silent')
        def new_mark(t):
            from copy import deepcopy
            a=deepcopy(t['shots'][-2]['actors'][0])
            x,z=a['path'][-1]['at']
            a['path']=[dict(t=0,at=[x-1.2,z],ease='linear')]
            a['acting']=[dict(t=0,act='idle',face='rear')]
            t['shots'][-1]['actors']=[a]
        self.edit('treatment',new_mark)
        self.edit('screenplay',lambda s:s['scenes'][-1]['cast'].append('deni'))
        def details(n):
            s=n['scenes'][-1]
            s['wants']=[dict(actor='deni',goal='Look at the lamp from the yard.')]
            s['start']=dict(mode='stillness',reason='He pauses outdoors before the settled end.')
        self.edit('narrative',details)
        self.check_codes('ELLIPSIS_ACTOR_SHIFT')
        self.edit('treatment',lambda t:t['shots'][-1].update(continuity_reason=
            'Much later, Deni steps down to his old mark at the foot of the porch.'))
        r=narrative.report_for(self.ep,load(self.ep))
        self.assertFalse(r['issues'],r['issues'])
        self.assertEqual(r['temporal_ellipses'][0]['actor_moves_over_point85m'],{'deni':1.2})

    def test_audio_can_be_placed_near_end_of_fifteen_minute_edit(self):
        # The 15-minute runtime is independent of the previous scene's
        # four-hour story clock. Validate and plan it, without a 27k-frame render.
        cli_episode=self.ep.parent/'long_edit'
        from examples.demo import demo as regular
        # Use existing short authored scene geometry but no extended story.
        regular(cli_episode)
        def long_cut(t):
            item=t['shots'][0]
            item.pop('caption',None)
            item['captions']=[]
            item['duration']=30.
            t['shots']=[dict(item,id='part_'+str(i)) for i in range(30)]
            t['audio']=[dict(t['audio'][0],start=891.,duration=.2,fade_in=0.,fade_out=0.)]
        src=cli_episode/'treatment.json'
        t=json_read(src)
        long_cut(t)
        write(src,t)
        r=plan(cli_episode)
        self.assertEqual(r['frames'],900*load(cli_episode)[0]['fps'])
        t=json_read(cli_episode/'treatment.json')
        t['audio'][0]['start']=1801.
        with self.assertRaises(ValueError):
            validate('treatment',t)

if __name__=='__main__':
    unittest.main()
