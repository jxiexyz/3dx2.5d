from copy import deepcopy
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from examples.manhwa_v8_study import data
from kampung import character_art, manhwa_v8, manhwa_v8_vectors, model, npc
from kampung.camera import Camera
from kampung.facing import viewer,wrap
from kampung.style import palette
from kampung.world import World


S=(450,800)
C=Camera(*S,(0,1.23,.5),(0,.74,5.),.66,.46)
W=World(dict(id='proof',extent=20,objects=[]))
P=palette('rimba_day')


def actor(which='rana'):
    return next(a for a in data()[1] if a['id']==which)


def rest(who,theta):
    return dict(id=who,heading=wrap(viewer(C,(0,5.))-theta),path=[dict(t=0,at=[0.,5.])],
                acting=[dict(t=0,act='idle',face='front')],contact='terrain')


def picture(a,b,t=0,w=W,c=C):
    return character_art.draw(Image.new('RGBA',S),c,P,w,a,b,t,layers=True,elapsed=t)


class ManhwaV8Tests(TestCase):
    def test_eight_unchanged_source_drawing_ledgers(self):
        payload=manhwa_v8_vectors.ledger()
        self.assertEqual(payload['svg_sha256'],'8154677afc35011bc0aa6648bb158ba878df391250d759baf48c0ef694781427')
        self.assertEqual(len(payload['views']),8)
        counts={k:sum(len(row[3]) for row in manhwa_v8_vectors.view(k)[1]) for k in payload['views']}
        self.assertEqual(counts['rana_front'],10207)
        self.assertEqual(counts['ika_detail'],37023)
        self.assertEqual(payload['views']['rana_front']['gradients']['skin'][-2:], ['#FFF1E9','#F1D2C8'])
        self.assertEqual(payload['views']['ika_front']['gradients']['skin'][-2:], ['#FFF5EF','#F4D8D1'])

    def test_all_cardinals_and_source_derived_diagonals_have_distinct_real_drawings(self):
        for name in ('rana','ika'):
            sounds=set()
            for angle in (0.,48.,90.,136.,180.,-90.):
                note=picture(actor(name),rest(name,angle))
                box,planes,rig=note
                self.assertGreater(sum(p.getchannel('A').getbbox() is not None for p,_,_ in planes),0)
                self.assertEqual(rig.get('_v8'),True)
                sounds.add(hashlib.sha256(planes[0][0].tobytes()).hexdigest())
            self.assertEqual(len(sounds),6)
        self.assertEqual([manhwa_v8.family(n) for n in (0,48,90,136,180)],
                         ['front','front','side','back','back'])

    def test_color_and_bounded_face_controls_are_not_legacy_paint(self):
        a=actor('ika');b=rest('ika',0.)
        a2=deepcopy(a)
        a2['illustration'].update(palette=dict(skin_base='#ba8a77',skin_shadow='#965747',
           shirt_base='#916780',shirt_shadow='#655268',hair='#3a2628',pants='#27393b',shoe='#48442c'))
        with patch('kampung.manhwa_source.draw_reference',side_effect=AssertionError('wrong palette path')),\
             patch('kampung.character_v2.shaped_limb',side_effect=AssertionError('old artwork')):
            one=picture(a,b)[1][0][0]; two=picture(a2,b)[1][0][0]
        self.assertEqual(one.getchannel('A').tobytes(),two.getchannel('A').tobytes())
        self.assertNotEqual(one.tobytes(),two.tobytes())
        p1=manhwa_v8.palette(a2,'ika')
        self.assertEqual(p1['skin_base'],'#ba8a77')

    def test_native_run_sit_crouch_close_and_v8_unchanged_contacts(self):
        p,cast,worlds,treatment,_=data()
        m={w['id']:World(w) for w in worlds}
        c={a['id']:a for a in cast}
        for name in ('sampai_gang','lari','jongkok','duduk','jawab','hadapi_angin'):
            s=next(q for q in treatment['shots'] if q['id']==name)
            for step in (.23,.54,.76,.84):
                t=step*s['duration'];w=m[s['world']]
                from kampung.zoom import view
                camera=view(*S,s,t,w,c,t)
                a=s['actors'][0];who=c[a['id']]
                _,parts,rig=picture(who,a,t,w,camera)
                self.assertTrue(any(tile.getbbox() for tile,_,_ in parts))
                plain={**who,'illustration':dict(version='manhwa_v3_source',model=a['id'])}
                original=character_art.joints(w,plain,a,t,camera)[0]
                for part in ('hip','knees','feet','heel_y','hands'):
                    self.assertEqual(rig[part],original[part])
                again=picture(who,a,t,w,camera)[1]
                self.assertEqual([v[0].tobytes() for v in parts],[v[0].tobytes() for v in again])

    def test_all_twenty_four_action_routes_use_v8_and_unchanged_ik(self):
        from kampung.poses import MOTIONS, BED, SEAT
        from kampung.design_review import rehearsal
        from kampung.zoom import view
        from examples.demo import pos
        a=actor('ika')
        previous={**a,'illustration':dict(version='manhwa_v3_source',model='ika')}
        moves={'idle','walk','run','look','call','point','hold','turn'}|set(MOTIONS)
        self.assertEqual(len(moves),24)
        for move in sorted(moves):
            with self.subTest(move=move):
                w,s=rehearsal('ika','right','sleep' if move in BED else 'seated' if move in SEAT else 'walk' if move=='run' else move,.55,a)
                k=s['actors'][0];k['heading']=90.
                k['acting'][0]['act']=move
                if move=='turn':k['acting'][0].update(turn_seconds=1.,turn_to=-30.)
                if move=='run':
                    k['path']=[pos(0.,-.56,3.75),pos(2.5,1.25,3.75,'smooth')]
                    k['step_m']=.40
                world=World(w);time=.52
                lens=view(270,480,s,time,world,{'ika':a},time)
                reference=character_art.joints(world,previous,k,time,lens)[0]
                with patch('kampung.manhwa_source.draw_reference',side_effect=AssertionError('V3 art called')),\
                     patch('kampung.character_v2.shaped_limb',side_effect=AssertionError('legacy art called')):
                    box,drawing,pose=character_art.draw(Image.new('RGBA',(270,480)),lens,P,world,a,k,time,layers=True)
                self.assertEqual(pose['feet'],reference['feet'])
                self.assertEqual(pose['hands'],reference['hands'])
                self.assertTrue(any(ink.getchannel('A').getbbox() for ink,_,_ in drawing))

    def test_explicit_v8_projects_and_cast_remain_selectable(self):
        from kampung.cli import init
        from examples.dialogue_story import BLUEPRINT
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'ep'
            init(ep)
            p,c,_,_=model.load(ep)
            p['character_art']='manhwa_v8'
            c['sari']['illustration']['version']='manhwa_v8'
            model.write(ep/'project.json',p)
            model.write(ep/'cast.json',list(c.values()))
            p,c,_,_=model.load(ep)
            self.assertEqual(p['character_art'],'manhwa_v8')
            self.assertTrue(manhwa_v8.enabled(c['sari']))
            b=deepcopy(BLUEPRINT['people'][0])
            b.update(id='darma',name='Darma',stage='sepuh',height=1.66,build='kokoh')
            doc=dict(schema_version=1,people=[b])
            current,log=npc.compile_blueprints(doc,default=p['character_art'])
            previous,_=npc.compile_blueprints(doc,modern=True)
            self.assertTrue(manhwa_v8.enabled(current[0]))
            self.assertEqual(current[0]['portrait_age'],'older')
            self.assertFalse(manhwa_v8.enabled(previous[0]))
            self.assertTrue(picture(current[0],rest('darma',0.))[1][0][0].getbbox())
