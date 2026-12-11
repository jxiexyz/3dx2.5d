import math
import os
import unittest
from copy import deepcopy

from PIL import Image,ImageChops,ImageStat
from kampung import focus, model
from kampung.ghost_registry import Registry
from kampung.render import Renderer
from kampung.style import ROOT,json_read
from kampung.world import World


def actor(who,x,z,walk=False):
    a=dict(id=who,heading=180.,path=[dict(t=0,at=[x,z])],acting=[dict(t=0,act='idle',face='front')])
    if walk:
        a['path'].append(dict(t=3.1,at=[x+.27,z+.9],ease='smooth'))
        a['acting'][0]['act']='walk'
    return a


def key(eye,look,lens=.82,t=0):return dict(t=t,eye=eye,look=look,lens=lens,anchor=.47,ease='smooth')


def target(who):return {'kind':'actor','id':who}


def fixture():
    one=dict(id='rana',name='Rana',height=1.69,build=.95,skin='#d19b75',shirt='#835478',bottom='#576570',
          hair_color='#382c32',shoe='#58483c',garment='trousers',hair='short_part',pattern='plain',
          rig='illustrated',illustration={'version':'organic_v2'})
    cast={'rana':one,'ika':dict(one,id='ika',name='Ika',height=1.61,shirt='#7395a1')}
    def box(id,x,z,width,height,color):
        return dict(id=id,kind='authored',at=[x,z],parts=[
             dict(id='core',kind='box',color=color,points=[[-width*.5,0,-.06],[width*.5,height,.06]])])
    raw=dict(id='yard',extent=34.,wind=0.,objects=[
        box('fore',-.42,4.2,.21,2.4,'#584036'),
        box('clue',.29,10.8,.48,2.65,'#e0a472'),
        box('far_side',1.1,11.3,.66,2.9,'#653c33'),
        dict(id='leaf',kind='tree',at=[2.4,12.2],height=4.7,seed=38,stems=2,spread=2.6)])
    project={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','width':360,'height':640,'fps':24}
    shot=dict(id='lens',type='medium',name='Measured lens',beat='A changing metric focus distance.',world='yard',duration=3.5,
         camera=[key([.0,1.55,3.6],[.0,1.45,8.0]),key([.08,1.50,4.0],[.2,1.44,8.10],t=3.4)],
         actors=[actor('rana',-.02,6.5,True),actor('ika',.92,8.2)],focus='rana')
    return project,cast,{'yard':raw},shot


class FocusTests(unittest.TestCase):
    def bind(self,p,c,w,s,**kw):
        return focus.compile(p,c,w,dict(shots=[s]),**kw)[s['id']]

    def test_optics_near_far_and_shot_profiles(self):
        o=focus.optics(dict(profile='close'))
        g=lambda depth,settings=o:focus.width_at(depth,3.4,.86,settings)
        self.assertEqual(g(3.4),0)
        self.assertEqual(g(3.55),0)
        self.assertGreater(g(12),g(4.2))
        self.assertGreater(g(1.42),g(2.7))
        self.assertLessEqual(g(.24),o['radius'])
        self.assertLess(g(12,focus.optics({'profile':'establishing'})),g(12))
        self.assertLess(g(12,{**o,'aperture':9.}),g(12))

    def test_rack_cue_eases_and_is_independent_of_render_order(self):
        p,c,w,s=fixture()
        q=dict(kind='prop',id='clue',part='core')
        s['focus_depth']=dict(profile='close',target=target('rana'),racks=[
            dict(cue=dict(kind='line',id='notice',offset=.2),duration=.75,target=q)])
        words={'lines':[dict(id='notice',shot='lens',speaker='rana',start=.6,end=1.8)]}
        b=self.bind(p,c,w,s,dialogue=words)
        def state(at):return b.state(at,b.camera(at))
        ts=[.05,.79,.80,.92,1.10,1.47,1.55,3.]
        ascending={t:state(t) for t in ts}
        self.assertEqual(ascending,{t:state(t) for t in reversed(ts)})
        self.assertEqual(ascending[.80][2],0.)
        self.assertGreater(ascending[1.10][0],ascending[.80][0])
        self.assertLess(ascending[1.10][0],ascending[1.55][0])
        self.assertEqual(ascending[1.55][1],q)
        self.assertEqual(ascending[1.55][2],1.)
        self.assertNotEqual(ascending[1.55][0],ascending[3.][0]) # Moving eye, same prop.
        self.assertEqual(b.review()[1]['racks'][0]['at'],.8)

    def test_dialogue_crosstalk_offscreen_ambiguity_and_held_fallback(self):
        p,c,w,s=fixture()
        s['focus_depth']=dict(profile='dialogue',target=target('rana'),auto='dialogue')
        rows=[dict(id='a',shot='lens',speaker='rana',start=.1,end=1.3),
              dict(id='b',shot='lens',speaker='ika',start=1.1,end=2.1),
              dict(id='off',shot='lens',speaker='offscreen',start=2.3,end=3.4,visibility='offscreen')]
        b=self.bind(p,c,w,s,dialogue={'lines':rows})
        def state(t):return b.state(t,b.camera(t))
        self.assertEqual(state(1.27)[1],target('rana'))
        self.assertEqual(state(1.37)[1],target('rana'))
        self.assertEqual(state(1.75)[1],target('ika'))
        self.assertEqual(state(3.13)[1],target('ika'))
        self.assertEqual(len(b.scheduled),1)
        self.assertEqual(b.scheduled[0].reason,'local dialogue cue b')

    def test_author_gaze_prop_and_protected_bound_story_release(self):
        p,c,w,s=fixture()
        s['actors'][0]['acting'].append(dict(t=.22,act='look',face='front',target='clue'))
        s['focus_depth']=dict(profile='pov',target=target('rana'),auto='gaze',observer='rana')
        control=dict(guards=[dict(fact='token',target=dict(kind='prop',id='clue'),when='hold_to_reveal')])
        binding=(dict(release={'token':'see'}),None,dict(see=dict(frame=36)))
        self.assertEqual(focus.limits(control,binding,24),{('prop','clue'):1.5})
        b=self.bind(p,c,w,s,controls=control,binding=binding)
        self.assertEqual(b.state(1.48,b.camera(1.48))[1],target('rana'))
        self.assertEqual(b.state(2.,b.camera(2.))[1],dict(kind='prop',id='clue'))
        del s['focus_depth']['auto'];del s['focus_depth']['observer']
        s['focus_depth']['racks']=[dict(at=1.1,duration=.5,target=dict(kind='prop',id='clue'))]
        with self.assertRaisesRegex(ValueError,'reveal protected'):self.bind(p,c,w,s,controls=control,binding=binding)

    def test_explicit_ghost_only_after_designated_clear_frame(self):
        p,c,w,s=fixture()
        apparition=Registry.load().art['kuyang']
        c['kuyang']=dict(id='kuyang',name='Kuyang',rig='apparition',**apparition)
        a=actor('kuyang',.37,8.2)
        a['apparition']=dict(stage='reveal',start=1.12,end=3.4,entry='emerge')
        s['actors'].append(a)
        s['focus_depth']=dict(profile='horror',target=target('rana'),racks=[
            dict(at=1.2,duration=.61,target=target('kuyang'))])
        with self.assertRaisesRegex(ValueError,'reveal protected'):self.bind(p,c,w,s)
        s['focus_depth']['racks'][0]['at']=1.3
        with self.assertRaisesRegex(ValueError,'reveal protected'):self.bind(p,c,w,s) # Actual frame quantization.
        s['focus_depth']['racks'][0]['at']=ghost_frame=32/24
        b=self.bind(p,c,w,s)
        self.assertEqual(b.state(ghost_frame-.001,b.camera(ghost_frame-.001))[1],target('rana'))
        self.assertEqual(b.state(2.,b.camera(2.))[1],target('kuyang'))
        a['apparition']=dict(stage='glimpse',fragment='edge_left',start=1.,end=1.9)
        with self.assertRaisesRegex(ValueError,'reveal protected'):self.bind(p,c,w,s)
        s.update(focus='kuyang',focus_depth=dict(profile='horror',auto='story',target=target('rana')))
        self.assertFalse(self.bind(p,c,w,s).scheduled)

    def test_validated_contract_quality_and_missing_targets(self):
        p,c,w,s=fixture()
        cfg=dict(profile='wide',target=dict(kind='distance',metres=3.6),quality='preview')
        s['focus_depth']=cfg; model.validate('treatment',dict(shots=[s],audio=[]))
        cfg['quality']='nonsense'
        with self.assertRaisesRegex(ValueError,'quality'):model.validate('treatment',dict(shots=[s],audio=[]))
        cfg['quality']='final';cfg['target']=dict(kind='marker',point=[0,1,-3])
        with self.assertRaisesRegex(ValueError,'near plane'):self.bind(p,c,w,s)
        cfg['target']=dict(kind='prop',id='clue',part='absent')
        with self.assertRaisesRegex(ValueError,'unavailable'):self.bind(p,c,w,s)
        cfg['target']=target('rana');p['renderer']='legacy'
        with self.assertRaisesRegex(ValueError,'requires.*threejs'):self.bind(p,c,w,s)
        p['renderer']='threejs';cfg['racks']=[dict(at=2.2,duration=.8,target=target('ika')),
                                              dict(at=2.7,duration=.6,target=target('rana'))]
        with self.assertRaisesRegex(ValueError,'non-overlapping'):self.bind(p,c,w,s)

    @unittest.skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL')=='1','requires local Chromium WebGL2')
    def test_native_depth_retains_actor_detail_and_blurs_world_not_uniformly(self):
        p,c,w,s=fixture()
        s['camera']=s['camera'][:1];s['actors']=s['actors'][:1]
        s['focus_depth']=dict(profile='close',target=target('rana'),aperture=1.8,intensity=.98,max_radius_px=26)
        with Renderer(p,c,w,treatment=dict(shots=[s])) as r:
            raw={k:v for k,v in s.items() if k!='focus_depth'}
            old=r.frame(raw,.9,.9,subtitles=False)
            effect=r.frame(s,.9,.9,subtitles=False)
            r.frame(s,2.2,2.2,subtitles=False)
            again=r.frame(s,.9,.9,subtitles=False)
            clean=r.frame(raw,.9,.9,subtitles=False)
        self.assertEqual(old.tobytes(),clean.tobytes())
        self.assertEqual(effect.tobytes(),again.tobytes())
        b=self.bind(p,c,w,s);cam=b.camera(.9)
        h=b._point(target('rana'),.9,cam,{})
        x,y=(round(v/3) for v in cam.point(h))
        delta=ImageChops.difference(old,effect)
        self.assertLess(max(ImageStat.Stat(delta.crop((x-9,y-10,x+10,y+12))).mean),2.65)
        blocks=[ImageStat.Stat(delta.crop((x0,y0,x0+18,y0+18))).mean
                for x0 in range(1,341,18) for y0 in range(1,620,18)]
        self.assertGreater(max(max(m) for m in blocks),5.)
        self.assertGreater(sum(max(m)>1.1 for m in blocks),12)


if __name__=='__main__':
    unittest.main()
