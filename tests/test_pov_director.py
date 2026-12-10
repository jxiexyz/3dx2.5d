from copy import deepcopy
import math
from unittest import TestCase
from unittest.mock import patch
from PIL import ImageChops
from examples.pov_story import setup
from kampung.camera import Camera
from kampung import director,pov
from kampung.model import validate
from kampung.render import Renderer
from kampung.world import World
from kampung.zoom import view

P=dict(width=450,height=800,fps=30,palette='rimba_night',captions='burn')

def data():
    cast,w,s=setup()
    return {a['id']:a for a in cast},w,s

class POVEyeAndHands(TestCase):
    def test_observer_position_eye_and_audited_side_match_real_scene(self):
        cast,source,s=data();w=World(source)
        for a in s[1:3]:pov.verify(a,w,cast,30)
        validate('treatment',dict(shots=s))
        eyes=[view(1080,1920,shot,1.,w,cast).eye for shot in s[1:3]]
        self.assertEqual(*eyes)
        self.assertTrue(1.4<eyes[0][1]<1.7)
        self.assertEqual(pov.hands(s[1],view(1080,1920,s[1],1.,w,cast),1.,w)[0].side,'left')
        self.assertEqual(pov.hands(s[2],view(1080,1920,s[2],1.,w,cast),1.,w)[0].side,'right')
        original=deepcopy(s[1]);original['camera'][0]['eye']=[-7.,4.,2.]
        self.assertEqual(eyes[0],view(1080,1920,original,1.,w,cast).eye)
        review,meta=pov.audit(P,cast,{source['id']:source},dict(shots=s))
        self.assertEqual(review,[])
        self.assertEqual(meta[1]['items'][0]['beam_receiver'],'rumah_bilik')

    def test_phone_text_controls_real_pixels_without_reframing(self):
        cast,w,s=data();q=s[1]
        r=Renderer(P,cast,{w['id']:w})
        b=deepcopy(w);b['handheld'][0]['screen']['body']=['Besok sore.','Tunggu di sini.']
        new=Renderer(P,cast,{w['id']:b})
        delta=ImageChops.difference(r.frame(q,1.15,3.42),new.frame(q,1.15,3.42))
        x0,y0,x1,y1=delta.getbbox()
        self.assertTrue(120<x0<x1<265 and 330<y0<y1<570)
        self.assertEqual(r.frame(q,.02,2.29).tobytes(),new.frame(q,.02,2.29).tobytes())

    def test_real_flashlight_patch_local_and_tracks_projected_wall(self):
        cast,w,s=data();q=s[2];r=Renderer(P,cast,{w['id']:w})
        v=r.frame(q,1.25,5.1)
        with patch('kampung.pov.lights',return_value=[]):
            off=r.frame(q,1.25,5.1)
        delta=ImageChops.difference(v,off)
        region=delta.getbbox()
        self.assertIsNotNone(region)
        x0,y0,x1,y1=region
        self.assertLess(x1-x0,360)
        self.assertLess(y1-y0,450)
        graph=World(w);c=view(450,800,q,1.25,graph,cast)
        _,point=pov.wall_point(graph,q['pov']['hands'][0]['beam'])
        x,y=c.point(point)
        self.assertTrue(x0<=x<=x1 and y0<=y<=y1)

    def test_custom_authored_hand_object_and_no_output_before_shown(self):
        cast,w,s=data();q=deepcopy(s[1]);stock=q['pov']['hands'][0]
        stock.update(item='kertas_saku')
        graph=World(w);pov.verify(q,graph,cast,30)
        r=Renderer(P,cast,{w['id']:w})
        rect=r.frame(q,1.28,1.28)
        q['pov']['hands']=[]
        empty=r.frame(q,1.28,1.28)
        self.assertIsNotNone(ImageChops.difference(rect,empty).getbbox())

    def test_bad_observer_gaze_item_binding_and_wall_are_rejected(self):
        cast,w,s=data();stage=World(w)
        q=deepcopy(s[1]);q['camera'][0]['look']=[.16,1.55,6.]
        with self.assertRaisesRegex(ValueError,'behind'):pov.verify(q,stage,cast,30)
        q=deepcopy(s[1]);q['pov']['hands'][0]['item']='unknown'
        with self.assertRaisesRegex(ValueError,'missing portable'):pov.verify(q,stage,cast,30)
        q=deepcopy(s[2]);q['pov']['hands'][0]['beam']['at']=[0.,1.2]
        with self.assertRaisesRegex(ValueError,'opening'):pov.verify(q,stage,cast,30)
        q=deepcopy(s[1]);q['pov']['hands']+=deepcopy(q['pov']['hands'])
        with self.assertRaisesRegex(ValueError,'each physical hand'):pov.verify(q,stage,cast,30)

    def test_caption_overlap_and_handoff_checks_report_actual_condition(self):
        cast,w,s=data()
        s[1]['pov']['hands'][0]['screen'][1]=.72
        s[1]['captions']=[dict(start=.4,end=2.6,text='A note to review.')]
        rc,_=pov.audit(P,cast,{w['id']:w},dict(shots=s))
        self.assertIn('POV_PHONE_CAPTION',{i['code'] for i in rc})
        rc,_=pov.audit(P,cast,{w['id']:w},dict(shots=[s[1]]))
        self.assertTrue({'POV_CONTEXT','POV_RETURN'}.issubset({i['code'] for i in rc}))

