import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import numpy as np
from PIL import Image

from examples.demo import AUDIO, CAST, WORLD, S, cam
from kampung.camera import Camera
from kampung.captions import fmt,measure_lines,srt
from kampung.cli import main,init,file_hash
from kampung.model import load,plan,compiled,private_file,write
from kampung.motion import sample,distance
from kampung.render import Renderer
from kampung.review import issues
from kampung.style import ROOT,json_read
from kampung.world import World

class CameraMotionTests(unittest.TestCase):
    def test_matched_look_anchor(self):
        eye,look=[1.3,1.5,0.2],[.2,.75,14.0]
        c=Camera.at(1080,1920,[cam(0,eye,look,.65,.46)],0)
        x,y=c.point(look)
        self.assertAlmostEqual(x,540)
        self.assertAlmostEqual(y,1920*.46)
    def test_scale_falls_and_lateral_parallax_by_depth(self):
        a=Camera.at(1080,1920,[cam(0,[0,1.5,0],[0,1.5,10])],0)
        b=Camera.at(1080,1920,[cam(0,[1,1.5,0],[1,1.5,10])],0)
        near=(.5,0,4);far=(.5,0,18)
        self.assertGreater(a.pixels(near),a.pixels(far)*4)
        self.assertGreater(abs(a.point(near)[0]-b.point(near)[0]),abs(a.point(far)[0]-b.point(far)[0])*4)
    def test_near_plane_clips_instead_of_mirroring(self):
        c=Camera.at(360,640,[cam(0,[0,1.5,0],[0,1,9])],0)
        self.assertIsNone(c.point((0,0,-.5)))
        self.assertEqual(len(c.polygon([(-1,0,-.1),(1,0,-.1),(1,0,2),(-1,0,2)])),4)
        self.assertEqual(c.polygon([(-1,0,-.7),(1,0,-.6),(1,0,-.8),(-1,0,-.65)]),[])
    def test_distance_on_reversal(self):
        k=[{'t':0,'at':[0,0]},{'t':1,'at':[1,0]},{'t':2,'at':[0,0]}]
        self.assertAlmostEqual(distance(k,1.5),1.5)
        self.assertAlmostEqual(distance(k,3),2)
    def test_camera_eases_without_jitter(self):
        k=[cam(0,[-2,1.6,0],[0,1.,12]),cam(2,[2,1.6,0],[0,1.,12],ease='smooth')]
        x=[sample(k,t*.01,'eye')[0] for t in range(201)]
        self.assertEqual(x,sorted(x))
        self.assertLess(x[1]-x[0],.001)

class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.p=json_read(ROOT/'configs/campaign.json')
        self.cast={c['id']:c for c in CAST}
        self.worlds={w['id']:w for w in WORLD}
    def test_demo_review_has_no_measured_warnings(self):
        self.assertEqual(issues(self.p,self.cast,self.worlds,{'shots':S}),[])
    def test_house_collision_review(self):
        s=copy.deepcopy(S[0]);world=WORLD[0]
        item=[o for o in world['objects'] if o['kind']=='house'][0]
        x,z=item['at']
        s['camera']=[cam(0,[x,2,z],[x,1.,z+8])]
        result=issues(self.p,self.cast,self.worlds,{'shots':[s]})
        self.assertIn('CAMERA_INSIDE_HOUSE',[x['code'] for x in result])
    def test_bell_is_heard_before_bayu_turns(self):
        reverse=S[2]
        turn=next(b['t'] for a in reverse['actors'] if a['id']=='bayu' for b in a['acting'] if b['act']=='look')
        turn+=sum(s['duration'] for s in S[:2])
        first_bell=next(a['start'] for a in AUDIO if a['role']=='fx')
        self.assertGreater(turn-first_bell,.10)
        self.assertLess(turn-first_bell,.50)

    def test_world_support_and_bell_event_clock(self):
        w=World(WORLD[0])
        self.assertGreater(w.path_support([.42,14.20]),.03)
        self.assertEqual(w.path_support([4,14.2]),0)
        b=w.objects['bell']
        self.assertEqual(w.bell_tip(b,0),w.bell_tip(b,8.0))
        self.assertNotEqual(w.bell_tip(b,9.75),w.bell_tip(b,10.08))
    def test_actors_cannot_teleport_without_review(self):
        t=copy.deepcopy(S[:2]); t[1]['actors'][0]['path'][0]['at'][0]+=2.
        self.assertIn('ACTOR_JUMP',[r['code'] for r in issues(self.p,self.cast,self.worlds,{'shots':t})])
    def test_render_distinct_illustrated_actor_views(self):
        s=copy.deepcopy(S[2]); p=Renderer(self.p,self.cast,self.worlds)
        s['actors']=s['actors'][1:]
        s['actors'][0]['acting']=s['actors'][0]['acting'][:1]
        s['captions']=[]
        outputs=[]
        for view in ('front','rear','right'):
            s['actors'][0]['acting'][0]['face']=view
            outputs.append(np.array(p.frame(s,.95,7.8,(270,480))))
        self.assertFalse(np.array_equal(outputs[0],outputs[1]))
        self.assertFalse(np.array_equal(outputs[1],outputs[2]))
        self.assertTrue(np.array_equal(outputs[0][:95],outputs[2][:95]))
    def test_scene_is_deterministic_with_live_layers(self):
        p=Renderer(self.p,self.cast,self.worlds); s=S[0]
        a=p.frame(s,1.0,1.0,(180,320)).tobytes()
        b=p.frame(s,2.0,2.0,(180,320)).tobytes()
        self.assertNotEqual(a,b)
        self.assertEqual(a,p.frame(s,1.0,1.0,(180,320)).tobytes())

class ProjectInputTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.ep=self.root/'versioned'
        init(self.ep)
    def tearDown(self):self.tmp.cleanup()
    def test_plan_and_source_fingerprint(self):
        a=plan(self.ep);expected=compiled(self.ep)
        self.assertEqual(a,expected);self.assertEqual(a['frames'],60)
        with (self.ep/'story.md').open('a') as f:f.write('Revision')
        with self.assertRaisesRegex(ValueError,'stale plan'):compiled(self.ep)
    def test_reject_landscape(self):
        raw=json_read(self.ep/'project.json');raw.update(width=1920,height=1080)
        write(self.ep/'project.json',raw)
        with self.assertRaisesRegex(ValueError,'project.width'):load(self.ep)
    def test_reject_unmatched_timed_caption(self):
        raw=json_read(self.ep/'treatment.json')
        raw['shots'][0]['captions']=[{'start':.1,'end':1.9,'text':'Di mana?',
          'words':[{'t':.1,'text':'Bukan'},{'t':.6,'text':'ini'}]}]
        write(self.ep/'treatment.json',raw)
        with self.assertRaisesRegex(ValueError,'exact clean caption'):load(self.ep)
    def test_private_audio_not_a_symlink(self):
        audio=self.ep/'audio'
        (self.root/'elsewhere.wav').write_bytes(b'Dummy')
        (audio/'x.wav').symlink_to(self.root/'elsewhere.wav')
        with self.assertRaisesRegex(ValueError,'symlink'):private_file(self.ep,'audio/x.wav')
    def test_audio_input_bytes_change_the_plan(self):
        audio=self.ep/'audio'/'voice.wav';audio.write_bytes(b'first')
        data=json_read(self.ep/'treatment.json')
        data['audio']=[dict(file='audio/voice.wav',role='vo',start=0)]
        write(self.ep/'treatment.json',data)
        plan(self.ep);audio.write_bytes(b'new ending')
        with self.assertRaisesRegex(ValueError,'stale plan'):compiled(self.ep)
    def test_approval_gate(self):
        plan(self.ep)
        with mock.patch('kampung.cli.episode',return_value=self.ep):
            with mock.patch('kampung.cli.render_video') as render:
                self.assertEqual(main(['render','--episode','v']),2)
                render.assert_not_called()
    def test_srt_is_clean_with_explicit_planned_offset(self):
        r=dict(timeline=[dict(start=2.0,end=4.0)])
        srt(self.ep/'a.srt',r,[dict(captions=[dict(start=.15,end=1.82,text='Lihat pematang itu.',speaker='X')])])
        s=(self.ep/'a.srt').read_text()
        self.assertIn('00:00:02,150 --> 00:00:03,820',s)
        self.assertNotIn('X',s)
        self.assertIn('Lihat pematang itu.',s)
