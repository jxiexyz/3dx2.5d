import math
import os
from copy import deepcopy
from unittest import TestCase,skipUnless

from PIL import ImageChops,ImageStat
from kampung import character_art, character_v3 as v3, model, npc
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World
from kampung.zoom import view
from examples.demo import person,pos,behaviour
from examples.character_studio import orbit
from examples.dialogue_story import BLUEPRINT

def study(name='ika'):
    row=dict(id=name,name=name.title(),height=1.61 if name=='ika' else 1.69,build=.95,skin='#e8b89a',
          shirt='#8daab5' if name=='ika' else '#bfa188',bottom='#47505f',hair='long' if name=='ika' else 'short_part',
          hair_color='#302a32',shoe='#51454a',garment='trousers',pattern='plain',rig='illustrated',
          illustration=dict(version='manhwa_v3',model=name))
    return row

def snapshot(wind=False):
    w=dict(id='spec',extent=32.,wind=0.,objects=[],atmosphere=dict(mist=.0,moon_strength=0.))
    if wind:w['weather']=dict(profile='wind',strength=.89,direction=86.,seed=915)
    return w

def setup(name,angle=0.,distance=2.0,activity='idle'):
    a=person(name,[pos(0,0.,6.)],behaviour(0.,activity,'front'));a.update(heading=0.,contact='terrain')
    shot=dict(id='spec',type='medium',world='spec',duration=2.,
              camera=[orbit(0.,0.,6.,1.55,angle,distance=distance,lens=.92,aim=1.39)],actors=[a])
    return shot,a


