from copy import deepcopy
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import ImageChops
from examples.ghost_story import setup
from kampung import ghost
from kampung.cli import init
from kampung.ghost_sheet import VIEWS, frame
from kampung.model import load, validate, write
from kampung.render import Renderer
from kampung.style import json_read
from kampung.world import World
from kampung.zoom import view

BLUE=dict(schema_version=1,ghosts=[
    dict(id='penjaga',name='Penjaga Mata Kelabu',role='Menunggu di tepi jalan atas.',preset='pocong',
         face=dict(eyes='veiled',mouth='hollow',jaw='oval',cover='narrow',hollows=.81),
         colors=dict(shirt='#a69885',accent='#958473')),
    dict(id='batas_air',name='Bayang Tepian Air',role='Muncul di antara dua pohon dekat air.',preset='rambut_panjang',
         face=dict(jaw='angular',eyes='milky',cover='open'),height=1.54,lift_m=.32),
])


def actor(ident,mode='idle'):
    return dict(id=ident,heading=180.,path=[dict(t=0.,at=[0.,5.05])],
                acting=[dict(t=0.,act=mode,face='front',expression='hushed')])


def location():
    return dict(id='air',extent=34,wind=.14,objects=[],atmosphere=dict(moon_strength=.0))


def shot(a):
    return dict(id='lihat',world='air',name='Tempat melihat',type='establish',duration=3.1,
                actors=[a],beat='Lihat bayang di jalur basah sebelum mendekat.',camera=[dict(t=0.,eye=[0.,1.42,2.25],look=[0.,1.17,5.05],lens=.56,anchor=.47)])


class GhostContract(TestCase):
    def test_new_cast_shape_and_color_options_are_cast_not_fixed_demo_ids(self):
        (p,q),notes=ghost.build_cast(BLUE)
        self.assertEqual((p['id'],q['id']),('penjaga','batas_air'))
        self.assertEqual(p['ghost']['eyes'],'veiled')
        self.assertEqual(p['shirt'],'#a69885')
        self.assertEqual((q['height'],q['ghost']['lift_m']),(1.54,.32))
        self.assertEqual(notes[0]['role'],'Menunggu di tepi jalan atas.')
        self.assertIsNotNone(ImageChops.difference(frame(p,'rimba_day',VIEWS[0],'menace'),
                                                 frame(q,'rimba_day',VIEWS[0],'menace')).getbbox())

    def test_human_cannot_set_apparition_controls_and_wrong_motion_fails(self):
        (p,q),_=ghost.build_cast(BLUE)
        bad=deepcopy(p);bad['ghost']['lift_m']=.38
        with self.assertRaises(ValueError):validate('cast',[bad])
        bad=deepcopy(p);bad['rig']='legacy'
        with self.assertRaises(ValueError):validate('cast',[bad])
        doc=deepcopy(BLUE);doc['ghosts'][1]['motion']='hop'
        with self.assertRaises(ValueError):ghost.build_cast(doc)
        p2=dict(p,rig='legacy');p2.pop('ghost')
        with self.assertRaisesRegex(ValueError,'require rig'):
            ghost.verify(shot(actor('penjaga')),actor('penjaga','haunt'),p2,None,30)

    def test_still_blueprint_validated_and_live_cast_requires_heading(self):
        doc=deepcopy(BLUE);doc['ghosts'][0]['motion']='still'
        (p,_),_=ghost.build_cast(doc)
        self.assertNotIn('lift_m',p['ghost'])
        a=actor(p['id']);a.pop('heading')
        with self.assertRaisesRegex(ValueError,'explicit world heading'):
            ghost.verify(shot(a),a,p,World(location()),30)
        a['heading']=180.;a['path'].append(dict(t=2,at=[0,5.45],ease='smooth'))
        with self.assertRaisesRegex(ValueError,'stationary apparition'):
            ghost.verify(shot(a),a,p,World(location()),30)

    def test_expression_changes_visible_closeup_not_rear_hair(self):
        (p,q),_=ghost.build_cast(BLUE)
        for a in (p,q):
            front=frame(a,'rimba_night',VIEWS[0],'menace')
            sorrow=frame(a,'rimba_night',VIEWS[0],'sorrow')
            change=ImageChops.difference(front,sorrow).getbbox()
            self.assertIsNotNone(change)
            self.assertLess(change[2]-change[0],114)
            self.assertLess(change[3]-change[1],95)
            self.assertEqual(frame(a,'rimba_night',VIEWS[2],'menace').tobytes(),
                             frame(a,'rimba_night',VIEWS[2],'sorrow').tobytes())
            day=frame(a,'rimba_day',VIEWS[1],'menace')
            night=frame(a,'rimba_night',VIEWS[1],'menace')
            self.assertIsNotNone(ImageChops.difference(day,night).getbbox())

    def test_distinct_front_profile_rear_shape_not_a_caption_or_bitmap_label(self):
        (p,q),_=ghost.build_cast(BLUE)
        for a in (p,q):
            img=[frame(a,'rimba_day',v,'still').crop((168,260,270,460)) for v in VIEWS]
            self.assertEqual(len({t.tobytes() for t in img}),4)

    def test_append_only_cli_on_independent_episode_and_real_design_receipts(self):
        # Use a fresh episode folder with unrelated cast/world/IDs; no built-in sample pathway.
        from kampung.ghost import create
        with TemporaryDirectory() as d:
            ep=Path(d)/'sawah_berbeda'
            init(ep)
            raw=(ep/'cast.json').read_bytes()
            write(ep/'ghost.json',BLUE)
            receipt=create(ep,'ghost.json','rimba_day',False)
            self.assertEqual(raw,(ep/'cast.json').read_bytes())
            self.assertEqual(len(json_read(receipt)['turnarounds']),2)
            create(ep,'ghost.json','rimba_night',True)
            cast=json_read(ep/'cast.json')
            self.assertEqual(cast[-2]['id'],'penjaga')
            with self.assertRaisesRegex(ValueError,'never replaces'):
                create(ep,'ghost.json','rimba_night',True)
            w=location();s=shot(actor('batas_air'))
            write(ep/'worlds.json',[w]);write(ep/'treatment.json',dict(shots=[s],audio=[]))
            (ep/'story.md').write_text('Bayang melayang tanpa menyentuh tepi air.\n',encoding='utf-8')
            cfg,cast,worlds,t=load(ep)
            renderer=Renderer(cfg,cast,worlds)
            pic=renderer.frame(t['shots'][0],.6,.6,(270,480))
            plain=dict(t['shots'][0],actors=[])
            self.assertIsNotNone(ImageChops.difference(pic,renderer.frame(plain,.6,.6,(270,480))).getbbox())


