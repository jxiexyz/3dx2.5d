"""Setting contracts through source loading, render, and normal camera review."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import ImageChops
from examples.bilik_story import world as build_home, plots, CAST
from kampung import place
from kampung.camera import Camera
from kampung.cli import init
from kampung.model import load, validate, write
from kampung.render import Renderer
from kampung.style import json_read, ROOT
from kampung.world import World

RIDGE=dict(id='gunung',crest=[[-17,2,44],[-8,5,46],[0,11,47],[8,7,53],[24,1,58]])
SHELF=dict(outline=[[-6,-3],[6,-3],[6,16],[-6,16]],drop=8,skirt=4)
PATH=dict(id='jalan',points=[[0,1],[0,8],[1,11]],width=1.4,rise=.055)
ROCK=dict(id='singkap',kind='outcrop',at=[3,7],dimensions=[1.4,1.1,.78],yaw=25,seed=8)

def mountain():
    data=dict(id='jalur',setting=dict(context='mountain',landmark='gunung',
         route=['jalan'],cues=['singkap'],shelf=deepcopy(SHELF),ridges=[deepcopy(RIDGE)]),
         paths=[deepcopy(PATH)],objects=[deepcopy(ROCK)])
    validate('worlds',[data]);place.check(data)
    return data

def lens(side=0):
    return [dict(t=0.,eye=[side,2.6,0.],look=[side,1.25,9.],lens=.50,anchor=.47)]

def shot(world='jalur',camera=None,kind='establish',actors=None):
    return dict(id='est',name='Set rehearsal',type=kind,duration=2.,
                world=world,camera=camera or lens(),actors=actors or [],beat='Hold the actual place.',captions=[])

def walk(keys):
    return [dict(id='ari',path=[dict(t=t,at=p) for t,p in keys])]

class PlaceTests(unittest.TestCase):
    def test_refs_semantic_guard_and_auditable_custom(self):
        w=mountain()
        w['setting'].update(landmark='absent')
        with self.assertRaisesRegex(ValueError,'existing landmark'):place.check(w)
        w['setting'].update(landmark='singkap',cues=[],context='home')
        with self.assertRaisesRegex(ValueError,'does not establish home'):place.check(w)
        w['setting'].update(context='custom')
        place.check(w)
        w['setting'].update(route=['singkap'])
        with self.assertRaisesRegex(ValueError,'authored path'):place.check(w)
        w['setting'].pop('route')
        w['setting'].update(cues=['singkap'])
        with self.assertRaisesRegex(ValueError,'distinct existing'):place.check(w)
        w['setting'].update(cues=['a','b','c','d'])
        with self.assertRaises(ValueError):validate('worlds',[w])

    def test_ridge_join_and_projection(self):
        w=mountain();r=w['setting']['ridges'][0]
        polys=place.ridge_mesh(r,-8.)
        self.assertEqual(polys[0][0][1],-8.)
        self.assertEqual(polys[-1][1][1],-8.)
        self.assertEqual(polys[0][1],polys[1][0])
        a=Camera.at(1080,1920,lens(),0.); b=Camera.at(1080,1920,lens(.8),0.)
        cx=lambda c,q:c.point(q)[0]
        self.assertGreater(abs(cx(a,(0,.05,8))-cx(b,(0,.05,8))),
                           abs(cx(a,r['crest'][2])-cx(b,r['crest'][2]))*4)
        r['crest'][1][0]=9
        with self.assertRaisesRegex(ValueError,'must increase'):place.check(w)

    def test_shelf_rejects_bad_ground_placements(self):
        w=mountain(); outline=w['setting']['shelf']['outline']
        w['setting']['shelf']['outline']=[outline[i] for i in (0,2,1,3)]
        with self.assertRaisesRegex(ValueError,'simple convex'):place.check(w)
        w['setting']['shelf']['outline']=outline
        w['paths'][0]['points'][-1]=[5.72,12.]
        with self.assertRaisesRegex(ValueError,'wider than its solid shelf'):place.check(w)
        w['paths']=[deepcopy(PATH)]
        w['objects'][0]['at']=[5.83,8.]
        with self.assertRaisesRegex(ValueError,'footprint overhangs'):place.check(w)
        bad=shot(actors=walk([(0.,[0.,1.]),(1.9,[6.3,10.])]))
        with self.assertRaisesRegex(ValueError,'outside the solid shelf'):place.validate_shot(World(mountain()),bad)

    def test_ground_contact_unchanged_and_rock_is_not_a_walkable_decal(self):
        w=mountain(); model=World(w)
        old=deepcopy(w);old.pop('setting')
        self.assertEqual(model.path_support([0.,4.]),World(old).path_support([0.,4.]))
        blocked=shot(actors=walk([(0.,[2.,7.]),(1.9,[4.,7.])]))
        with self.assertRaisesRegex(ValueError,'crosses solid outcrop'):place.validate_shot(model,blocked)
        place.validate_shot(model,shot(actors=walk([(0.,[0.,1.]),(1.9,[.18,6.4])])))

    def test_authored_home_route_meets_real_bottom_tread(self):
        h=build_home()
        h['setting']={'context':'home','landmark':'rumah_bilik','route':['jalan']}
        place.check(h)
        h['paths'][0]['points']=[[-3.,6.],[-1.2,6.],[-.8,6.]]
        with self.assertRaisesRegex(ValueError,'does not meet .* stairs'):place.check(h)

    def test_camera_review_flags_offscreen_and_does_not_force_interior_exterior(self):
        model=World(mountain())
        self.assertEqual(place.concerns(model,shot(),{},0.),[])
        reverse=lens()
        reverse[0].update(eye=[0.,2.,-2.],look=[0.,1.,-8.])
        errs=place.concerns(model,shot(camera=reverse),{},0.)
        self.assertEqual({k for k,_ in errs},{'PLACE_LANDMARK_OFF_FRAME','PLACE_ROUTE_OFF_FRAME'})
        model=World({**build_home(),'setting':{'context':'home','landmark':'rumah_bilik'}})
        indoors=deepcopy(plots()[3]);indoors['type']='wide'
        self.assertEqual(place.concerns(model,indoors,{'sita':{'height':1.56}},0.),[])
        # Intentional inserts/reactions need not show a landmark.
        self.assertEqual(place.concerns(World(mountain()),shot(kind='insert',camera=reverse),{},0.),[])

    def test_actual_render_stable_through_angle_and_enabled_only_by_data(self):
        w=mountain(); old=deepcopy(w);old.pop('setting')
        p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_night'
        def make(data,ch):return Renderer(p,{}, {'jalur':data}).frame(ch,1.,1.,(180,320))
        a=make(w,shot());b=make(old,shot())
        self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
        self.assertEqual(a.tobytes(),make(w,shot()).tobytes())
        left=make(w,shot(camera=lens(-1.5)));right=make(w,shot(camera=lens(1.5)))
        self.assertNotEqual(left.tobytes(),right.tobytes())
        # A shell is still rendered by the normal Bilik pipeline, not replaced by the new scenery.
        h=build_home();home=deepcopy(h);home['setting']={'context':'home','landmark':'rumah_bilik','cues':['pelita_dalam']}
        s=plots()[-1]   # no actor; same sealed inside camera
        r=lambda data:Renderer(p,{}, {s['world']:data}).frame(s,.6,.6,(180,320))
        box=(65,88,106,126)
        self.assertEqual(r(home).crop(box).tobytes(),r(h).crop(box).tobytes())

    def test_init_to_plan_load_rejects_invalid_asset(self):
        with TemporaryDirectory() as tmp:
            ep=Path(tmp)/'a';init(ep)
            p=json_read(ROOT/'configs/campaign.json')
            write(ep/'project.json',p);write(ep/'cast.json',CAST)
            write(ep/'treatment.json',dict(shots=[shot()],audio=[]))
            (ep/'story.md').write_text('Set check')
            w=mountain()
            write(ep/'worlds.json',[w]);load(ep)
            w['setting']['landmark']='unknown'
            write(ep/'worlds.json',[w])
            with self.assertRaisesRegex(ValueError,'existing landmark'):load(ep)

if __name__=='__main__':
    unittest.main()
