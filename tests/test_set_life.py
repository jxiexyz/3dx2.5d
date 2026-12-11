"""World-clock set life: ordinary tracks, actual frame binding, no style changes."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from PIL import ImageChops

from examples import three_set_life as study
from kampung import components, contact_sheet, set_activity, set_life
from kampung.model import load, plan, write
from kampung.render import Renderer
from kampung.style import ROOT, json_read
from kampung.world import World


def seed(where, kind='depot', plain=False):
    write(where/'project.json',json_read(ROOT/'configs'/'campaign.json'))
    (where/'story.md').write_bytes((ROOT/'templates'/'empty'/'story.md').read_bytes())
    study.author(where,kind,plain=plain)
    return load(where)


class SetLifeTests(TestCase):
    def test_contact_and_component_clock_cross_cut_without_view_dependency(self):
        with TemporaryDirectory() as root:
            ep=Path(root)
            p,c,w,t=seed(ep)
            world=World(w['depot_galon'])
            a,=set_life.residents(world)
            how=a['gestures'][0]['socket']
            native=components.socket(world,how,0.)
            later=components.socket(world,how,2.7)
            self.assertAlmostEqual(later[0]-native[0],.28)
            self.assertEqual(later[1:],native[1:])
            for clock in (2.0,1.7,2.0,2.7):
                (_,targets),=set_life.frame(world,clock)
                self.assertEqual(targets[1],(components.socket(world,how,clock),1.))
            self.assertEqual(set_life.frame(world,3.25)[0][1],{})
            self.assertEqual([len(s['actors']) for s in t['shots']],[0,0])
            warns,report=set_activity.audit(p,c,w,t)
            self.assertFalse(warns)
            before,after=report['views'][:2]
            self.assertEqual(before['moments'][0]['episode_t'],0.)
            self.assertEqual(after['moments'][0]['episode_t'],46/24)
            self.assertEqual(after['moments'][0]['residents'][0]['contact'],[how])
            self.assertEqual(after['moments'][0]['residents'][0]['at_m'],before['moments'][0]['residents'][0]['at_m'])

    def test_routine_proof_marks_bind_to_existing_frame_plan(self):
        with TemporaryDirectory() as root:
            ep=Path(root)
            p,c,w,t=seed(ep)
            manifest=plan(ep)
            rr=contact_sheet.timing(p,t,manifest,proof=True)
            when={r['frame']:r for r in rr if any(m['kind']=='routine' for m in r['marks'])}
            self.assertEqual(sorted(when),[0,41,46,65])
            self.assertEqual(when[46]['local_s'],0.)
            self.assertEqual(len(contact_sheet.timing(p,t,manifest)),2)
            # This fits unrounded seconds but asks for a frame at/after the cut.
            t['shots'][0]['activity_view']['moments'][1]['t']=1.93
            write(ep/'treatment.json',t)
            with self.assertRaisesRegex(ValueError,'distinct ordered on-shot'):load(ep)

    def test_rejects_bad_duties_cuts_sockets_and_motion(self):
        with TemporaryDirectory() as root:
            ep=Path(root)
            p,c,w,t=seed(ep)
            raw=json_read(ep/'worlds.json')
            for mode,expected in (('socket','unknown component socket'),('reach','station contact out of reach'),
                    ('duplicate','distinct illustrated cast ID'),('path','moving path needs walk'),
                    ('jump','teleport'),('group','real use group'),('escaped_shift','starts at the placed origin')):
                with self.subTest(mode=mode):
                    worlds=deepcopy(raw)
                    treat=deepcopy(t)
                    a=worlds[0]['set_activity']['life']['residents'][0]
                    if mode=='socket':a['gestures'][0]['socket']['socket']='invented'
                    elif mode=='reach':a['path'][0]['at']=[-1.,7.92]
                    elif mode=='duplicate':
                        treat['shots'][0]['actors']=[{k:a[k] for k in ('id','heading','path','acting')}]
                    elif mode in ('path','jump'):
                        a['path'].append(dict(t=1.,at=[.40,7.9],ease='hold' if mode=='jump' else 'linear'))
                    elif mode=='group':a['group']='elsewhere'
                    elif mode=='escaped_shift':
                        next(i for i in worlds[0]['instances'] if i['id']=='galon_siap')['shift'][0]['at'][0]=.11
                    write(ep/'worlds.json',worlds)
                    write(ep/'treatment.json',treat)
                    with self.assertRaisesRegex(ValueError,expected):load(ep)

    def test_quiet_room_and_real_placement_with_no_required_motion_or_crowd(self):
        with TemporaryDirectory() as root:
            ep=Path(root)
            p,c,w,t=seed(ep,'reading')
            world=World(w['balai_baca'])
            self.assertEqual(set_life.residents(world),())
            self.assertEqual(t['shots'][0]['actors'],[])
            self.assertAlmostEqual(world.objects['rak_kembali']['_world_origin'][1],world.decks[0].floor)
            self.assertEqual(len(world.window_lights),1)
            flags,report=set_activity.audit(p,c,w,t)
            self.assertFalse(flags)
            self.assertFalse(report['views'][0]['life']['residents'])
            # Move a component-backed bookcase through the real interior shell.
            raw=json_read(ep/'worlds.json')
            next(x for x in raw[0]['instances'] if x['id']=='rak_kembali')['at']=[-2.28,1.77]
            write(ep/'worlds.json',raw)
            with self.assertRaisesRegex(ValueError,'intersects a wall'):load(ep)

    def test_supported_walking_path_and_one_fixed_world_facing(self):
        with TemporaryDirectory() as root:
            ep=Path(root)
            p,c,w,t=seed(ep)
            raw=json_read(ep/'worlds.json')
            a=raw[0]['set_activity']['life']['residents'][0]
            a['routine']='Walks the side approach to check the opening before the first order.'
            a['path']=[dict(t=0.,at=[2.26,5.1]),dict(t=2.0,at=[1.78,7.3],ease='smooth')]
            a['acting']=[dict(t=0.,act='walk',face='front'),dict(t=2.,act='idle',face='front')]
            a.pop('gestures')
            write(ep/'worlds.json',raw)
            p,c,w,t=load(ep)
            world=World(w['depot_galon'])
            q=set_life.residents(world)[0]
            self.assertEqual(q['contact'],'terrain')
            self.assertEqual(set_life.frame(world,1.5)[0][1],{})
            self.assertEqual(set_life.frame(world,3.)[0][0]['path'][-1]['at'],[1.78,7.3])

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'Requires local Chromium WebGL2')
    def test_actual_resident_and_shift_change_picture_seek_is_deterministic(self):
        with TemporaryDirectory() as root:
            live=Path(root)/'live';plain=Path(root)/'plain'
            p,c,w,t=seed(live)
            p0,c0,w0,t0=seed(plain,plain=True)
            at=46/24
            with Renderer(p,c,w,treatment=t) as engine:
                initial=engine.frame(t['shots'][1],0.,at,size=(270,480))
                final=engine.frame(t['shots'][1],.79,at+.79,size=(270,480))
                same=engine.frame(t['shots'][1],0.,at,size=(270,480))
            self.assertIsNotNone(ImageChops.difference(initial,final).getbbox())
            self.assertEqual(initial.tobytes(),same.tobytes())
            with Renderer(p0,c0,w0,treatment=t0) as engine:
                empty=engine.frame(t0['shots'][1],0.,at,size=(270,480))
            bbox=ImageChops.difference(initial,empty).getbbox()
            self.assertIsNotNone(bbox)
            self.assertGreater(bbox[3]-bbox[1],35)
            # No whole-frame, sky or lens treatment difference was introduced.
            self.assertGreater(bbox[1],100)
