"""Shared schema, skeleton, layer, continuity and action regressions."""
import tempfile
from copy import deepcopy
from math import dist
from pathlib import Path
from unittest import TestCase,mock

from PIL import Image
from examples.character_studio import data,event,orbit
from kampung import character_art,character_v2,facing,model,performance,speech
from kampung.actor import ACTIONS
from kampung.camera import Camera
from kampung.cli import init
from kampung.poses import MOTIONS,SEAT,BED,Support
from kampung.style import palette
from kampung.three_illustration import draw_hybrid
from kampung.world import World
from kampung.zoom import view


class MatureActor(TestCase):
    def setUp(self):
        self.p,self.cast,self.worlds,self.t,self.words=data()
        self.people={r['id']:r for r in self.cast}
        self.studio=World(self.worlds[1])
        self.rana=self.people['rana']

    def file(self,ep):
        init(ep)
        for k,v in zip(('project','cast','worlds','treatment','dialogue'),
                       (self.p,self.cast,self.worlds,self.t,self.words)):
            model.write(ep/(k+'.json'),v)
        (ep/'story.md').write_text('# Two cameras, one path\nContinuous performance audit.')

    def test_actual_plan_validates_cues_and_link(self):
        with tempfile.TemporaryDirectory() as td:
            ep=Path(td)/'fresh';self.file(ep)
            r=model.plan(ep)
            p,cast,wr,tr=model.load(ep)
            self.assertGreater(r['frames'],240)
            saved=tr['shots']
            left,right=saved[1:3]
            a,b=left['actors'][0],right['actors'][0]
            self.assertNotIn('_performance',model.json_read(ep/'treatment.json')['shots'][1]['actors'][0])
            self.assertIs(a['_performance'][0],b['_performance'][0])
            w=World(wr[left['world']])
            c=view(360,640,left,1.5,w,cast);d=view(360,640,right,0,w,cast)
            x=character_art.joints(w,self.rana,a,1.5,c)[0];y=character_art.joints(w,self.rana,b,0.,d)[0]
            for key in ('hip','feet','hands','head','perception'):
                self.assertEqual(x[key],y[key])
            track=speech.prepare(ep,p,cast,wr,tr)
            self.assertNotEqual(track.sample('jawab','rana',.33),track.sample('jawab','rana',.77))
            self.assertEqual(track.sample('jawab','ika',.33),(0.,1.,0.,0.))

    def test_reject_cut_teleport_and_performances_without_matching_pose(self):
        q=deepcopy(self.t);q['shots'][2]['actors'][0]['path'][0]['at'][0]+=.20
        with self.assertRaisesRegex(ValueError,'do not match'):performance.compile_links(q,self.people,24)
        q=deepcopy(self.t);q['shots'][2]['actors'][0]['acting'][0]['act']='hold'
        with self.assertRaisesRegex(ValueError,'same action'):performance.compile_links(q,self.people,24)
        q=deepcopy(self.t);q['shots'][2]['actors'][0]['expression_keys'][0]['mood']='focused'
        with self.assertRaisesRegex(ValueError,'match mood'):performance.compile_links(q,self.people,24)

    def test_yaw_not_two_overlay_mattes(self):
        for angle in (0.,45.,90.,135.,180.,-45.):
            c=Camera.at(360,640,[orbit(0,0,5.,1.18,angle)],0)
            a=dict(id='rana',path=[dict(t=0,at=[0.,5.])],acting=[event(0,'idle')],heading=0.,contact='terrain')
            with mock.patch('kampung.character_art.draw',wraps=character_art.draw) as draw:
                q=draw_hybrid(self.studio,self.rana,a,c,palette('rimba_day'),.23)
            self.assertEqual(draw.call_count,1)
            self.assertTrue(q['ink'] and q['depthMap'] and q['shadow'])
            self.assertAlmostEqual(facing.wrap(character_art.joints(self.studio,self.rana,a,.23,c)[0]['head_angle']-angle),0.)

    def test_original_actions_render_on_both_rigs(self):
        domain=set(ACTIONS)|MOTIONS|{'turn'}
        renders=set()
        for name in sorted(domain):
            ob=next((o for o in self.studio.objects.values() if o['kind']==('bench' if name in SEAT else 'bed')),None)
            stage=Support.create(ob,self.studio) if name in SEAT|BED else None
            x,z=stage.contact_mark if stage else (0.,5.)
            a=dict(id='rana',path=[dict(t=0,at=[x,z])],acting=[event(0,name)],heading=0.,contact='terrain')
            if name=='turn':a['acting'][0].update(turn_to=80.,turn_seconds=1.04)
            if stage:a['acting'][0]['target']=ob['id']
            if name=='walk':a['path'].append(dict(t=2.,at=[x,z+1.8]))
            c=Camera.at(270,480,[orbit(0,x,z,1.28,62.,3.4,.58)],0.)
            t=.39
            for design in (self.rana,{k:v for k,v in self.rana.items() if k!='illustration'}):
                p=Image.new('RGBA',(270,480))
                q=character_art.draw(p,c,palette('rimba_day'),self.studio,design,a,t,layers=True)
                self.assertTrue(q and any(stamp.getbbox() for stamp,*_ in q[1]),name)
                self.assertGreater(sum(1 for x in q[2]['feet'] if c.point(x)),0)
                for i in range(2):
                    self.assertLessEqual(dist(q[2]['shoulders'][i],q[2]['hands'][i]),.308*self.rana['height'])
                renders.add(name)
        self.assertEqual(renders,domain)

    def test_planted_gait_and_run_are_distinct(self):
        s=self.t['shots'][5]
        c=Camera.at(360,640,s['camera'],.62)
        a=s['actors'][0]
        seen_air=False;seen_plant=False;seen_motion=False
        for frame in range(3,36):
            t=frame/24;q=character_art.joints(self.studio,self.people['ika'],a,t,c)[0]
            self.assertTrue(all(y>=self.studio.path_support((x,z))-.002 for (x,_,z),y in zip(q['feet'],q['heel_y'])))
            self.assertLessEqual(dist(q['hips'][0],q['feet'][0]),.467*self.people['ika']['height'])
            seen_air |= not any(q['planted'])
            seen_plant |= any(q['planted'])
            seen_motion |= max(q['heel_y'])>.09
            walk=deepcopy(a);walk['acting'][0]['act']='walk'
            other=character_art.joints(self.studio,self.people['ika'],walk,t,c)[0]
            self.assertNotEqual(q['feet'],other['feet'])
        self.assertTrue(seen_air and seen_plant and seen_motion)

    def test_expression_interpolation_and_schema_guards(self):
        keys=[dict(t=0,mood='neutral'),dict(t=1,mood='concerned',strength=.75,gaze=.65)]
        mid=character_v2.perception(keys,.5)
        self.assertAlmostEqual(mid[-1],.325)
        self.assertGreater(mid[1],0.)
        a=self.t['shots'][1]['actors'][0]
        a['expression_keys'][1]['t']=.03
        with self.assertRaisesRegex(ValueError,'ordered'):facing.check_actor(self.t['shots'][1],a,self.rana,self.studio)
        old=deepcopy(self.rana);old.pop('illustration')
        with self.assertRaisesRegex(ValueError,'organic_v2'):facing.check_actor(self.t['shots'][1],a,old,self.studio)
        bad=deepcopy(self.rana);bad['illustration']['version']='external_svg'
        with self.assertRaises(ValueError):model.validate('cast',[bad])
        bad=deepcopy(self.rana);bad['rig']='legacy'
        with self.assertRaises(ValueError):model.validate('cast',[bad])
