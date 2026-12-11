from copy import deepcopy
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from PIL import Image
from examples.demo import pos
from examples.dialogue_story import BLUEPRINT
from examples.kampung_riso_study import data
from kampung import character_art, kampung_riso, kampung_riso_vectors as asset, model, npc
from kampung.camera import Camera
from kampung.design_review import rehearsal
from kampung.facing import viewer, wrap
from kampung.poses import MOTIONS, BED, SEAT
from kampung.style import palette
from kampung.world import World
from kampung.zoom import view
from scripts.import_kampung_riso import drawings

SIZE=(450,800)
CAM=Camera(*SIZE,(0,1.23,.50),(0,.76,5.),.83,.46)
WORLD=World(dict(id='proof',extent=20,objects=[]))
PALETTE=palette('rimba_day')


def cast(name):
    return deepcopy(next(q for q in data()[1] if q['id']==name))


def pose(name,angle=0.,**kw):
    return dict(id=name,path=[pos(0.,0.,5.)],contact='terrain',
                heading=wrap(viewer(CAM,(0.,5.))-angle),
                acting=[dict(t=0.,act='idle',face='front')],**kw)


def draw(design,actor,t=0,world=WORLD,camera=CAM,mouth=None):
    return character_art.draw(Image.new('RGBA',(camera.width,camera.height)),camera,PALETTE,
                              world,design,actor,t,mouth=mouth,layers=True,elapsed=t)


def flatten(result):
    box,stamps,_=result
    im=Image.new('RGBA',(box[2]-box[0],box[3]-box[1]))
    for row,_,_ in stamps:im.alpha_composite(row)
    return im


