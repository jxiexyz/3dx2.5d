from copy import deepcopy
from io import StringIO
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import wave

from examples.continuity_rehearsal import author
from kampung import cli, narrative, review, screenplay
from kampung.character_art import joints
from kampung.composition import transform
from kampung.hand_continuity import Track, assign
from kampung.model import load, write
from kampung.style import json_read
from kampung.world import World
from kampung.zoom import view


class CutTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.ep=Path(temp.name)/'stage';cli.init(self.ep,cinematic=True)
        author(self.ep)

    def edit(self,name,fn):
        f=self.ep/(name+'.json');out=json_read(f);fn(out);write(f,out)

    def test_actual_production_data_has_one_take_reaction_source_and_later_reveal(self):
        p,c,w,t=load(self.ep)
        r=narrative.report_for(self.ep,(p,c,w,t))
        self.assertEqual(r['issues'],[])
        one,=r['cut_sound']
        self.assertEqual((one['recording_row'],one['cut_frame']),(0,66))
        self.assertEqual(one['hearing'][0]['assumed_source']['id'],'bima')
        self.assertEqual(one['source']['id'],'pipa_rel')
        self.assertLess(one['first_frame'],one['hearing'][0]['reaction_frame'])
        self.assertLess(one['hearing'][0]['reaction_frame'],one['reveal_frame'])
        self.assertLess(one['first_frame'],one['cut_frame'])
        self.assertLess(one['cut_frame'],one['end_frame_exclusive'])

    def test_sound_must_actually_cross_cut_through_one_recording(self):
        self.edit('treatment',lambda t:t['audio'][0].update(start=.95,duration=.84))
        err=StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),redirect_stderr(err):
            self.assertEqual(cli.main(['plan','--episode','stage']),2)
        self.assertIn('must actually span the named cut',err.getvalue())

    def test_take_cannot_fake_continuity_with_early_fade(self):
        self.edit('treatment',lambda t:t['audio'][0].update(fade_in=1.28))
        with self.assertRaisesRegex(ValueError,'uninterrupted program audio'):load(self.ep)

    def test_local_take_is_probed_before_animation_not_just_path_check(self):
        with wave.open(str(self.ep/'audio/plat-fixture.wav'),'wb') as f:
            f.setparams((1,2,48000,0,'NONE','not compressed'));f.writeframes(bytes(4800))
        with self.assertRaisesRegex(ValueError,'exceeds the actual local take'):load(self.ep)

    def test_false_assumption_cannot_override_actor_knowledge(self):
        self.edit('screenplay',lambda s:s['facts'][0].update(known_to=['lila']))
        with self.assertRaisesRegex(ValueError,'contradicts this listener'):load(self.ep)

    def test_early_reaction_and_real_source_target_are_checked(self):
        self.edit('treatment',lambda t:t['continuity']['sounds'][0]['hearing'][0]['reaction'].update(t=.40))
        with self.assertRaisesRegex(ValueError,'still-playing take'):load(self.ep)
        author(self.ep)
        self.edit('screenplay',lambda s:s['scenes'][0]['beats'][2]['evidence'].update(target=dict(kind='prop',id='meja_dok')))
        with self.assertRaisesRegex(ValueError,'evidence must show the authored source'):load(self.ep)

    def _bridge_fixture(self):
        # A local *non-speech* stand-in solely for verifying the external VO contract.
        # No synthetic speech is generated, and no lexical/audio equality is being inferred.
        def update(t):
            t['audio'].append(dict(file='audio/plat-fixture.wav',role='vo',start=1.30,duration=2.7,gain=-15.))
            t['shots'][0]['captions']=[dict(text='Cuma uji waktu.',start=1.55,end=2.2)]
            t['shots'][1]['captions']=[dict(text='Cuma uji waktu.',start=0.,end=1.3)]
        self.edit('treatment',update)
        def cue(s):
            s['cues'].append(dict(id='contoh_bridge',channel='dialogue',beat='dengar',speaker='bima',
              listener='lila',text='Cuma uji waktu.',display='caption',
              playback=dict(kind='external_vo',audio_cue=1),
              timing=dict(shot='tahan',start=1.55,end_shot='balik',end=1.3),
              delivery=dict(intent='Probe placement, not a spoken take.',emotion='Biasa',intensity=.15,pace='ordinary',volume='soft')))
        self.edit('screenplay',cue)
        def notes(n):
            n['lines']=[dict(id='contoh_bridge',placement='bridged',purpose='connect',adds='A test of one take under two consecutive pictures, not a spoken performance.')]
            n['voices']=[dict(speaker='bima',identity='Original rehearsal cast member.',register='Conversational rehearsal only.')]
        self.edit('narrative',notes)

    def test_same_external_line_has_one_absolute_schedule_and_contiguous_caption_slices(self):
        self._bridge_fixture()
        p,c,w,t=load(self.ep);s=screenplay.optional(self.ep)
        _,_,_,schedule,_,_=screenplay.bind(s,p,c,w,t,None)
        x,=schedule
        self.assertEqual((x['shot'],x['end_shot'],x['audio_cue']),('tahan','balik',1))
        a,b=x['caption_spans']
        self.assertEqual(a['end_frame_exclusive'],b['first_frame'])
        self.assertNotIn('CAPTION_LOAD',{a['code'] for a in review.issues(p,c,w,t,schedule=schedule)})
        self.assertEqual(narrative.report_for(self.ep,(p,c,w,t))['issues'],[])

    def test_crosscut_missing_caption_or_no_recording_cannot_pass(self):
        self._bridge_fixture()
        self.edit('treatment',lambda t:t['shots'][1].update(captions=[]))
        with self.assertRaisesRegex(ValueError,'CAPTION_CONFLICT'):load(self.ep)
        self.edit('screenplay',lambda s:s['cues'][0].update(playback=dict(kind='timing_only')))
        with self.assertRaisesRegex(ValueError,'CUE_CROSSCUT_RECORDING'):load(self.ep)

    def test_visual_support_and_prop_teleport_are_hard_errors(self):
        self.edit('treatment',lambda t:t['continuity']['props'][0]['keys'][5]['at'].__setitem__(0,.19))
        with self.assertRaisesRegex(ValueError,'same position'):load(self.ep)
        author(self.ep)
        self.edit('treatment',lambda t:[k['at'].__setitem__(1,.95) for k in t['continuity']['props'][0]['keys'][:2]])
        with self.assertRaisesRegex(ValueError,'bottom does not contact'):load(self.ep)

    def test_an_out_of_reach_grip_is_not_painted_as_a_stretch(self):
        self.edit('treatment',lambda t:t['continuity']['props'][0]['keys'][3]['at'].__setitem__(1,1.75))
        with self.assertRaisesRegex(ValueError,'out of reachable arm length'):load(self.ep)

    def test_no_handoff_without_two_distinct_grips(self):
        self.edit('treatment',lambda t:[k['holder'].update(grip='kiri') for k in t['continuity']['props'][0]['keys']
                                        if k.get('holder',{}).get('actor')=='bima'])
        with self.assertRaisesRegex(ValueError,'separate grips'):load(self.ep)

    def test_reverse_changes_projection_not_shared_wrist_or_world_anchor(self):
        p,c,w,t=load(self.ep);tr=Track(t,p['fps'],w);w=World(w['pos_air'])
        original,reverse=t['shots'][:2]; boundary=2.2
        now=[]
        for shot in (original,reverse):
            local=shot['duration'] if shot['id']=='tahan' else 0.
            moved,hand=tr.sample(w,shot,boundary)
            c0=view(1080,1920,shot,local,w,c,boundary)
            actor=next(a for a in shot['actors'] if a['id']=='lila')
            pose,*_=joints(w,c['lila'],actor,local,c0)
            assign(pose,pose['height'],hand['lila'])
            q=pose['hands'][1]
            prop=moved['lampu_genggam']
            self.assertLess(sum(abs(a-b) for a,b in zip(q,transform(w,prop,(-.093,.222,0.)))),.012)
            now.append((q,c0.point(q)))
        self.assertEqual(now[0][0],now[1][0])
        self.assertNotEqual(now[0][1],now[1][1])
