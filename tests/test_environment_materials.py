from copy import deepcopy
from os import getenv
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless

from kampung import model,three_geometry
from kampung.cli import init
from kampung.environment_materials import contact_digest,presentation_data
from kampung.model import write
from kampung.style import palette,json_read
from kampung.world import World
from pathlib import Path

from examples.three_depot_materials import author


class MaterialDirection(TestCase):
    def setup_stage(self, path, opt=True):
        ep=Path(path)/('after' if opt else 'before')
        init(ep)
        author(ep,control=not opt)
        return ep

    def test_component_materials_follow_dynamic_parts_without_touching_source(self):
        with TemporaryDirectory() as t:
            ep=self.setup_stage(t)
            p,cast,raw,treat=model.load(ep)
            world=World(next(iter(raw.values())))
            before=deepcopy(world.data)
            day=palette('rimba_day')
            self.assertEqual(cast['yadi']['illustration']['version'],'kampung_riso')
            appearance=presentation_data(world,day)
            self.assertEqual(appearance['earth_material']['color'],'#b59b72')
            self.assertEqual({o['id']:o for o in appearance['objects']}['ketapang']['leaf_color'],'#788653')
            self.assertEqual(world.data,before)
            out=three_geometry.geometry(world,day)
            self.assertTrue(any(len(row)==5 and row[4][0]==2 for row in out['surface']))
            rows=three_geometry.movement(world,day,2.55,{}, {})['surface']
            self.assertTrue(any(len(row)==5 and row[4][0]==6 for row in rows))
            self.assertEqual(world.objects['galon_siap']['parts'][0]['color'],'#4f6b76')
            self.assertTrue(contact_digest([before]))

    def test_night_opt_out_uses_existing_exact_geometry(self):
        with TemporaryDirectory() as t:
            aa=self.setup_stage(t);bb=self.setup_stage(t,False)
            wa,wb=(World(next(iter(model.load(ep)[2].values()))) for ep in (aa,bb))
            night=palette('rimba_night')
            self.assertEqual(three_geometry.geometry(wa,night),three_geometry.geometry(wb,night))
            self.assertEqual(three_geometry.movement(wa,night,2.55,{},{}),three_geometry.movement(wb,night,2.55,{},{}))
            self.assertFalse(contact_digest([wb.data]))
            win=json_read(aa/'worlds.json')
            win[0]['environment']['material_design']['apply_at_night']=True
            write(aa/'worlds.json',win)
            n=World(next(iter(model.load(aa)[2].values())))
            self.assertNotEqual(three_geometry.geometry(n,night),three_geometry.geometry(wb,night))

    def test_reject_wrong_target_family_and_unbaked_role(self):
        with TemporaryDirectory() as t:
            ep=self.setup_stage(t)
            for broken,message in ((dict(target='gone',slots=dict(wall='cream_plaster')),'unsupported slot'),
                    (dict(target='rumah_pagar_barat',slots=dict(roof='blue_jug')),'not compatible'),
                    (dict(target='kanopi',roles=dict(not_here='cream_plaster')),'role not present')):
                with self.subTest(broken=broken):
                    w=json_read(ep/'worlds.json')
                    w[0]['environment']['material_design']['bindings']=[broken]
                    write(ep/'worlds.json',w)
                    with self.assertRaisesRegex(ValueError,message):model.load(ep)

    def test_authored_local_swatch_is_not_a_fixed_layout(self):
        w=dict(id='local',extent=30,environment=dict(look=dict(key=1.0),
            material_design=dict(swatches=dict(washed=dict(family='plaster',color='#c2cbbe',strength=.20)),
                bindings=[dict(target='wall_panel',parts={'wall':'washed'})])),
                objects=[dict(id='wall_panel',kind='authored',at=[0,6],parts=[
                       dict(id='wall',kind='box',points=[[-1,0,0],[1,2,.06]],color='#7d6756')])])
        model.validate('worlds',[w])
        stage=World(w);p=palette('rimba_day')
        rows=three_geometry.geometry(stage,p)['surface']
        self.assertEqual(rows[0][1],(194,203,190))
        self.assertEqual(rows[0][-1][:2],(3,.20))
        self.assertIs(w,stage.data)

    @skipUnless(getenv('KITKAMPUNG_TEST_WEBGL'),'optional native Hybrid render')
    def test_real_frames_day_changes_and_night_does_not(self):
        from kampung.render import Renderer
        with TemporaryDirectory() as t:
            paths=[self.setup_stage(t,flag) for flag in (False,True)]
            frames=[]
            for path in paths:
                p,c,w,treatment=model.load(path)
                s=treatment['shots'][1]
                with Renderer(p,c,w,treatment=treatment) as r:
                    frames.append([r.frame({**s,'palette':p},0.,46/24,(324,576)).tobytes()
                                   for p in ('rimba_day','rimba_night')])
            self.assertNotEqual(frames[0][0],frames[1][0])
            self.assertEqual(frames[0][1],frames[1][1])
