"""Regression coverage for the optional renderer and its first-person camera."""
from copy import deepcopy
import os
import unittest

from PIL import ImageChops

from examples.demo import CAST, WORLD, S
from kampung.model import validate
from kampung.render import Renderer
from kampung.style import ROOT, json_read
from kampung.three_backend import check_slice
from kampung.world import World


def pov_cut():
    """Same geography and edit for legacy/Three native comparison."""
    cast = deepcopy(CAST)
    for design in cast:
        design.update(rig='illustrated', face_shape='oval')
    wide = deepcopy(S[0])
    wide.update(duration=1.25, captions=[])
    wide['camera'][-1]['t'] = 1.25
    walker = wide['actors'][0]
    walker.update(heading=0, contact='terrain')
    walker['path'][-1].update(t=1.25, at=[.02, 7.65])
    pov = deepcopy(S[1])
    pov.update(id='mata_sari', duration=1.25, focus='bayu', captions=[],
               pov=dict(observer='sari', intent='Sari sees Bayu on the same narrow path.'))
    pov['camera'][-1]['t'] = 1.25
    pov['actors'][0].update(heading=0, contact='terrain', path=[dict(t=0, at=[.02,7.65])],
                            acting=[dict(t=0, act='idle', face='rear')])
    pov['actors'][1]['acting'] = [dict(t=0, act='look', face='front')]
    for shot in (wide, pov):
        shot['actors'][1]['heading'] = 180
    return cast, deepcopy(WORLD), [wide, pov]


class ThreeBackendTests(unittest.TestCase):
    def test_opt_in_and_unsupported_world(self):
        project = json_read(ROOT/'configs/campaign.json')
        cast, worlds, shots = pov_cut()
        people = {d['id']: d for d in cast}
        places = {w['id']: w for w in worlds}
        with Renderer(project, people, places) as default:
            self.assertIsNone(default.three)
        project['renderer'] = 'threejs'
        validate('project', project)
        with Renderer(project, people, places) as selected:
            self.assertIsNotNone(selected.three)
        world = World(worlds[0])
        check_slice(shots[0], world, people, None)
        world.data['unknown_feature'] = {}
        with self.assertRaisesRegex(ValueError, 'unknown_feature'):
            check_slice(shots[0], world, people, None)

    @unittest.skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'), 'optional Chromium/WebGL2 render')
    def test_render_seeks_across_pov_cut(self):
        project = {**json_read(ROOT/'configs/campaign.json'), 'renderer':'threejs'}
        cast, worlds, (wide, pov) = pov_cut()
        with Renderer(project, {d['id']:d for d in cast}, {w['id']:w for w in worlds}) as renderer:
            def frame(shot, t, start):
                return renderer.frame(shot, t, start+t, (180,320))
            first = frame(wide, .9, 0)
            eye = frame(pov, .6, wide['duration'])
            self.assertEqual(eye.size, (180,320))
            self.assertIsNotNone(ImageChops.difference(first, eye).getbbox())
            self.assertIsNone(ImageChops.difference(first, frame(wide,.9,0)).getbbox())
