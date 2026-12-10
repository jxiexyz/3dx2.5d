"""Editable optional sound design through normal CLI and real AAC mix output."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import shutil
import wave

import numpy as np
from examples import horror_sound
from kampung import cli, screenplay, sound_direction
from kampung.model import load, write
from kampung.render import mix_external, run
from kampung.style import json_read


class Direction(unittest.TestCase):
    def folder(self):
        td=TemporaryDirectory()
        self.addCleanup(td.cleanup)
        return Path(td.name)

    def episode(self,*args):
        p=self.folder()/'episode'
        cli.init(p,cinematic=True)
        horror_sound.author(p,*args)
        return p

    def cmd(self,ep,*args):
        buf=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep),contextlib.redirect_stdout(buf),contextlib.redirect_stderr(buf):
            rc=cli.main([args[0],'--episode','check',*args[1:]])
        return rc,buf.getvalue()

    def mutate(self,ep,name,fn):
        p=ep/(name+'.json')
        q=json_read(p)
        fn(q)
        write(p,q)

    def report(self,ep):
        p,w=self.cmd(ep,'plan')
        self.assertEqual(p,0,w)
        p,w=self.cmd(ep,'review')
        self.assertEqual(p,0,w)
        return json.loads(w)['sound_direction']

    def test_bound_reveal_uses_existing_proof_and_no_quota_for_quiet(self):
        e=self.episode()
        r=self.report(e)
        hit,=r['stingers']
        self.assertEqual(hit['reveal_shot'],'penjaga')
        self.assertEqual(hit['reveal_frame'],217)
        self.assertEqual(hit['reveal_sample'],347200)
        self.assertLess(hit['pcm_onset_samples'],192)
        self.assertIn(0,r['eligible'])
        self.assertNotIn(3,r['eligible'])  # Preserve the primary hit on the frame.
        self.assertNotIn(1,r['eligible'])  # Keep the actual wood clue, not just the effect.
        e=self.episode(True)
        r=self.report(e)
        self.assertEqual(r['stingers'],[])
        self.assertTrue(r['windows'])

    def test_cli_rejects_early_and_duplicate_impact_preroll(self):
        early=self.episode(False,True)
        rc,log=self.cmd(early,'plan')
        self.assertEqual(rc,2)
        self.assertIn('hit must start on reveal frame',log)
        e=self.episode()
        self.mutate(e,'treatment',lambda t:t['audio'].append(dict(t['audio'][3],start=6.94)))
        rc,log=self.cmd(e,'plan')
        self.assertEqual(rc,2)
        self.assertIn('duplicate preroll',log)

    def test_stinger_cannot_hide_a_slower_embedded_onset(self):
        e=self.episode()
        f=e/'audio/benturan-pendek.wav'
        with wave.open(str(f),'rb') as h:
            a=h.getparams()
            raw=h.readframes(h.getnframes())
        with wave.open(str(f),'wb') as h:
            h.setparams(a);h.writeframes(b'\0'*(2*1800)+raw)
        rc,log=self.cmd(e,'plan')
        self.assertEqual(rc,2)
        self.assertIn('transient begins within 4 ms',log)

    def test_stinger_does_not_occupy_dialogue_or_narrator_cue_attack(self):
        e=self.episode()
        proj,cast,w,t=load(e)
        s=screenplay.optional(e)
        b=screenplay.bind(s,proj,cast,w,t,None)
        f=b[2]['bayang_pasangan']['frame']
        b[3].append(dict(first_frame=f,end_frame_exclusive=f+15,playback='timing_only'))
        with self.assertRaisesRegex(ValueError,'overlaps a performed dialogue/narration'):
            sound_direction.compile(e,proj,t,b)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_aac_has_no_prior_transient_at_threshold_and_beat_matches(self):
        e=self.episode()
        p,ca,w,t=load(e)
        s=screenplay.bind(screenplay.optional(e),p,ca,w,t,None)
        mix=sound_direction.compile(e,p,t,s)
        n=s[-1]
        dst=self.mix(e,t,n,mix)
        values=self.decode(dst)
        a=mix['stingers'][0]['reveal_sample']
        peaks=np.max(np.abs(values),axis=1)
        self.assertLess(np.max(peaks[a-2880:a]),.022)
        first=np.flatnonzero(peaks[a-240:a+1800]>.038)[0]+a-240
        self.assertGreaterEqual(first,a)
        self.assertLess(first-a,480)
        self.assertGreater(np.max(peaks[a:a+3000]),.11)
        self.assertLess(sound_direction.export_peak(dst)['decoded_sample_peak_dBFS'],-3.)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_real_mix_ducks_only_bed_during_registered_import_and_places_fx(self):
        e=self.folder()
        a=e/'audio';a.mkdir()
        # Test tones prove level/routing. This is not speech generation.
        from math import sin,tau
        horror_sound._save(a/'bed.wav',3.,lambda t:.12*sin(tau*440*t))
        horror_sound._save(a/'take.wav',1.,lambda t:.12*sin(tau*770*t))
        horror_sound._save(a/'tap.wav',.3,lambda t:.10*sin(tau*510*t))
        t=dict(shots=[dict(id='scene',duration=3.)],
          audio=[dict(role='ambience',file='audio/bed.wav',gain=0.,start=0.,duration=3.),
                 dict(role='vo',file='audio/take.wav',gain=0.,start=1.,duration=1.),
                 dict(role='fx',file='audio/tap.wav',gain=0.,start=.35,duration=.3)],
          sound_direction=dict(intent='Keep the test take clear',voice_duck_db=8.,cues=[
              dict(id='tap',audio=2,function='foley',intent='Place incidental sound to the right.',pan=.85)]))
        config=sound_direction.compile(e,{'fps':30},t)
        dst=self.mix(e,t,3.,config)
        sound=self.decode(dst)
        t['sound_direction']['voice_duck_db']=0.
        base=self.decode(self.mix(e,t,3.,sound_direction.compile(e,{'fps':30},t)))
        def energy(data,a,b,hz,i=0):
            x=data[round(a*48000):round(b*48000),i]
            at=np.arange(len(x))/48000
            return abs(np.dot(x,np.exp(-2j*np.pi*hz*at)))/len(x)
        self.assertLess(energy(sound,1.3,1.7,440),.50*energy(base,1.3,1.7,440))
        self.assertAlmostEqual(energy(sound,1.3,1.7,770),energy(base,1.3,1.7,770),delta=.004)
        self.assertGreater(energy(sound,.40,.60,510,1),1.8*energy(sound,.40,.60,510,0))
        self.assertAlmostEqual(energy(sound,2.56,2.83,440),energy(base,2.56,2.83,440),delta=.005)

    @staticmethod
    def mix(e,t,n,s):
        video=e/'test.video.mp4';target=e/'test.mp4'
        if not video.is_file():
            run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=size=80x144:rate=30:duration={n}',
                 '-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-an',str(video)])
        mix_external(e,video,target,t['audio'],n,sound_plan=s)
        return target

    @staticmethod
    def decode(p):
        import subprocess
        raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a:0',
                                     '-ar','48000','-ac','2','-f','f32le','-'])
        return np.frombuffer(raw,dtype='<f4').reshape(-1,2)
