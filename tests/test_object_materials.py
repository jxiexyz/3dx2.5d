"""Typed stock paint is preserved across measured paths; shader is actually used."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import os
import numpy as np

from examples.three_open_interactions import carry,ride,surface_direction
from kampung import components,model,object_materials,three_geometry
from kampung.cut_sound import clock
from kampung.render import Renderer
from kampung.style import palette
from kampung.world import World


def authored(ep,demo=carry,finish=True):
    p,c,w,t,cs=demo()
    if finish:cs=[surface_direction(o) for o in cs]
    for k,v in [('project',p),('worlds',w),('cast',c),('treatment',t),
                ('components',dict(schema_version=1,components=cs))]:
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# A measured lamp and furniture.',encoding='utf8')
    return cs[0]


class ObjectMaterials(TestCase):
    def test_material_roles_keep_geometry_sockets_and_support_across_routes(self):
        for demo in (carry,lambda:ride(False),lambda:ride(True)):
            with TemporaryDirectory() as blank,TemporaryDirectory() as current:
                old,new=Path(blank),Path(current)
                authored(old,demo,False); authored(new,demo)
                before=components.inventory(old);after=components.inventory(new)
                p0=before['placements'][0];p1=after['placements'][0]
                self.assertEqual(p0,{k:v for k,v in p1.items() if k!='material_review'})
                review=p1['material_review']['roles']
                self.assertGreaterEqual(len({r['family'] for r in review.values()}),3)
                p,c,w,t=model.load(new)
                live=World(w['yard']);o=live.objects[p1['id']]
                self.assertTrue(object_materials.has_finish(w['yard']))
                day,_=three_geometry.authored(live,o,palette('rimba_day'),0.)
                night,_=three_geometry.authored(live,o,palette('rimba_night'),0.)
                self.assertTrue(all(r[-1][0]>=21 for r in day))
                self.assertTrue(all(len(r)==2 for r in night))
                self.assertEqual([r[0] for r in day],[r[0] for r in night])
                self.assertNotEqual(model.source_hash(old),model.source_hash(new))
                self.assertFalse(any('material_review' in x for x in before['placements']))

    def test_finish_can_preserve_explicit_place_paint_and_wood_context(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);base=authored(ep)
            override=components.build(base,{'at':[0,4],'id':'other','materials':{'frame':'#b0b590'}})
            frame=next(p for p in override['parts'] if p['id']=='rib_0')
            self.assertEqual(frame['color'],'#b0b590')
            self.assertEqual(frame['finish']['swatch'],'blue_steel')
            # Edits may choose saturated local paint without a clamp or global style switch.
            worlds=model.json_read(ep/'worlds.json')
            worlds[0]['instances'][0]['materials']={'frame':'#FF2449'}
            model.write(ep/'worlds.json',worlds)
            _,_,resolved,_=model.load(ep)
            lamp=next(o for o in resolved['yard']['objects'] if '_component' in o)
            bright=next(q for q in lamp['parts'] if q['id']=='rib_0')
            self.assertEqual(bright['color'],'#FF2449')
            self.assertEqual(bright['finish']['swatch'],'blue_steel')

            model.validate('worlds',[{'id':'yard','objects':[override]}])
            # An intentionally all-wood box remains legitimate even against earth.
            mat=dict(swatch='aged_plank',color='#987d64',night_finish=True)
            piece=components.build({**base,'materials':dict(oak=mat),'parts':[
                {'id':'s','kind':'box','material':'oak','points':[[0,0,0],[.2,.4,.2]]}]},
                dict(id='wooden_box',at=[0,5]))
            note=object_materials.report(piece,{'color':'#9a8063'})
            self.assertEqual(note['roles']['s']['family'],'timber')
            self.assertEqual(len(note['advisories']),1)
            self.assertIsNotNone(object_materials.stage(mat,True))

    def test_unknown_family_reference_and_direct_object_paths(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);base=authored(ep)
            raw=base['materials']['brass']
            raw['swatch']='not-a-swatch'
            model.write(ep/'components.json',dict(schema_version=1,components=[base]))
            with self.assertRaisesRegex(ValueError,'unknown object material swatch'):model.load(ep)
            authored(ep)
            p,c,w,t,_=carry()
            w[0]['objects'][-1]['parts'][0]['finish']=dict(swatch='cream_plaster',strength=.45)
            model.write(ep/'worlds.json',w)
            item=components.inventory(ep)['authored_finishes'][0]
            self.assertEqual(item['material_review']['roles']['top']['family'],'plaster')
            model.load(ep)
            w[0]['objects'][-1]['parts'][0]['finish']['swatch']='missing_glaze'
            model.write(ep/'worlds.json',w)
            with self.assertRaisesRegex(ValueError,'bench_b/top.*unknown object material'):model.load(ep)

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires local Chromium WebGL2')
    def test_native_finish_independent_of_paint_and_disabled_default_at_night(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp);definition=authored(ep,lambda:ride(False)); p,c,w,t=model.load(ep)
            # Keep the exact RGB paint and geometry; only disable the finish strength.
            copy=deepcopy(w)
            original=next(x for x in copy['yard']['objects'] if x.get('_component'))
            for a in original['parts']:a['finish']['strength']=0.
            shot=t['shots'][1];local=.75;elapsed=2.75
            pics=[]
            for raw in (w,copy):
                with Renderer(p,c,raw,treatment=t) as r:
                    a=np.asarray(r.frame(shot,local,elapsed,(432,768)))
                    n=np.asarray(r.frame({**shot,'palette':'rimba_night'},local,elapsed,(432,768)))
                    pics.append((a,n))
            mag=np.max(np.abs(pics[0][0].astype(int)-pics[1][0].astype(int)),axis=-1)
            self.assertGreater(np.count_nonzero(mag>=2),200)
            self.assertTrue(np.array_equal(pics[0][0][:140],pics[1][0][:140]))
            self.assertTrue(np.array_equal(pics[0][1],pics[1][1]))
