import unittest
from PIL import Image
from kampung.camera import Camera
from kampung.composition import check_objects,transform
from kampung.runoff import front,surface


class Table:
    def path_support(self, at): return .46


class AnchoredWaterTests(unittest.TestCase):
    wet=[{'t':-1.,'at':[0.,.8,0.],'width':.035},
         {'t':1.,'at':[.10,.8,.01],'width':.04},
         {'t':3.,'at':[.26,.8,.02],'width':.032}]

    def test_water_advances_while_its_source_and_existing_wet_path_do_not_turn(self):
        a,b,c=[front(self.wet,t) for t in (0.,1.5,2.6)]
        self.assertEqual(a[0],b[0])
        self.assertEqual(b[:2],c[:2])
        self.assertLess(a[-1][0][0],b[-1][0][0])
        self.assertLess(b[-1][0][0],c[-1][0][0])
        self.assertEqual(c[-1][0][1],.8)

    def test_grain_translates_after_contact_without_rotating_or_lifting(self):
        world=Table(); o={'at':[-.04,8.91]}
        part={'offset_keys':[{'t':0.,'at':[0,0,0]},{'t':3.,'at':[0,0,0]},
                             {'t':3.3,'at':[.012,0,.002]}]}
        a=(.02,.821,.013);b=(.026,.822,.015)
        for src in (a,b):
            self.assertEqual(transform(world,o,src,part,2.99),transform(world,o,src,part,0.))
        coords=lambda t:[transform(world,o,p,part,t) for p in (a,b)]
        old,new=coords(3.),coords(4.)
        for k in range(3):
            self.assertAlmostEqual(old[1][k]-old[0][k],new[1][k]-new[0][k])
        self.assertAlmostEqual(new[0][1],old[0][1])
        self.assertAlmostEqual(new[0][0]-old[0][0],.012)

    def test_rendered_water_keeps_the_wood_visible_and_no_frame_reordering_changes_it(self):
        c=Camera(270,480,(0,1.55,.0),(.1,1.28,1.0),.58,.46)
        loc={'at':[0,1.]}
        world=Table()
        loc['runoff']=self.wet
        def render(at,colour):
            img=Image.new('RGB',(270,480),colour)
            surface(img,c,world,loc,at)
            return img
        base=(148,118,83)
        first=render(0.,base)
        later=render(2.,base)
        self.assertNotEqual(first.tobytes(),later.tobytes())
        self.assertEqual(render(0.,base).tobytes(),first.tobytes())
        pixel=tuple(round(k) for k in c.point((.077,1.26,1.008)))
        self.assertNotEqual(later.getpixel(pixel),base)
        self.assertNotEqual(render(2.,(112,89,73)).getpixel(pixel),later.getpixel(pixel))

    def test_reject_reverse_timing_and_in_place_advance(self):
        o={'id':'wet','kind':'authored','parts':[],'runoff':[self.wet[1],self.wet[0]]}
        with self.assertRaisesRegex(ValueError,'ordered'):
            check_objects([o])
        o['runoff']=[self.wet[0],dict(self.wet[0],t=2.)]
        with self.assertRaisesRegex(ValueError,'path'):
            check_objects([o])

    def test_public_rice_rehearsal_uses_both_approved_effects(self):
        from examples.tutup_kaleng import FPS, fixture
        from kampung.cut_sound import clock
        from kampung.model import validate
        _,w,t=fixture()
        validate("worlds",[w])
        stamps,final=clock(t["shots"],FPS)
        self.assertEqual(final,345)
        self.assertEqual(stamps["roof_leak"][:2],(144,24))
        self.assertEqual(stamps["drop"][0],264)
        objects={o["id"]:o for o in w["objects"]}
        water,grains,roof=(objects[k] for k in ("air_limpah","beras_lepas","tetes"))
        self.assertIn("runoff",water)
        self.assertIn("drip",roof)
        self.assertTrue(any(p.get("offset_keys") for p in grains["parts"]))
        self.assertTrue(all(p["kind"]=="polygon" and "turn" not in p for p in grains["parts"]))
        self.assertTrue(all("turn" not in p for p in water["parts"]+roof["parts"]))