class ActualDirection(TestCase):
    def test_story_controls_real_angle_and_movement_and_manual_unchanged(self):
        c,w,s=data();stage=World(w)
        q=deepcopy(s[-1]);director.verify(q,stage,c,30,0)
        x0=view(1080,1920,q,0,stage,c).eye
        x1=view(1080,1920,q,q['duration'],stage,c).eye
        self.assertGreater(math.dist(x0,x1),.12)
        a=deepcopy(q);a['direction']['angle']='low'
        b=deepcopy(q);b['direction']['angle']='high'
        self.assertGreater(view(1080,1920,b,1.,stage,c).eye[1]-view(1080,1920,a,1.,stage,c).eye[1],1.)
        no=deepcopy(a);no.pop('direction')
        self.assertEqual(Camera.at(1080,1920,no['camera'],1.),view(1080,1920,no,1.,stage,c))

    def test_dolly_zoom_keeps_subject_scale_but_changes_different_depth(self):
        c,w,s=data();stage=World(w);q=s[-1]
        q['direction'].update(movement='dolly_zoom',amount=.29)
        validate('treatment',dict(shots=[q]))
        a=view(1080,1920,q,0,stage,c);z=view(1080,1920,q,q['duration'],stage,c)
        self.assertGreater(math.dist(a.eye,z.eye),.30)
        self.assertAlmostEqual(a.pixels(a.look),z.pixels(z.look))
        spatial=(a.look[0]-.46,a.look[1],a.look[2]-.63)
        self.assertGreater(math.dist(a.point(spatial),z.point(spatial)),3.)

    def test_two_shot_two_distinct_staged_ids_and_actual_framing(self):
        c,w,s=data();q=s[-1];stage=World(w)
        other=deepcopy(c['raka']);other['id']='dion';c['dion']=other
        q['actors'].append(dict(id='dion',path=[dict(t=0.,at=[-.86,8.12])],
                                heading=15,acting=[dict(t=0.,act='idle',face='front')]))
        q['direction'].update(angle='eye',size='two_shot',secondary='dion')
        director.verify(q,stage,c,30,0)
        cam=view(1080,1920,q,0,stage,c)
        for a in q['actors']:
            x,z=a['path'][0]['at'];xx,yy=cam.point((x,1.24,z));self.assertTrue(.10*1080<xx<.90*1080)
        q['direction']['secondary']='raka'
        with self.assertRaisesRegex(ValueError,'distinct'):director.verify(q,stage,c,30,0)

    def test_emotion_adjusts_move_defaults_but_does_not_force_movement(self):
        _,_,s=data();q=s[-1]['direction']
        q.pop('range');q.pop('amount')
        self.assertNotEqual(director.timing(dict(q,emotion='calm'),3.),
                            director.timing(dict(q,emotion='surprise'),3.))
        self.assertEqual(director.timing(dict(q,amount=.22,range=[.3,2.]),3.),(.3,2.,.22))


    def test_over_shoulder_uses_a_different_actual_observer(self):
        c,w,s=data();q=s[-1];stage=World(w)
        other=deepcopy(c['raka']);other['id']='dion';c['dion']=other
        q['actors'].append(dict(id='dion',path=[dict(t=0.,at=[.96,6.46])],
                                heading=-17,acting=[dict(t=0.,act='idle',face='rear')]))
        q['direction'].update(angle='over_shoulder',observer='dion',side='right')
        director.verify(q,stage,c,30,0)
        view0=view(1080,1920,q,0,stage,c)
        self.assertLess(view0.eye[2],6.46)
        self.assertGreater(view0.eye[0],.96)
        target=view0.point(view0.look)
        self.assertAlmostEqual(target[0],540.)
        q['direction']['observer']='raka'
        with self.assertRaisesRegex(ValueError,'over_shoulder'):director.verify(q,stage,c,30,0)