class ManhwaTests(TestCase):
    def test_bundled_art_has_original_cardinal_anchors_and_new_diagonals(self):
        d=v3.library()
        self.assertEqual(d['source_svg_sha256'],
             '86da2f061460a854f0bbd1f62f76b48566b1452677eb604500e2955c1706dbd3'.lower())
        for name in ('rana','ika'):
            h=d['models'][name]['head']
            self.assertEqual(set(h),{'front','qfront','side','qrear','rear'})
            self.assertIn('C',{q[0] for q in h['front']['hair']['curves']})
            self.assertNotEqual(h['front']['hair'],h['qfront']['hair'])
            self.assertNotEqual(h['rear']['hair'],h['qrear']['hair'])
            self.assertNotIn('eye0',h['qrear'])
        self.assertEqual(d['models']['rana']['head']['front']['iris0']['oval'][:2],[103.4,78])
        self.assertEqual(d['models']['ika']['head']['front']['hair_far']['fill'],'hair')
        self.assertIn('blush0',d['models']['ika']['head']['qfront'])

    def test_closed_contours_are_continuous_across_authored_angles_and_turn_wrap(self):
        for name in ('rana','ika'):
            a=study(name)
            def contour(angle):
                _,x,y,u=v3.head_options(a,dict(head_angle=angle))
                q=v3.shape_between(x['hair'],y['hair'],u)
                return [v for p,_ in q[0] for v in p]
            for yaw in (-180,-136,-90,-48,0,48,90,136,180):
                x=contour(yaw-.018);y=contour(yaw+.018)
                # Compare nearest points; the sampled outline vertex count
                # may differ at a precise authored key without changing its shape.
                def distance(a,b):return max(min(math.dist(q,r) for r in b) for q in a)
                self.assertLess(max(distance(x,y),distance(y,x)),11.7,(name,yaw))

    def test_hair_roots_pin_and_three_lanes_differ_repeatably(self):
        w=World(snapshot(True));a=study()
        s,p=setup('ika',60.)
        p['path']+=[pos(1.8,.48,7.12,'smooth')];p['acting'][0]['act']='walk'
        c=view(1080,1920,s,1.22,w,{'ika':a},2.72)
        m,_,_=character_art.joints(w,a,p,1.22,c)
        f=v3.hair_response(w,p,1.22,2.72,m,c,.2,a)
        self.assertEqual(f,v3.hair_response(w,p,1.22,2.72,m,c,.2,a))
        self.assertEqual(len(set(f)),3)
        self.assertEqual(v3.strand(72,60,f),(72,60))
        self.assertNotEqual(v3.strand(72,206,f),(72,206))
        self.assertNotEqual(v3.strand(72,206,f,True),v3.strand(72,206,f))
        self.assertNotEqual(f,v3.hair_response(w,p,1.22,3.91,m,c,.2,a))
        self.assertTrue(all(abs(x)<=18 and 0<=y<=6.5 for x,y in f))

    def test_modern_authoring_preserves_explicit_versions(self):
        d=deepcopy(BLUEPRINT)
        d['people'][0]['illustration']={'version':'organic_v2','frame':'broad'}
        d['people'][1]['hair']='long'
        a,_=npc.compile_blueprints(d,modern=True)
        self.assertEqual(a[0]['illustration']['version'],'organic_v2')
        self.assertEqual(a[1]['illustration'],dict(version='manhwa_v3',model='ika'))
        b,_=npc.compile_blueprints(d)
        self.assertNotIn('illustration',b[1])
        a[1]['hair']='tie'
        with self.assertRaises(ValueError):model.validate('cast',a)
        self.assertLess(v3.lod(14),v3.lod(40))
        self.assertLess(v3.lod(40),v3.lod(70))

    def test_real_skeleton_is_unchanged_for_walk_turn_and_run(self):
        w=World(snapshot())
        a=study()
        before=dict(a,illustration={'version':'organic_v2'})
        for mode in ('walk','run','turn'):
            s,p=setup('ika',33.)
            if mode!='turn':
                p['path']+=[pos(1.72,.49,7.42,'smooth')];p['acting'][0]['act']=mode
            else:p['acting']+=[dict(t=.15,act='turn',face='front',turn_seconds=1.20,turn_to=143.)]
            for tm in (.33,.61,1.04,1.37):
                c=view(1080,1920,s,tm,w,{'ika':a},tm)
                now,_,_=character_art.joints(w,a,p,tm,c)
                original,_,_=character_art.joints(w,before,p,tm,c)
                for k in ('feet','heel_y','hands','knees','elbows','hip','head','body_angle'):
                    self.assertEqual(now[k],original[k])

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL')=='1','requires Chromium WebGL2')
    def test_native_face_from_near_angle_has_one_silhouette_and_real_viseme(self):
        data=study('rana');world=snapshot();p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs',
                                               'width':450,'height':800,'palette':'rimba_day'}
        class Voice:
            def __init__(self):self.shape=(.83,.32,.18,.38)
            def sample(self,*_):return self.shape
        voice=Voice()
        with Renderer(p,{'rana':data},{'spec':world},voice) as r:
            s,_=setup('rana',48.)
            open_=r.frame(s,.61,.61,subtitles=False)
            s,_=setup('rana',47.94)
            left=r.frame(s,.61,.61,subtitles=False)
            s,_=setup('rana',48.06)
            right=r.frame(s,.61,.61,subtitles=False)
            voice.shape=(0.,0.,0.,0.)
            rest=r.frame(s,.61,.61,subtitles=False)
            self.assertLess(max(ImageStat.Stat(ImageChops.difference(left,right)).mean),2.45)
            r.speech=Voice()
            replay=r.frame(s,.61,.61,subtitles=False)
            self.assertEqual(replay.tobytes(),right.tobytes())
            self.assertGreater(max(ImageStat.Stat(ImageChops.difference(replay,rest)).sum),200.)
            self.assertIsNotNone(open_.getbbox())

    def test_all_human_motion_names_resolve_and_draw_with_same_joints(self):
        from types import SimpleNamespace
        from PIL import Image
        from kampung.design_review import rehearsal
        from kampung.poses import MOTIONS,BED,SEAT
        from kampung.style import palette
        human={'idle','walk','run','look','call','point','hold','turn'}|set(MOTIONS)
        self.assertEqual(len(human),24)
        p=palette('rimba_day');a=study('rana')
        old={**a,'illustration':{'version':'organic_v2'}}
        for move in sorted(human):
            name='sleep' if move in BED else 'seated' if move in SEAT else 'walk' if move=='run' else move
            w,s=rehearsal('ani','right',name,.48,a)
            actor=s['actors'][0]; actor['heading']=90.
            actor['acting'][0]['act']=move
            if move=='turn':actor['acting'][0].update(turn_seconds=1.,turn_to=-30.)
            if move=='run':
                actor['path']=[pos(0.,-.56,3.75),pos(2.5,1.25,3.75,'smooth')]
                actor['step_m']=.40
            W=World(w); t=.52
            c=view(270,480,s,t,W,{'rana':a},t)
            q=character_art.draw(SimpleNamespace(size=(270,480)),c,p,W,a,actor,t,layers=True)
            self.assertIsNotNone(q,move)
            orig=character_art.joints(W,old,actor,t,c)[0]
            self.assertEqual(q[2]['feet'],orig['feet'],move)
            self.assertEqual(q[2]['hands'],orig['hands'],move)
            self.assertTrue(any(ink.getchannel('A').getbbox() for ink,_,_ in q[1]),move)

    def test_ika_intermediate_hair_never_invents_coverage_across_neutral_eyes(self):
        import numpy as np
        for theta in (9.,17.,22.,31.,42.):
            d=v3.hair_distance(theta,np.array([111.,144.]),np.array([77.,77.]))
            self.assertTrue((d>1.).all(),(theta,d))
        # The same sampler still covers the real crown and loose ends.
        self.assertTrue((v3.hair_distance(22.,np.array([118.,78.]),np.array([44.,165.]))<0.).all())

    def test_cheek_pigment_and_voiced_lip_stay_inside_turning_skin(self):
        from PIL import Image
        from kampung.character_art import Tile
        import numpy as np

        from kampung.style import colour
        color=colour
        for name in ('rana','ika'):
            design=study(name)
            for yaw in (-107.,-90.,-48.,-33.,-22.,0.,22.,33.,48.,75.,90.,107.,136.):
                with self.subTest(model=name,yaw=yaw):
                    # Pure rendered face layer, excluding independent hair occlusion.
                    # Any mouth-generated alpha outside the neutral silhouette is
                    # a false outline, even when speaking through a hard profile.
                    def render(cue):
                        tile=Tile(Image.new('RGBA',(1080,1920)),[(0.,0.),(500.,500.)],2)
                        v3.portrait(tile,(265.,240.),(265.,365.),1440.,design,
                            dict(head_angle=yaw,perception=(.2,.2,.77,-.1)),.63,0.,color,(),cue,no_hair=True)
                        return tile.layer
                    opened=render((.96,.82,.03,.5))
                    closed=render((0.,0.,0.,0.))
                    a=np.asarray(opened.getchannel('A'))
                    b=np.asarray(closed.getchannel('A'))
                    self.assertFalse((a>b).any(),'viseme expands the silhouette')
                    if abs(yaw)<40.:
                        self.assertNotEqual(opened.tobytes(),closed.tobytes(),'speech lost')
                    # Stress the actual compositor with opaque paint larger
                    # than the entire crop to check both shape and border.
                    tile=Tile(Image.new('RGBA',(1080,1920)),[(0.,0.),(515.,510.)],2)
                    _,l,r,u=v3.head_options(design,dict(head_angle=yaw))
                    face=v3.shape_between(l.get('face'),r.get('face'),u)
                    transform=lambda x,y:(1.5*x,1.5*y)
                    v3.paint(tile,face,transform,'face',1.5,name,design,color)
                    alpha0=tile.layer.getchannel('A').tobytes()
                    if face:
                        mask=v3.cheek_surface(tile,face,transform,1.5)
                        v3.skin_paint(tile,mask,lambda p:p.draw.rectangle((0,0,*p.layer.size),fill=(255,0,0,255)))
                    self.assertEqual(alpha0,tile.layer.getchannel('A').tobytes())

    def test_ika_brow_has_true_close_detail_and_tracks_existing_expression(self):
        from PIL import Image
        from kampung.character_art import Tile
        from kampung.style import colour
        for yaw in (-90.,-48.,-22.,0.,22.,48.,90.):
            _,l,r,u=v3.head_options(study(),dict(head_angle=yaw))
            q=next(q for k in ('brow0','brow1') if (q:=v3.shape_between(l.get(k),r.get(k),u)) is not None)
            key='brow1' if yaw<0 else 'brow0'
            def ink(raised,detail,arched=True):
                tile=Tile(Image.new('RGBA',(545,480)),[(0.,0.),(545.,480.)],2)
                v3.fine_brow(tile,q,lambda x,y:(x*3,(y+raised)*3),key,3.,colour,detail,arched)
                return tile.layer
            natural=ink(0.,1.)
            self.assertNotEqual(natural.tobytes(),ink(0.,0.).tobytes())
            self.assertLess(ink(-3.,1.).getbbox()[1],natural.getbbox()[1])
            self.assertNotEqual(natural.tobytes(),ink(0.,1.,False).tobytes())
        for yaw in (-180.,-136.,136.,180.):
            _,l,r,u=v3.head_options(study(),dict(head_angle=yaw))
            self.assertIsNone(v3.shape_between(l.get('brow0'),r.get('brow0'),u))
            self.assertIsNone(v3.shape_between(l.get('brow1'),r.get('brow1'),u))

    def test_near_diagonal_has_cheek_not_a_second_profile_nose(self):
        for name in ('rana','ika'):
            def width(a):
                _,l,r,u=v3.head_options(study(name),dict(head_angle=a))
                poly=v3.shape_between(l.get('face'),r.get('face'),u)[0][0][0]
                return max(abs(x-120.) for x,y in poly if 83.<=y<=93.)
            for sign in (-1,1):
                self.assertLess(width(sign*48.),43.)
                self.assertGreater(width(sign*90.),45.)
                self.assertLess(width(sign*22.),42.)

    def test_adult_ika_shirt_fit_changes_only_front_fabric(self):
        from PIL import Image
        from kampung.character_art import Tile
        from kampung.style import colour
        art={**study('ika'),'portrait_age':'adult','face_shape':'oval','brow_shape':'arched'}
        flat={**art,'illustration':{**art['illustration'],'shirt_fit':'straight'}}
        tai={**art,'illustration':{**art['illustration'],'shirt_fit':'tailored'}}
        model.validate('cast',[tai])
        with self.assertRaises(ValueError):model.validate('cast',[{**tai,'portrait_age':'teen'}])
        self.assertEqual(v3.tailored_shirt({**tai,'portrait_age':'teen'},48.),0.)
        self.assertEqual(v3.tailored_shirt({**tai,'portrait_age':'older'},48.),0.)
        self.assertEqual(v3.tailored_shirt(study('rana'),90.),0.)
        self.assertEqual(v3.blouse_contour(152.,126.,90.,1.),152.) # collar
        self.assertEqual(v3.blouse_contour(152.,223.,90.,1.),152.) # hem
        self.assertGreater(v3.blouse_contour(151.,168.,90.,1.),156.)
        self.assertLess(v3.blouse_contour(89.,168.,-90.,1.),84.)
        def shirt(a,angle):
            tile=Tile(Image.new('RGBA',(620,770)),[(0.,0.),(620.,770.)],0)
            v3.shirt(tile,(310.,225.),(310.,345.),(310.,530.),1320.,a,{'body_angle':angle},colour)
            return tile.layer
        for angle in (-90.,-48.,48.,90.):
            # Difference is real cloth geometry plus fabric color, not just schema.
            before=shirt(flat,angle)
            after=shirt(tai,angle)
            self.assertNotEqual(before.getchannel('A').tobytes(),after.getchannel('A').tobytes())
            self.assertNotEqual(before.tobytes(),after.tobytes())
        self.assertEqual(shirt(tai,180.).tobytes(),shirt(flat,180.).tobytes())

    def test_source_neck_stays_connected_to_jaw_and_collar_while_turning(self):
        from PIL import Image
        from kampung.character_art import Tile
        from kampung.style import colour
        import numpy as np

        scale=820.
        for name in ('rana','ika'):
            a={**study(name),'portrait_age':'adult'}
            for yaw in (-90.,-48.,-22.,0.,22.,48.,90.):
                for sway in (-6.,6.):
                    with self.subTest(model=name,yaw=yaw,sway=sway):
                        h,c,p=(239.+sway,132.),(239.,239.),(236.,468.)
                        m={'head_angle':yaw,'body_angle':yaw*.96}
                        def tile():
                            return Tile(Image.new('RGBA',(480,580)),[(0.,0.),(480.,580.)],0)
                        N=tile();v3.neck(N,h,c,p,scale,a,m,colour)
                        F=tile();v3.portrait(F,h,c,scale,a,m,.62,0.,colour,(),(.7,.3,.1,.3),no_hair=True)
                        T=tile();v3.shirt(T,h,c,p,scale,a,m,colour)
                        x=int(N.upscale*(h[0]*.35+c[0]*.65))
                        def opacity(tile):return np.asarray(tile.layer)[...,3][:,x]>150
                        neck,face,shirt=map(opacity,(N,F,T))
                        shadow_start=np.flatnonzero(face)[-1]
                        seam=np.flatnonzero(shirt)[0]
                        self.assertTrue(0.<(seam-shadow_start)/(N.upscale*scale)<.065)
                        # There is no exposed alpha gap from jaw to the
                        # collar, even while the head rotates independently.
                        self.assertTrue(neck[shadow_start:seam].all())
                        self.assertTrue((neck & shirt).any())
        self.assertEqual(v3.collar_shift(153.,120.,0.),0.)  # shoulder
        self.assertEqual(v3.collar_shift(120.,189.,0.),0.)  # blouse fold
        self.assertEqual(v3.collar_shift(120.,125.,0.),8.8)
        self.assertLess(v3.collar_shift(120.,125.,180.),4.)
        # Unsupported far lapel at full profile shrinks into its sewn
        # corner, preserving the garment's attachment at intermediate yaw.
        ika=study('ika')
        for angle in (-62.,-48.,-22.,22.,48.,62.):
            _,front,side,u=v3.torso_options(ika,dict(body_angle=angle))
            for key in ('collar0','collar1'):
                a=front[key];b=side.get(key)
                q=v3.collar_detail(a,b,u)
                self.assertEqual(q[0][0][0][0],a[0][0][0][0])
