from contextlib import redirect_stderr,redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from examples.coverage_rehearsal import author
from kampung import cli,coverage,narrative,screenplay
from kampung.cut_sound import verify_takes
from kampung.model import load,write
from kampung.style import json_read


class Coverage(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)/'coverage'
        cli.init(self.ep,causal=True)
        author(self.ep)

    def command(self,*args):
        out=StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),redirect_stderr(out),redirect_stdout(out):
            status=cli.main([*args,'--episode','coverage'])
        return status,out.getvalue()

    def treatment(self,fn):
        path=self.ep/'treatment.json'
        values=json_read(path);fn(values);write(path,values)

    def test_purpose_led_camera_and_offscreen_speaker_in_real_review(self):
        self.assertEqual(self.command('plan')[0],0)
        status,log=self.command('review')
        self.assertEqual(status,0,log)
        r=json_read(self.ep/'build/review.json')
        self.assertFalse([x for x in r['warnings'] if x['code'].startswith('COVERAGE_')])
        q={x['shot']:x for x in r['coverage']}
        self.assertTrue(all(v>.19 for v in q['ayi_tahan']['axis']['signed_views']))
        self.assertEqual(q['ayi_tahan']['dialogue'][0]['speaker'],'nini')
        self.assertEqual(q['ayi_tahan']['dialogue'][0]['watch'],'cucu')
        self.assertEqual(q['sapu_remah']['watch'],dict(kind='prop',id='sapu'))
        self.assertEqual(q['nini_pamali']['purpose'],'hold')
        self.assertNotIn('OFFSCREEN_SPEAKER_VISIBLE',{i['code'] for i in narrative.report_for(self.ep,load(self.ep))['issues']})

    def test_authoring_unknown_attention_reference_fails_at_plan(self):
        self.treatment(lambda t:t['shots'][2]['coverage']['watch'].update(id='missing'))
        status,log=self.command('plan')
        self.assertEqual(status,2)
        self.assertIn('coverage.watch',log)

    def test_real_axis_flip_across_insert_and_neutral_reset(self):
        p,c,w,t=load(self.ep)
        flip=t['shots'][3];flip['camera'][0]['eye'][2]=9.87
        warns,_=coverage.audit(p,c,w,t)
        self.assertIn(('ayi_tahan','COVERAGE_AXIS_FLIP'),{(x['shot'],x['code']) for x in warns})
        # An unannotated insert cannot reset the established two-player line.
        insert=t['shots'][1]; del insert['coverage']
        warns,_=coverage.audit(p,c,w,t)
        self.assertIn('COVERAGE_AXIS_FLIP',{x['code'] for x in warns})
        # Use an actual on-axis shot, not just a flag: x=-1.55, z along line.
        insert['coverage']=dict(purpose='place',watch=dict(kind='world',id=insert['world']),
            reason='A neutral reframing shows where the pair is before the new side.',
            axis=dict(pair=['nini','cucu'],mode='neutral'))
        insert['camera']=[dict(t=0,eye=[-1.55,1.55,8.588],look=[.2,1.46,9.04],lens=.55,ease='linear')]
        t['shots'][2]['coverage'].pop('axis')
        # Hold the eventual final setup outside this test's connected sequence.
        t['shots'][4]['coverage'].pop('axis')
        warns,_=coverage.audit(p,c,w,t)
        self.assertFalse({'COVERAGE_AXIS_FLIP','COVERAGE_FALSE_NEUTRAL'}&{x['code'] for x in warns})
        insert['camera'][0]['eye'][2]=7.5
        warns,_=coverage.audit(p,c,w,t)
        self.assertIn('COVERAGE_FALSE_NEUTRAL',{x['code'] for x in warns})

    def test_review_warns_about_repeated_front_full_and_cut_per_turn_but_wide_hold_is_valid(self):
        p,c,w,t=load(self.ep)
        original=t['shots'][0]
        seq=[]; schedule=[]
        for i,who in enumerate(('nini','cucu','nini','cucu')):
            s=deepcopy(original);s.update(id=f'plain_{i}',duration=2.,actors=[deepcopy(next(a for a in original['actors'] if a['id']==who))])
            s['actors'][0]['heading']=180.
            s['actors'][0]['acting']=[dict(t=0,act='idle',face='front')]
            x=s['actors'][0]['path'][0]['at'][0]
            s['camera']=[dict(t=0,eye=[x,1.70,7.24],look=[x,1.38,9.08],lens=.59,anchor=.48)]
            s['focus']=who;s.pop('coverage')
            seq.append(s)
            schedule.append(dict(id=f'cue_{i}',speaker=who,channel='dialogue',first_frame=60*i,end_frame_exclusive=60*i+35,playback='timing_only'))
        t.update(shots=seq);t.pop('continuity')
        warns,_=coverage.audit(p,c,w,t,schedule)
        self.assertEqual({'COVERAGE_FRONT_FULL_RUN','COVERAGE_CUT_PER_TURN'},{x['code'] for x in warns})
        for s in seq:
            s['coverage']=dict(purpose='hold',watch=dict(kind='actor',id=s['focus']),reason='Track an intentional reaction without coverage for its own sake.')
        warns,_=coverage.audit(p,c,w,t,schedule)
        self.assertFalse(warns)

    def test_one_external_take_runs_from_shown_speaker_to_listener(self):
        p,c,w,t=load(self.ep)
        script=json_read(self.ep/'screenplay.json')
        n=json_read(self.ep/'narrative.json')
        cue=script['cues'][0]
        cue['timing']=dict(shot='nini_dengar',start=.80,end_shot='ayi_tahan',end=1.64)
        # The source is a deliberately non-voice test signal on a VO-role test row.
        # It is not part of the demo mix and is not speech alignment evidence.
        t['audio'].append(dict(file='audio/maghrib-air.wav',role='vo',start=0,duration=13.5))
        cue['playback']=dict(kind='external_vo',audio_cue=2)
        t['shots'][2]['captions']=[dict(start=.8,end=1.7,text=cue['text'])]
        t['shots'][3]['captions'][0]['start']=0.
        n['lines'][0]['placement']='over_cut'
        write(self.ep/'screenplay.json',script)
        write(self.ep/'narrative.json',n)
        write(self.ep/'treatment.json',t)
        vals=load(self.ep)
        binding=screenplay.bind(script,*vals,None)
        verify_takes(self.ep,t,binding[3])
        line=next(s for s in binding[3] if s['id']==cue['id'])
        self.assertEqual(line['audio_cue'],2)
        self.assertEqual(line['shot_spans'][0]['end_frame_exclusive'],line['shot_spans'][1]['first_frame'])
        self.assertFalse([i for i in narrative.report_for(self.ep,vals)['issues'] if i['code']=='OVER_CUT_SPEAKER_STAGING'])
        status,log=self.command('plan');self.assertEqual(status,0,log)
        status,log=self.command('review');self.assertEqual(status,0,log)
        s=next(q for q in json_read(self.ep/'build/review.json')['coverage'] if q['shot']=='ayi_tahan')
        self.assertTrue(s['dialogue'][0]['crosses_in'])
        self.assertEqual((s['dialogue'][0]['speaker'],s['dialogue'][0]['watch']),('nini','cucu'))
        # If the speaker is never visible this is ordinary offscreen voice, not over_cut.
        t['shots'][2]['camera'][0]['look'][0]=.62
        write(self.ep/'treatment.json',t)
        p,c,w,t=load(self.ep)
        result=narrative.report_for(self.ep,(p,c,w,t))
        self.assertIn('OVER_CUT_SPEAKER_STAGING',{i['code'] for i in result['issues']})
