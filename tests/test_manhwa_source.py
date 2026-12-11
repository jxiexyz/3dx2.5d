from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from examples.character_studio import orbit
from examples.demo import person,pos,behaviour
from examples.dialogue_story import BLUEPRINT
from kampung import character_art,manhwa_source as art, model, npc
from kampung.style import palette
from kampung.world import World
from kampung.zoom import view
from tests.test_manhwa import study,snapshot,setup


def source_actor(n):
    a=study(n)
    a.update(portrait_age='adult',face_shape='oval',brow_shape='arched',
             height=1.61 if n=='ika' else 1.69)
    a['illustration']['version']=art.VERSION
    return a


class SourceManhwaTests(TestCase):
    def test_fullbody_retains_source_ledger(self):
        d=art.source()
        self.assertEqual(d['source_sha256'],art.SOURCE_SHA)
        self.assertEqual(sum(len(w) for x in d['views'].values() for w in x.values()),223)
        self.assertEqual(sum(k.startswith(('trousers','leg','shoe')) for x in d['views'].values()
                             for w in x.values() for k,_ in w),54)
        for a in ('rana','ika'):
            for v in ('front','side','rear'):
                rows=d['views'][a][v]
                self.assertTrue(any(r['f']=='#51454a' and k=='shoe0' for k,r in rows))
                self.assertTrue(any(r['f']=='pants' and k.startswith(('leg','trousers')) for k,r in rows))
                self.assertTrue(art.cloth_widths(a,v,0))
                self.assertTrue(art.cloth_widths(a,v,1))

    def test_neutral_angles_and_diagonal_curve_shapes(self):
        for a in ('rana','ika'):
            for angle in (0.,90.,180.):
                self.assertIsNone(art.head_instances(a,angle))
            for angle in (-136.,-48.,48.,136.):
                r=art.head_instances(a,angle)
                self.assertTrue(r)
                self.assertTrue(any(tag=='hair' for _,tag in r))
                self.assertIsNone(next((q for q,tag in r if tag=='eye0'),None) if abs(angle)>130. else None)
            for angle in (32.,44.,55.,70.):
                self.assertTrue(any(tag=='face' for _,tag in art.head_instances(a,angle)))

    def test_same_pose_solver_all_human_actions_and_no_old_leg_or_shoe_painter(self):
        from kampung.poses import MOTIONS, BED, SEAT
        from kampung.design_review import rehearsal
        moves={'idle','walk','run','look','call','point','hold','turn'}|set(MOTIONS)
        self.assertEqual(len(moves),24)
        a=source_actor('ika');p=palette('rimba_day')
        old={**a,'illustration':{'model':'ika','version':'manhwa_v3'}}
        for move in sorted(moves):
            w,s=rehearsal('ika','right','sleep' if move in BED else 'seated' if move in SEAT else 'walk' if move=='run' else move,.48,a)
            actor=s['actors'][0];actor['heading']=90.
            actor['acting'][0]['act']=move
            if move=='turn':actor['acting'][0].update(turn_seconds=1.,turn_to=-30.)
            if move=='run':
                actor['path']=[pos(0.,-.56,3.75),pos(2.5,1.25,3.75,'smooth')]
                actor['step_m']=.40
            W=World(w);t=.52
            c=view(270,480,s,t,W,{'ika':a},t)
            ref=character_art.joints(W,old,actor,t,c)[0]
            with patch('kampung.character_v2.footwear',side_effect=AssertionError('legacy footwear called')), \
                 patch('kampung.character_v2.shaped_limb',side_effect=AssertionError('legacy paint called')):
                q=character_art.draw(Image.new('RGBA',(270,480)),c,p,W,a,actor,t,layers=True)
            self.assertIsNotNone(q,move)
            self.assertEqual(q[2]['feet'],ref['feet'],move)
            self.assertEqual(q[2]['heel_y'],ref['heel_y'],move)
            self.assertEqual(q[2]['hands'],ref['hands'],move)
            self.assertTrue(any(ink.getchannel('A').getbbox() for ink,_,_ in q[1]),move)

    def test_source_stock_validation_and_modern_new_cast_only(self):
        a=source_actor('rana')
        model.validate('cast',[a])
        for update in (dict(garment='shorts'),dict(pattern='weave'),dict(portrait_age='teen')):
            with self.assertRaises(ValueError):
                model.validate('cast',[dict(a,**update)])
        blue=deepcopy(BLUEPRINT);blue['people'][0].pop('colors')
        ready,_=npc.compile_blueprints(blue,modern=True)
        self.assertEqual(ready[0]['illustration']['version'],art.VERSION)
        self.assertEqual(ready[1]['illustration']['version'],'manhwa_v3')
        blue['people'][0]['illustration']={'version':'manhwa_v3','model':'rana'}
        ready,_=npc.compile_blueprints(blue,modern=True)
        self.assertEqual(ready[0]['illustration']['version'],'manhwa_v3')