class GhostMotion(TestCase):
    def setUp(self):
        (self.p,self.q),_=ghost.build_cast(BLUE)
        self.world=World(location())

    def use_hop(self):
        a=actor(self.p['id']);a['path']=[
            dict(t=0.,at=[0.,5.05]),dict(t=.5,at=[0.,5.05]),
            dict(t=1.,at=[0.,4.70],ease='smooth'),
            dict(t=1.5,at=[0.,4.70]),dict(t=2.,at=[0.,4.35],ease='smooth')]
        a['acting']+=[dict(t=.5,act='haunt',face='front',expression='menace')]
        return a

    def test_planted_anticipation_two_arcs_and_landing_are_reproducible(self):
        a=self.use_hop();ghost.verify(shot(a),a,self.p,self.world,30)
        t=lambda n:ghost.anchors(self.world,self.p,a,n,n)
        self.assertEqual(t(.24)['ground'],t(.5)['ground'])
        self.assertEqual(t(1.)['ground'],t(1.49)['ground'])
        self.assertAlmostEqual(t(.75)['rise'],self.p['ghost']['lift_m'])
        self.assertAlmostEqual(t(1.75)['rise'],self.p['ghost']['lift_m'])
        for x in (.24,.5,1.,1.49,2.1):
            self.assertEqual(t(x)['rise'],0.)
        self.assertLess(math.dist(t(.50)['crown'],t(.50001)['crown']),.001)
        self.assertEqual(t(.75),t(.75))

    def test_invalid_gait_bad_path_and_facial_keys_are_rejected(self):
        a=self.use_hop();a['path'][2]['ease']='hold'
        with self.assertRaisesRegex(ValueError,'smooth path'):
            ghost.verify(shot(a),a,self.p,self.world,30)
        a=self.use_hop();a['path'][1]['t']=.08
        with self.assertRaises(ValueError):
            ghost.verify(shot(a),a,self.p,self.world,30)
        a=self.use_hop();a['acting'][0]['act']='walk'
        with self.assertRaisesRegex(ValueError,'no separate head flip'):
            ghost.verify(shot(a),a,self.p,self.world,30)
        a=self.use_hop();a['acting'][1]['face']='rear'
        with self.assertRaisesRegex(ValueError,'no separate head flip'):
            ghost.verify(shot(a),a,self.p,self.world,30)
        a=self.use_hop();a['acting'][1]['t']=.19
        with self.assertRaisesRegex(ValueError,'expression keys'):
            ghost.verify(shot(a),a,self.p,self.world,30)

    def test_drift_clearance_is_used_in_authored_director_and_optical_zoom(self):
        a=actor(self.q['id']); w=self.world; cast={self.q['id']:self.q}
        s=shot(a)
        rule=dict(target=dict(kind='actor',id=a['id']),intent='Read face only after seeing the empty shore.',
                  emotion='concern',angle='eye',size='close',movement='locked')
        s['direction']=rule
        begin=view(1080,1920,s,0,w,cast,0.)
        late=view(1080,1920,s,0,w,cast,1.77)
        self.assertGreater(abs(late.look[1]-begin.look[1]),.018)
        s.pop('direction')
        s['zoom']=dict(target=dict(kind='actor',id=a['id'],anchor='head'),start=.42,end=2.25,to_lens=.78)
        q=view(1080,1920,s,1.,w,cast,2.26)
        y=ghost.anchors(w,self.q,a,1.,2.26)['head'][1]
        self.assertAlmostEqual(q.look[1],y,places=3)

    def test_stage_depth_occludes_apparition_with_solid_authored_board(self):
        a=actor(self.q['id']);s=shot(a);w=location()
        w['objects']=[dict(id='papan',kind='authored',at=[0.,4.2],
                            parts=[dict(id='pagar',kind='box',color='#625247',
                                        points=[[-.72,0.,-.08],[.72,2.15,.08]])])]
        config=dict(width=270,height=480,palette='rimba_night',captions='off')
        r=Renderer(config,{self.q['id']:self.q},{'air':w})
        blank=r.frame(dict(s,actors=[]),.4,.4)
        self.assertEqual(blank.tobytes(),r.frame(s,.4,.4).tobytes())

    def test_packaged_narrative_demo_uses_real_motion_and_treatment_schema(self):
        w,shots=setup()
        validate('worlds',[w]);validate('treatment',dict(shots=shots,audio=[]))
        for s in shots:
            if s['id']=='langkah_terikat':
                self.assertEqual(len(ghost.leaps(s['actors'][0]['path'])),2)
        self.assertEqual(len(shots),6)
