from contextlib import redirect_stderr,redirect_stdout
from copy import deepcopy
from io import StringIO
import math
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from unittest.mock import patch
import wave

from examples.screenplay_stories import drama,horor,author
from kampung import screenplay as sc,speech
from kampung.cli import init,main
from kampung.model import load,source_hash,validate,write
from kampung.style import json_read

PROJ=dict(width=1080,height=1920,fps=30,palette='rimba_day',captions='burn',caption_limit_cps=19)

def story(pick=drama):
    cast,w,shots,s,lines=pick()
    return s,dict(PROJ),{a['id']:a for a in cast},{w['id']:w},dict(shots=shots,audio=[]),dict(schema_version=1,lines=lines)

def b(src,i):return src['scenes'][0]['beats'][i]

class StoryStructure(TestCase):
    def test_two_genres_select_different_guidance_and_bind_real_picture(self):
        reports=[]
        for factory in (drama,horor):
            src,*vals=story(factory);validate('screenplay',src)
            st,adapter,frames,timed,notes,length=sc.bind(src,*vals)
            result=sc.report(src,st,frames,timed,notes,length,30)
            reports.append(result)
            self.assertEqual(result['status'],'picture_bound')
            self.assertEqual(len(adapter['beats']),4)
            self.assertEqual(notes,[])
        a,z=reports
        self.assertNotEqual(a['creative_options']['genre_note'],z['creative_options']['genre_note'])
        self.assertGreater(a['runtime']['seconds'],z['runtime']['seconds'])
        self.assertEqual(a['runtime']['external_vo_seconds'],0.)
        self.assertEqual(z['runtime']['planned_line_seconds'],0.)
        self.assertIn('teh_disimpan',a['end_character_knowledge']['mira'])
        self.assertEqual(z['beat_bindings']['bayang_pasangan']['camera']['engine'],'direction')

    def test_future_cause_fails_but_effect_first_can_be_a_real_flashback(self):
        a,*_=story(horor);b(a,1)['because']=['bayang_pasangan']
        with self.assertRaisesRegex(sc.StoryError,'CAUSAL_CLOCK'):sc.inspect_story(a)
        a,*_=story(horor)
        old=a['scenes'][0];opening,clue,answer,ending=old['beats']
        opening['because']=[answer['id']];clue['because']=[]
        old.update(beats=[opening],clock=11)
        a['scenes'] += [dict(old,id='flashback',clock=0,beats=[clue]),
                        dict(old,id='reveal',clock=1,beats=[answer]),
                        dict(old,id='after',clock=18,beats=[ending])]
        r=sc.inspect_story(a)
        self.assertEqual(r['order'][0],opening['id'])
        self.assertLess(r['clock'][clue['id']],r['clock'][opening['id']])

    def test_knowledge_and_state_cannot_arrive_from_thin_air(self):
        a,*_=story();a['facts'][0]['known_to']=[]
        with self.assertRaisesRegex(sc.StoryError,'TELLER_NOT_INFORMED'):sc.inspect_story(a)
        a,*_=story();b(a,2)['learn']=[dict(actor='mira',fact='teh_disimpan',via='infer')]
        with self.assertRaisesRegex(sc.StoryError,'UNLEARNED_FACT'):sc.inspect_story(a)
        a,*_=story();b(a,3)['state'][0]['before']='sudah_duduk'
        with self.assertRaisesRegex(sc.StoryError,'STATE_CONTINUITY'):sc.inspect_story(a)

    def test_must_pay_or_bound_question_and_earn_twist(self):
        a,*_=story(horor);b(a,2).pop('closes')
        with self.assertRaisesRegex(sc.StoryError,'DANGLING_PROMISE'):sc.inspect_story(a)
        a,*_=story(horor);a['brief']['ending']='ambiguous';a['questions'][0]['ending']='ambiguous'
        with self.assertRaisesRegex(sc.StoryError,'AMBIGUITY'):sc.inspect_story(a)
        a['questions'][0]['bounds']=['Sosok itu sungguhan.','Dani membaca kain yang bergerak sebagai sosok.']
        self.assertIn('simpul_di_mana',sc.inspect_story(a)['questions'])
        b(a,1).pop('set_up')
        with self.assertRaisesRegex(sc.StoryError,'UNPLANTED_PAYOFF'):sc.inspect_story(a)

    def test_speaker_knowledge_and_direction_not_in_clean_text(self):
        a,*_=story();a['cues'][0]['text']='[pelan] Yang kiri buat kamu.'
        with self.assertRaisesRegex(sc.StoryError,'TEXT_NOT_CLEAN'):sc.inspect_story(a)
        a,*_=story();a['cues'][0]['beat']='cangkir_lebih'
        with self.assertRaisesRegex(sc.StoryError,'EARLY_REVEAL'):sc.inspect_story(a)

    def test_limited_narrator_depends_on_when_they_tell_the_story(self):
        a,p,c,w,t,l=story()
        x=a['cues'][1]
        x.update(channel='narration',display='audio_only',asserts=['teh_disimpan'],playback={'kind':'timing_only'})
        a['narration']=dict(mode='reflective',voice='mira',clock=46.)
        t['shots'][3]['captions']=[]; l['lines']=l['lines'][:1]
        self.assertEqual(len(sc.bind(a,p,c,w,t,l)[3]),2)
        a['narration']['clock']=39.
        with self.assertRaisesRegex(sc.StoryError,'NARRATOR_CLOCK'):sc.inspect_story(a)

