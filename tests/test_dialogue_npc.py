from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import wave
from unittest import TestCase, skipUnless
import numpy as np
from PIL import ImageChops
from examples.dialogue_story import BLUEPRINT,DIALOGUE,author,chapters,create_world
from kampung.camera import Camera
from kampung.cli import init
from kampung.facing import viewer,wrap
from kampung.model import load,source_hash,write
from kampung.npc import compile_blueprints,create
from kampung.render import Renderer
from kampung.speech import Cue,Track,REST,prepare,verify

def fixture():
    cast,_=compile_blueprints(BLUEPRINT)
    w=create_world()
    return ({'width':450,'height':800,'fps':30,'palette':'rimba_day','captions':'off'},
            {a['id']:a for a in cast},{w['id']:w},dict(shots=chapters(),audio=[]))

class SpeechTests(TestCase):
    def test_phasing_and_rest_outside_performance(self):
        x=deepcopy(DIALOGUE['lines'][0])
        a=Cue(x,0.,None)
        track=Track([a])
        self.assertIsNone(track.sample('other','raka',.71))
        self.assertEqual(track.sample('tanya','bu_ranti',.72),REST)
        self.assertEqual(track.sample('tanya','raka',.56),REST)
        closed=track.sample('tanya','raka',.64)
        rounded=track.sample('tanya','raka',.73)
        self.assertEqual(closed[0],0.)
        self.assertGreater(rounded[0],.5)
        self.assertGreater(rounded[2],.75)
        self.assertEqual(track.sample('tanya','raka',x['end']),REST)
        self.assertLess(abs(a.value(.717)[0]-a.value(.718)[0]),.05)

    def test_explicit_speaker_overlap_and_timings(self):
        p,c,w,t=fixture()
        q=deepcopy(DIALOGUE)
        verify(q,p,c,t)
        q['lines'][0]['speaker']='missing'
        with self.assertRaisesRegex(ValueError,'unknown dialogue speaker'):verify(q,p,c,t)
        q=deepcopy(DIALOGUE);q['lines'][0]['end']=3.15
        with self.assertRaisesRegex(ValueError,'fit the exported shot'):verify(q,p,c,t)
        q=deepcopy(DIALOGUE);q['lines'][0]['visemes'][1]['t']=.029
        with self.assertRaisesRegex(ValueError,'32 ms'):verify(q,p,c,t)
        q=deepcopy(DIALOGUE);line=q['lines'][1];line['shot']='tanya'
        with self.assertRaisesRegex(ValueError,'overlapping dialogue'):verify(q,p,c,t)
        for x in q['lines']:x['allow_crosstalk']=True
        verify(q,p,c,t)
        line['speaker']='raka'
        with self.assertRaisesRegex(ValueError,'overlapping dialogue'):verify(q,p,c,t)
        off=deepcopy(DIALOGUE)
        off['lines'][0].update(speaker='iwan',visibility='offscreen',visemes=[])
        verify(off,p,c,t)
        a=Cue(off['lines'][0],0.,None)
        self.assertEqual(a.value(1.0),REST)

    def test_legacy_actor_face_is_rejected_as_speech_target(self):
        p,c,w,t=fixture()
        c['raka']['rig']='legacy'
        with self.assertRaisesRegex(ValueError,'illustrated'):
            verify(DIALOGUE,p,c,t)

    def test_render_changes_only_visible_speaker_mouth_not_listener_or_rear(self):
        p,c,w,t=fixture()
        q=t['shots'][0]
        x=deepcopy(DIALOGUE['lines'][0]); x['visemes']=[{'t':0,'shape':'open'},{'t':.34,'shape':'wide'}]
        silent=deepcopy(x)
        silent['visemes']=[{'t':0,'shape':'rest'},{'t':.34,'shape':'rest'}]
        moving=Renderer(p,c,w,Track([Cue(x,0.,None)]))
        still=Renderer(p,c,w,Track([Cue(silent,0.,None)]))
        now=x['start']+.16
        def difference(shot):
            return ImageChops.difference(moving.frame(shot,now,now),still.frame(shot,now,now))
        delta=difference(q)
        patch=delta.getbbox()
        self.assertIsNotNone(patch)
        self.assertLess(patch[2],p['width']*.46)
        self.assertLess(patch[3]-patch[1],23)
        reverse=deepcopy(q)
        ca=Camera.at(p['width'],p['height'],q['camera'],now)
        active=reverse['actors'][0]
        active['heading']=wrap(viewer(ca,active['path'][0]['at'])+180.)
        self.assertIsNone(difference(reverse).getbbox())

    @skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg tools')
    def test_external_non_voice_pcm_envelope_trim_and_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)/'night_walk';init(ep);author(ep);create(ep,'npc.json',apply=True)
            p,c,w,t=load(ep)
            # A local non-speech sinusoid proves gating without fabricating a recording.
            rate=8000
            sig=np.zeros(4*rate)
            for start,stop in ((.40,.74),(1.22,1.54)):
                a,b=round(start*rate),round(stop*rate)
                sig[a:b]=np.sin(2*np.pi*438*np.arange(b-a)/rate)*.32
            audio=ep/'audio'/'proof.wav'
            with wave.open(str(audio),'wb') as out:
                out.setparams((1,2,rate,0,'NONE','not compressed'))
                out.writeframes((sig*32767).astype('<i2').tobytes())
            t['audio']=[dict(file='audio/proof.wav',role='vo',start=3.42,trim=.22,duration=2.4,gain=-12.)]
            q=deepcopy(DIALOGUE)
            q['lines'][1].update(source='external_vo',audio_cue=0,
                                  visemes=[dict(t=0,shape='open'),dict(t=.42,shape='open'),
                                           dict(t=1.07,shape='round')])
            write(ep/'dialogue.json',q);write(ep/'treatment.json',t)
            rec=prepare(ep,p,c,w,t)
            # Absolute episode 3.10 + .67 maps to local source .57; .95 maps to .85 (silent).
            self.assertGreater(rec.sample('jawab','bu_ranti',.67)[0],.49)
            self.assertEqual(rec.sample('jawab','bu_ranti',.95),REST)
            self.assertGreater(rec.sample('jawab','bu_ranti',1.43)[0],.42)
            self.assertEqual(rec.sample('jawab','raka',1.43),REST)
            t['audio'][0]['role']='fx'
            with self.assertRaisesRegex(ValueError,'role vo'):verify(q,p,c,t)
            t['audio'][0]['role']='vo'
            with wave.open(str(audio),'wb') as tiny:
                tiny.setparams((1,2,rate,0,'NONE','not compressed'))
                tiny.writeframes(np.zeros(rate//2,dtype='<i2').tobytes())
            with self.assertRaisesRegex(ValueError,'shorter'):
                prepare(ep,p,c,w,t)

    def test_dialogue_sidecar_invalidates_previous_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)/'fresh';init(ep);author(ep)
            a=source_hash(ep)
            updated=deepcopy(DIALOGUE);updated['lines'][0]['visemes'][1]['t']=.09
            write(ep/'dialogue.json',updated)
            self.assertNotEqual(source_hash(ep),a)

class NPCTests(TestCase):
    def test_generate_unrelated_new_role_at_deliberate_scale_no_identity_guess(self):
        q=deepcopy(BLUEPRINT)
        q['people'][0].update(id='sani_baru',name='Sani',role='Menjual benang di halaman.',stage='dewasa',
                              build_value=1.03,height=1.78,outfit='jaga_warung',hair='scarf',
                              colors={'scarf_color':'#8c7672','skin':'#9b684f'})
        a,note=compile_blueprints(q)
        self.assertEqual(a[0]['id'],'sani_baru')
        self.assertEqual((a[0]['height'],a[0]['build'],a[0]['skin']),(1.78,1.03,'#9b684f'))
        self.assertEqual(a[0]['scarf_color'],'#8c7672')
        self.assertEqual(note[0]['role'],'Menjual benang di halaman.')
        self.assertEqual(a,compile_blueprints(q)[0])
        q['people'][0]['stage']='remaja';q['people'][0]['height']=2.03
        with self.assertRaisesRegex(ValueError,'illustrated rig stage'):compile_blueprints(q)

    def test_read_only_draft_and_apply_never_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)/'fresh';init(ep);author(ep)
            original=(ep/'cast.json').read_bytes()
            img=create(ep,'npc.json')
            self.assertTrue(img.is_file())
            self.assertTrue((ep/'build/npc/turnarounds/iwan.jpg').is_file())
            self.assertEqual(original,(ep/'cast.json').read_bytes())
            create(ep,'npc.json',apply=True)
            after=(ep/'cast.json').read_bytes()
            self.assertNotEqual(original,after)
            with self.assertRaisesRegex(ValueError,'never replaces'):
                create(ep,'npc.json',apply=True)
            self.assertEqual(after,(ep/'cast.json').read_bytes())
