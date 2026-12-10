from copy import deepcopy
from unittest import TestCase
from examples.zoom_story import setup
from kampung.camera import Camera
from kampung.model import validate
from kampung.render import Renderer
from kampung.world import World
from kampung.zoom import audit,lens_at,verify,view
from kampung.composition import anchor

P={'width':1080,'height':1920,'fps':30,'palette':'rimba_day','captions':'off'}

def demo():
    people,src,s=setup()
    return {a['id']:a for a in people},World(src),s

def props():
    slab=dict(id='detail',kind='authored',at=[.14,6.82],
         parts=[dict(id='warna',kind='box',color='#bf7b4a',
            points=[[-.19,.88,-.09],[.19,1.18,.09]],anchor=[0,1.03,0.])])
    data=dict(id='kebun',extent=38,objects=[slab])
    s=dict(id='detail',world='kebun',name='Detail tanda',type='insert',duration=4.1,
        beat='Perlihatkan detail warna pada benda di kebun.',assets=[],actors=[],
        camera=[dict(t=0.,eye=[0,1.41,3.4],look=[.14,1.13,6.82],lens=.45,anchor=.43)],
        zoom=dict(start=.55,end=3.57,to_lens=2.48,screen=[.61,.38],
                  target=dict(kind='prop',id='detail',part='warna')))
    s.pop('assets')
    return data,s

class OpticalZoomTests(TestCase):
    def test_legacy_camera_resolution_identical_even_without_world_source(self):
        c,w,s=demo()
        q={k:v for k,v in s.items() if k!='zoom'}
        self.assertEqual(Camera.at(720,1280,q['camera'],1.3),view(720,1280,q,1.3,w,c))

    def test_actual_fixed_eyepoint_continuous_framing_and_endpoint_holds(self):
        cast,world,shot=demo()
        verify(shot,world,cast,30,0.)
        validate('treatment',dict(shots=[shot],audio=[]))
        times=[i/30 for i in range(268)]
        cameras=[view(1080,1920,shot,t,world,cast,t) for t in times]
        self.assertEqual({a.eye for a in cameras}, {tuple(shot['camera'][0]['eye'])})
        self.assertTrue(all(a.lens<=b.lens for a,b in zip(cameras,cameras[1:])))
        self.assertEqual(lens_at(shot,0),lens_at(shot,1.28))
        self.assertEqual(lens_at(shot,7.08),lens_at(shot,8.6))
        self.assertLess(lens_at(shot,1.29)-lens_at(shot,1.28),1e-6)
        self.assertLess(lens_at(shot,7.08)-lens_at(shot,7.07),1e-6)
        for a in cameras:
            self.assertAlmostEqual(a.point(a.look)[0],540)
            self.assertAlmostEqual(a.point(a.look)[1],.380*1920)
        warns,report=audit(shot,world,cast,P,0)
        self.assertEqual(warns,[])
        self.assertTrue(7.5<report['ratio']<8.)
        first,last=report['samples'][0],report['samples'][-1]
        self.assertTrue(7.5<last['bounds_height_px']/first['bounds_height_px']<8.)
        self.assertTrue(all(q['safe_bounds'] for q in report['samples']))

    def test_real_authored_part_renders_bigger_without_a_bitmap_resize(self):
        src,s=props();w=World(src)
        verify(s,w,{},30,0)
        for t in (.0,1.6,3.95):
            c=view(360,640,s,t,w,{},t)
            q=c.point(anchor(w,w.objects['detail'],'warna',t))
            self.assertAlmostEqual(q[0],.61*360)
            self.assertAlmostEqual(q[1],.38*640)
        r=Renderer(P,{},{src['id']:src})
        def span(t):
            p=r.frame(s,t,t,(360,640)).load()
            match=[(i,j) for i in range(360) for j in range(640)
                   if p[i,j][0]>153 and p[i,j][0]>p[i,j][1]+52 and p[i,j][1]>p[i,j][2]+25]
            return max(y for x,y in match)-min(y for x,y in match)
        self.assertTrue(4.4<span(3.9)/span(0)<6.65)

    def test_prop_turn_uses_episode_absolute_time_at_distinct_shot_clock(self):
        src,s=props()
        shape=src['objects'][0]['parts'][0]
        shape.update(anchor=[.16,.96,0.],pivot=[0.,1.10,0.],axis='z',
                     turn=[dict(t=0.,deg=0.),dict(t=5.1,deg=0.),dict(t=6.2,deg=80.,ease='smooth')])
        w=World(src)
        a=view(1080,1920,s,.45,w,{},5.45)
        b=view(1080,1920,s,.45,w,{},.45)
        self.assertNotEqual(a.look,b.look)
        self.assertEqual(a.look,anchor(w,w.objects['detail'],'warna',5.45))

    def test_invalid_ratio_target_part_timing_and_moving_tripod_rejected(self):
        c,w,s=demo()
        for value,msg in [(4.4,'ratio'),(.385,'ratio')]:
            a=deepcopy(s);a['zoom']['to_lens']=value
            with self.assertRaisesRegex(ValueError,msg):verify(a,w,c,30,0)
        a=deepcopy(s);a['zoom']['end']=10.
        with self.assertRaisesRegex(ValueError,'within the exported shot'):verify(a,w,c,30,0)
        a=deepcopy(s);a['zoom']['target']['id']='missing'
        with self.assertRaisesRegex(ValueError,'not staged'):verify(a,w,c,30,0)
        a=deepcopy(s);a['camera']+=dict(a['camera'][0],t=1.0),
        with self.assertRaisesRegex(ValueError,'locked camera'):verify(a,w,c,30,0)
        a=deepcopy(s);a['actors'][0]['path'][0]['at']=[.16,2.]
        with self.assertRaisesRegex(ValueError,'behind'):verify(a,w,c,30,0)
        src,s=props();s['zoom']['target']['part']='not_here'
        with self.assertRaisesRegex(ValueError,'part is not present'):verify(s,World(src),{},30,0)

    def test_close_extreme_side_marks_clip_and_abrupt_path_warns(self):
        c,w,s=demo()
        a=deepcopy(s);a['zoom']['screen']=[.16,.42]
        issues,_=audit(a,w,c,P,0.)
        self.assertIn('ZOOM_TARGET_CLIP',{k for k,_ in issues})
        a=deepcopy(s)
        a['actors'][0]['path'].append(dict(t=4.0,at=[1.48,8.01],ease='hold'))
        issues,_=audit(a,w,c,P,0.)
        self.assertIn('ZOOM_TARGET_JERK',{k for k,_ in issues})

    def test_approximate_solid_wall_diagnostic_uses_actual_door_state(self):
        w,s=props()
        c,part,example=demo()
        house=deepcopy(next(o for o in part.objects.values() if o['kind']=='bilik_house'))
        house['bilik']['door']='closed'
        w['objects'].append(house);w['objects'][0]['at']=[0.,12.14]
        s['camera'][0].update(eye=[0,1.08,4.3],look=[0,1.36,12.14])
        wd=World(w);verify(s,wd,{},30,0)
        notes,_=audit(s,wd,{},P,0.)
        self.assertIn('ZOOM_SOLID_OCCLUSION',{code for code,_ in notes})
        house['bilik']['door']='open'
        notes,_=audit(s,World(w),{},P,0.)
        self.assertNotIn('ZOOM_SOLID_OCCLUSION',{code for code,_ in notes})