class PictureSchedule(TestCase):
    def test_frame_level_reveal_caption_and_viseme_agree(self):
        a,p,c,w,t,l=story();b(a,2)['evidence']['time']=1.13
        with self.assertRaisesRegex(sc.StoryError,'REVEAL_BEFORE_IMAGE'):sc.bind(a,p,c,w,t,l)
        a,p,c,w,t,l=story();t['shots'][2]['captions'][0]['text']='Yang kiri. Masih anget.'
        with self.assertRaisesRegex(sc.StoryError,'CAPTION_CONFLICT'):sc.bind(a,p,c,w,t,l)
        a,p,c,w,t,l=story();t['shots'][2]['captions'][0]['end']+=.06
        with self.assertRaisesRegex(sc.StoryError,'CAPTION_CONFLICT'):sc.bind(a,p,c,w,t,l)
        a,p,c,w,t,l=story();l['lines'][0]['start']+=.06
        with self.assertRaisesRegex(sc.StoryError,'VISEME_CONFLICT'):sc.bind(a,p,c,w,t,l)

    def test_world_scene_prop_and_evidence_frame_must_exist(self):
        a,p,c,w,t,l=story();b(a,1)['evidence']['target']['part']='cup_not_here'
        with self.assertRaisesRegex(sc.StoryError,'EVIDENCE_TARGET'):sc.bind(a,p,c,w,t,l)
        a,p,c,w,t,l=story();b(a,2)['evidence']['time']=3.86
        with self.assertRaisesRegex(sc.StoryError,'EVIDENCE_TIME'):sc.bind(a,p,c,w,t,l)
        a,p,c,w,t,l=story();a['scenes'][0]['world']='sawah_fiktif'
        with self.assertRaisesRegex(sc.StoryError,'SCENE_WORLD'):sc.bind(a,p,c,w,t,l)

    def test_two_speakers_must_author_overlap_explicitly(self):
        a,p,c,w,t,l=story();x=a['cues'][0];y=deepcopy(x)
        y.update(id='potong',speaker='mira',listener='ibu',display='audio_only',asserts=[],playback={'kind':'timing_only'})
        a['cues'].append(y)
        with self.assertRaisesRegex(sc.StoryError,'CUE_OVERLAP'):sc.bind(a,p,c,w,t,l)
        x['explicit_crosstalk']=y['id'];y['explicit_crosstalk']=x['id']
        _,_,_,lines,warnings,_=sc.bind(a,p,c,w,t,l)
        self.assertEqual(len(lines),3)
        self.assertIn('NO_AUDIO_PLANNED',{n['code'] for n in warnings})

    def test_sound_led_beat_needs_import_scheduled_in_the_edit(self):
        a,p,c,w,t,l=story(horor);k=b(a,1);k['channel']='sound'
        with self.assertRaisesRegex(sc.StoryError,'SOUND_BINDING'):sc.bind(a,p,c,w,t,l)
        k['sound_binding']=dict(cue=0,role='fx')
        t['audio']=[dict(role='fx',file='audio/local.wav',start=3.63,duration=.24)]
        with self.assertRaisesRegex(sc.StoryError,'SOUND_TIMING'):sc.bind(a,p,c,w,t,l)
        t['audio'][0].update(start=2.98,duration=.31)
        self.assertEqual(sc.bind(a,p,c,w,t,l)[2][k['id']]['sound_binding']['role'],'fx')

    @skipUnless(shutil.which('ffmpeg'),'requires local FFmpeg')
    def test_external_take_reads_actual_pcm_nonvoice_fixture_and_authored_mouth(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/'dialogue';init(ep);author(ep,'drama')
            a=json_read(ep/'screenplay.json');t=json_read(ep/'treatment.json');l=json_read(ep/'dialogue.json')
            a['cues'][0]['playback'].update(kind='external_vo',audio_cue=0)
            l['lines'][0].update(source='external_vo',audio_cue=0)
            t['audio']=[dict(file='audio/fixture.wav',role='vo',start=5.30,trim=.14,duration=2.28)]
            with wave.open(str(ep/'audio'/'fixture.wav'),'wb') as f:
                f.setparams((1,2,8000,0,'NONE','not compressed'))
                f.writeframes(b''.join(struct.pack('<h',round(2300*math.sin(i*.101))) for i in range(24000)))
            write(ep/'screenplay.json',a);write(ep/'treatment.json',t);write(ep/'dialogue.json',l)
            values=load(ep)
            actual=speech.prepare(ep,*values)
            self.assertGreater(actual.shots['jawab_ibu']['ibu'][0].gain(1.13),.85)
            self.assertEqual(sc.bind(a,*values,l)[3][0]['playback'],'external_vo')
            t['audio'][0]['start']=6.
            write(ep/'treatment.json',t)
            with self.assertRaisesRegex(ValueError,'external VO timeline|VO_TIMING'):load(ep)

class CLIFlow(TestCase):
    def test_draft_and_new_plan_evidence_feedback_and_stale_protection(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/'episodes'/'script_independent';ep.parent.mkdir()
            def run(*args):
                with patch('kampung.cli.episode',lambda _:ep),redirect_stdout(StringIO()),redirect_stderr(StringIO()):
                    return main([*args,'--episode','script_independent'])
            self.assertEqual(run('init'),0)
            author(ep,'drama',True)
            self.assertEqual(run('brief','--draft'),0)
            self.assertEqual(json_read(ep/'build'/'screenplay.json')['status'],'draft_only')
            self.assertEqual(run('plan'),2)
            author(ep,'drama')
            self.assertEqual(run('brief'),0)
            self.assertEqual(run('screenplay'),0)
            clean=(ep/'build'/'dialog-bersih.txt').read_text()
            self.assertIn('Yang kiri buat kamu.',clean)
            self.assertIn('Kirain Ibu udah tidur.',clean)
            self.assertNotIn('subtext',clean)
            self.assertIn('subtext',(ep/'build'/'performance.md').read_text())
            self.assertEqual(run('storyboard'),0)
            self.assertEqual(run('review'),0)
            self.assertEqual(run('approve','--by','fixture','--note','Sengaja tanpa proxy'),2)
            self.assertEqual(run('learn','--beat','duduk','--reviewer','Editor fixture','--category','story',
                            '--problem','Ritme reaksi belum diuji','--correction','Periksa jeda setelah duduk.'),0)
            p=ep/'screenplay.json';a=json_read(p);a['brief']['theme']='Tema telah ditinjau.'
            old=source_hash(ep);write(p,a)
            self.assertNotEqual(old,source_hash(ep))
            self.assertEqual(run('storyboard'),2)