class KampungRisoTests(TestCase):
    def test_audited_group_curves_and_displacement_are_not_runtime_input(self):
        table=asset.ledger()
        self.assertEqual(table['source_sha256'],'644c541994326b6296bdd58bd0ffc37a5424b598585e7892f194bd454d58f74c')
        self.assertEqual(len(table['views']),8)
        for who in ('rana','ika'):
            layers=dict(asset.view(who+'_front'))
            self.assertTrue({'arm-r','arm-l','hair-front','head','feet','legs','neck'}<=set(layers))
            self.assertEqual(sum(p.feature=='pupil' for p in layers['head']),2)
            self.assertEqual(sum(p.feature=='plaster' for p in layers['arm-r']),5)
            self.assertFalse(any(p.feature=='plaster' for p in layers['arm-l']))
            self.assertTrue(any(p.fill=='#D2382C' and p.offset==(3.60,2.16) for p in layers['feet']))
            self.assertTrue(any(p.ink=='#111112' and p.offset==(0.,0.) for p in layers['feet']))
            detail=dict(asset.view(who+'_detail'))
            self.assertLess(next(p.width for p in detail['head'] if p.feature=='lid'),
                            next(p.width for p in layers['head'] if p.feature=='lid'))
        with self.assertRaisesRegex(ValueError,'reviewed'):
            drawings(b'raise SystemExit("must never run")')

    def test_real_turnaround_rig_and_plaster_side(self):
        for who in ('rana','ika'):
            sig=set()
            for angle in (0.,42.,90.,138.,180.,-90.):
                pic=draw(cast(who),pose(who,angle))
                self.assertTrue(pic[2]['_riso'])
                sig.add(hashlib.sha256(flatten(pic).tobytes()).hexdigest())
            self.assertEqual(len(sig),6)
            a=cast(who)
            ans=[]
            for angle in (90.,-90.):
                im=np.asarray(flatten(draw(a,pose(who,angle))))
                ans.append(int(((np.linalg.norm(im[:,:,:3].astype(float)-[233,199,159],axis=2)<12.) & (im[:,:,3]>140)).sum()))
            self.assertGreater(ans[0],ans[1]+1)

    def test_all_24_actions_keep_existing_physical_hand_and_foot_anchors(self):
        a=cast('ika');old={**a,'illustration':dict(version='manhwa_v8',model='ika')}
        actions={'idle','walk','run','look','call','point','hold','turn'}|set(MOTIONS)
        self.assertEqual(len(actions),24)
        for name in sorted(actions):
            with self.subTest(action=name):
                w,s=rehearsal('ika','right','sleep' if name in BED else 'seated' if name in SEAT else
                              'walk' if name=='run' else name,.55,a)
                row=s['actors'][0];row['heading']=90.;row['acting'][0]['act']=name
                if name=='turn':
                    row['acting'][0].update(turn_seconds=1.,turn_to=-30.)
                if name=='run':
                    row['path']=[pos(0.,-.56,3.75),pos(2.5,1.25,3.75,'smooth')]
                    row['step_m']=.4
                w=World(w); t=.52;c=view(270,480,s,t,w,{'ika':a},t)
                oldpose=character_art.joints(w,old,row,t,c)[0]
                with patch('kampung.manhwa_v8.draw_reference',side_effect=AssertionError('V8 fallback')),                     patch('kampung.character_v2.shaped_limb',side_effect=AssertionError('old art fallback')):
                    im=draw(a,row,t,w,c)
                self.assertTrue(im[2]['_riso'])
                self.assertIsNotNone(flatten(im).getbbox())
                for k in ('hip','knees','hands','feet','heel_y'):
                    self.assertEqual(im[2][k],oldpose[k])

    def test_face_cues_are_local_never_leak_to_rear(self):
        a=cast('rana')
        values=(.85,.20,.35,.52)
        for theta in (0.,90.,180.):
            stage=pose('rana',theta)
            im=np.asarray(flatten(draw(a,stage,.81)))
            voice=np.asarray(flatten(draw(a,stage,.81,mouth=values)))
            diff=np.any(im!=voice,axis=2)
            self.assertEqual(bool(diff.any()),theta!=180.)
            if diff.any():
                self.assertLess(np.where(diff)[0].max(),im.shape[0]*.33)

    def test_actual_crouch_foot_art_matches_existing_heel_plane(self):
        p,c,w,t,_=data();people={q['id']:q for q in c}
        s=next(q for q in t['shots'] if q['id']=='jongkok')
        world=World(next(q for q in w if q['id']==s['world']))
        stage=s['actors'][0];a=people[stage['id']]
        for time in (.83,1.25):
            camera=view(720,1280,s,time,world,people,time)
            _,_,m=draw(a,stage,time,world,camera)
            rig=kampung_riso.Rig(world,a,stage,time,camera,m,time,0.,None)
            self.assertEqual(rig.key,'front')
            for g,j in [('feet-a',1),('feet-b',0)]:
                sx=100.+(-15. if g.endswith('-a') else 15.)
                sole=rig.point(g,np.array([[sx,551.25]]),j)[0]
                foot=m['feet'][j];heel_y=m['heel_y'][j]
                heel=camera.point((foot[0],heel_y,foot[2]))
                np.testing.assert_allclose(sole,heel,atol=2.1)

    def test_starter_and_NPC_default_but_explicit_old_sessions_still_load(self):
        from kampung.cli import init
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'ep';init(ep)
            p,c,_,_=model.load(ep)
            self.assertEqual(p['character_art'],'kampung_riso')
            self.assertTrue(kampung_riso.enabled(c['sari']))
            template=deepcopy(BLUEPRINT['people'][0])
            template.update(id='darma',name='Darma',stage='sepuh',height=1.66,build='kokoh',hair='short_part')
            doc=dict(schema_version=1,people=[template])
            n,_=npc.compile_blueprints(doc,default=p['character_art'])
            self.assertTrue(kampung_riso.enabled(n[0]))
            self.assertIsNotNone(flatten(draw(n[0],pose('darma'))).getbbox())
            template['illustration']=dict(version='manhwa_v8',model='rana')
            n,_=npc.compile_blueprints(doc,default=p['character_art'])
            self.assertEqual(n[0]['illustration']['version'],'manhwa_v8')
            original=model.source_hash(ep)
            c['sari']['illustration']['version']='manhwa_v8'
            model.write(ep/'cast.json', list(c.values()))
            self.assertNotEqual(original,model.source_hash(ep))
            self.assertEqual(model.load(ep)[1]['sari']['illustration']['version'],'manhwa_v8')
