from copy import deepcopy
from unittest import TestCase
from PIL import Image,ImageDraw,ImageChops
from examples.dressing_story import CAST,house,forest,locations,shots,setup
from kampung.camera import Camera
from kampung.dressing import (ITEMS,Prop,check_shot,compile_world,doorway_mask_points,
                              inventory,presets,visibility)
from kampung.model import validate
from kampung.render import Renderer
from kampung.world import World
from kampung import dressing_art

class DressingTests(TestCase):
    def test_preset_matrix_and_alternatives_compile_on_real_surfaces(self):
        for place in ('room','porch'):
            for use,finishes in presets()[place].items():
                for finish,want in finishes.items():
                    src=house('cabin',finish,27.,'Show how the family uses a particular corner.')
                    src['dressing']=[dict(id='area',context=place,building='rumah',
                                     use=use,finish=finish,reason='Explain use, not how to classify people.')]
                    validate('worlds',[src])
                    got=World(src)
                    self.assertEqual([p.kind for p in got.dressing],want)
                    self.assertTrue(2<=len(got.dressing)<=4)
                    for ob in got.dressing:
                        self.assertEqual(ob.yaw,27.)
                        self.assertTrue(all(abs(got.decks[0].inverse(x,z)[0])<got.decks[0].hw for x,z in ob.corners()))
                        if ob.extents[2]==0:
                            self.assertAlmostEqual(got.path_support(ob.position[::2]),ob.position[1])
        for habitat,want in presets()['forest'].items():
            with self.subTest(habitat=habitat):
                src=forest();src['dressing'][0]['habitat']=habitat
                validate('worlds',[src])
                got=World(src)
                self.assertEqual([p.kind for p in got.dressing],want)
                self.assertTrue(all(p.position[1]==0 for p in got.dressing))

    def test_stable_by_world_not_camera_and_inventory_explains_each(self):
        src=locations()[2]
        world=World(src); clone=World(deepcopy(src))
        self.assertEqual(world.dressing,clone.dressing)
        receipt=inventory({src['id']:src})
        self.assertEqual(len(receipt[src['id']]),3)
        self.assertTrue(all(row['reason'] and row['detail'] and row['building']=='rumah'
                         for row in receipt[src['id']]))
        first=world.dressing[0]
        different=deepcopy(src)
        different['dressing'][0]['items']=[{'kind':'bound_mat','offset':[.11,.12]},
                                            {'kind':'paneled_chest'}]
        new=World(different)
        xx,_,zz=first.building.point(.11,0,.12); x,z=first.position[::2]
        self.assertAlmostEqual(new.dressing[0].position[0]-x,xx-first.building.x)
        self.assertAlmostEqual(new.dressing[0].position[2]-z,zz-first.building.z)

    def test_rejects_wrong_place_or_floating_wall_mount(self):
        src=forest();src['dressing'][0]['habitat']='dry'
        src['dressing'][0]['items']=[{'kind':'fallen_log'},{'kind':'lichen_stone'}]
        with self.assertRaisesRegex(ValueError,'does not fit'):
            World(src)
        src=locations()[0];src['dressing'][0]['building']='missing'
        with self.assertRaisesRegex(ValueError,'needs a stilt_house'):
            World(src)
        src=locations()[0];src['dressing'][0]['items']=[{'kind':'cloth_peg','offset':[0,.051]},{'kind':'reed_basket'}]
        with self.assertRaisesRegex(ValueError,'only move along'):
            World(src)

    def test_rejects_stair_door_and_public_trail_blockers(self):
        src=locations()[1]
        src['dressing'][1]['items']=[{'kind':'porch_plant','offset':[1.90,0.]},
                                     {'kind':'reed_tray'}]
        with self.assertRaisesRegex(ValueError,'stair/door'):
            World(src)
        src=locations()[0]
        src['dressing'][0]['items']=[{'kind':'reed_basket','offset':[-1.63,-3.32]},{'kind':'cloth_peg'}]
        with self.assertRaisesRegex(ValueError,'interior door approach'):
            World(src)
        src=forest()
        src['dressing'][0]['items']=[{'kind':'fallen_log','offset':[-1.48,0.]},{'kind':'fern'}]
        with self.assertRaisesRegex(ValueError,'marked path'):
            World(src)

    def test_no_moving_actor_or_tracking_camera_through_props(self):
        src=locations()
        w=World(src[-1]); shot=deepcopy(shots(src)[-1])
        check_shot(w,shot,{'dara':CAST[0]})
        px,py,pz=w.dressing[0].position
        actor=shot['actors'][0]
        actor['path']=[dict(t=0.,at=[px-1,pz]),dict(t=1.12,at=[px+1,pz])]
        with self.assertRaisesRegex(ValueError,'acting path crosses dressing'):
            check_shot(w,shot,{'dara':CAST[0]})
        shot['actors']=[]
        shot['camera'][0]['eye']=[px-1,py+.2,pz]
        shot['camera'][1]['eye']=[px+1,py+.2,pz]
        with self.assertRaisesRegex(ValueError,'camera path enters dressing'):
            check_shot(w,shot,{'dara':CAST[0]})

    def test_solid_mesh_conflicts_and_no_duplicates(self):
        source=locations()[1];before=World(source)
        item=next(p for p in before.dressing if p.kind=='low_shelf')
        source['objects'].append(dict(id='sofa',kind='bench',at=item.position[::2],dimensions=[1.,.51,.45]))
        with self.assertRaisesRegex(ValueError,'existing scenery sofa'):
            World(source)
        src=locations()[1];src['dressing'][0]['items']=[{'kind':'woven_mat'},{'kind':'woven_mat'}]
        with self.assertRaisesRegex(ValueError,'repeat neither kind'):
            World(src)

    def test_interior_prop_does_not_bleed_through_house_when_viewed_from_rear(self):
        src=locations()[0];plain=deepcopy(src);plain.pop('dressing')
        setting={'width':270,'height':480,'palette':'rimba_day','captions':'off'}
        old=Renderer(setting,{},{plain['id']:plain})
        new=Renderer(setting,{},{src['id']:src})
        shotspec=shots(locations())[1]
        shotspec['camera'][0]['eye']=[0.,2.10,18.]
        shotspec['camera'][0]['look']=[0.,1.94,12.]
        self.assertIsNone(ImageChops.difference(old.frame(shotspec,0.,0.),new.frame(shotspec,0.,0.)).getbbox())
        w=World(src)
        prop=w.dressing[1]
        shotspec['camera']=setup(src,1,(-1.5,1.86,-6.4),(-1.4,1.86,-6.3),ext=True)
        camera=Camera.at(270,480,shotspec['camera'],0.)
        self.assertEqual(visibility(prop,camera,None),'door')
        # Use a deliberately readable position on a parallel shot (not opening dressing)
        # to prove changed pixels are actually constrained to the door aperture.
        src['dressing'][0]['items']=[{'kind':'reed_basket','offset':[-1.50,-.30]},
                                      {'kind':'cloth_peg'}]
        new=Renderer(setting,{},{src['id']:src});prop=next(p for p in new.worlds[src['id']].dressing if p.kind=='reed_basket')
        shotspec['camera']=setup(src,1,(0.,1.7,-6.3),(0.,1.7,-6.3),ext=True)
        camera=Camera.at(270,480,shotspec['camera'],0.)
        aperture=Image.new('1',(270,480));ImageDraw.Draw(aperture).polygon(doorway_mask_points(prop,camera),fill=1)
        delta=ImageChops.difference(old.frame(shotspec,0.,0.),new.frame(shotspec,0.,0.))
        self.assertIsNotNone(delta.getbbox())
        dark=Image.new('RGB',delta.size)
        self.assertIsNone(Image.composite(dark,delta,aperture).getbbox())

    def test_visible_full_runtime_effect_and_controls_not_fixed_to_demo(self):
        project={'width':270,'height':480,'palette':'rimba_day','captions':'off'}
        cst={CAST[0]['id']:CAST[0]}
        worlds=locations()
        for s in shots(worlds):
            src=next(w for w in worlds if w['id']==s['world'])
            plain=deepcopy(src);plain.pop('dressing')
            old=Renderer(project,cst,{src['id']:plain})
            new=Renderer(project,cst,{src['id']:src})
            q=s['duration']*.54
            self.assertIsNotNone(ImageChops.difference(old.frame(s,q,q),new.frame(s,q,q)).getbbox(),s['id'])
        d=World(locations()[0]).decks[0]
        camera=Camera(240,424,(0,1.83,7),(0,1.28,14),.42,.47)
        art=Image.new('RGB',(240,424))
        pal=new.palettes['rimba_day']
        for k in ITEMS:
            with self.subTest(mesh=k):
                img=art.copy()
                dressing_art.paint(ImageDraw.Draw(img),camera,pal,Prop(k,k,'room','example','rehearsal',(0.,1.,12.),0.,d))
                self.assertIsNotNone(img.getbbox(),k)
