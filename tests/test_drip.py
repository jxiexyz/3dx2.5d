import math
import unittest
from PIL import Image
from kampung.camera import Camera
from kampung.composition import check_objects
from kampung.drip import GRAVITY, seconds, shape, state


class RoofDripTests(unittest.TestCase):
    def test_at_joint_before_physically_accelerating_contact(self):
        release, neck = 1.0, .023
        sample = lambda t: state(2.5, 1.4, release, .45, t, neck)
        self.assertIsNone(sample(.43))
        self.assertEqual(sample(.9)[:2], ("attached", 2.5))
        trace = [sample(release+dt)[1] for dt in (0, .1, .2, .3)]
        self.assertAlmostEqual(trace[0], 2.5-neck)
        self.assertAlmostEqual(trace[0]-trace[1], GRAVITY*.1**2/2)
        self.assertLess(trace[0]-trace[1], trace[1]-trace[2])
        self.assertLess(trace[1]-trace[2], trace[2]-trace[3])
        hit=release+seconds(2.5-neck-1.4)
        self.assertEqual(sample(hit+.01)[:2], ("contact", 1.4))

    def test_deterministic_and_translucent_contact_after_fall(self):
        cam=Camera(360,640,(0.,1.7,0.),(0.,1.75,1.),.51,.5)
        spec={"release":1.,"build":.4,"radius":.009}
        def frame(t, color):
            im=Image.new("RGB",(360,640),color)
            shape(im,cam,(0.,2.15,1.3),1.4,spec,t)
            return im
        base=(128,133,115)
        self.assertEqual(set(frame(.5,base).getdata()),{base})
        self.assertEqual(set(frame(5.,base).getdata()),{base})
        self.assertNotEqual(frame(1.18,base).tobytes(),frame(1.31,base).tobytes())
        im=frame(1.62,base)
        self.assertEqual(im.tobytes(),frame(1.62,base).tobytes())
        color_below=frame(1.62,(80,80,161))
        center=tuple(round(x) for x in cam.point((0.,1.4005,1.3)))
        self.assertNotEqual(im.getpixel(center),base)
        self.assertNotEqual(im.getpixel(center),color_below.getpixel(center))

    def test_reject_inverted_surface_time_and_unattached_kind(self):
        base=[dict(id="roof",kind="authored",parts=[],
                   drip=dict(source=[0.,2.,0.],surface=1.,release=2.,build=.8))]
        check_objects(base)
        base[0]["drip"]["surface"]=2.12
        with self.assertRaisesRegex(ValueError,"fall"):
            check_objects(base)
        base[0]["kind"]="tree"
        with self.assertRaisesRegex(ValueError,"authored"):
            check_objects(base)
