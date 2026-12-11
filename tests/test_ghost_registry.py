"""Offline provenance, extensibility, exposure and actual apparition art."""
from copy import deepcopy
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from PIL import Image,ImageChops
from kampung import ghost,ghost_stage,model
from kampung.ghost_registry import Registry,provenance,state_recipe
from kampung.three_backend import apparition
from kampung.style import ROOT,json_read,palette
from kampung.world import World
from kampung.zoom import view


def local():
    return json_read(ROOT/'templates/ghost-species-fictional.example.json')


def line(id='bayang',preset='kuyang'):
    return dict(id=id,preset=preset,name='Bayang',role='Technical sample for a measured studio silhouette.')


class GhostLibrary(TestCase):
    def setUp(self):self.r=Registry.load()

    def test_exact_routing_without_cultural_guessing(self):
        checks=[
            ('POCONG',None,None,'existing_species'),
            ('Rambut Panjang',None,None,'existing_species'),
            ('Pocong Tudung Rapat',None,None,'family_variant'),
            ('Kuyang','Kalimantan Selatan',None,'existing_species'),
            ('Kuyang','Bali',None,'research_required'),
            ('Kuyang','Kalimantan Barat',None,'research_required'),
            ('Palasik',None,None,'research_required'),
            ('Palasik',None,'detached_head','derivable'),
            ('Kuntilanak',None,None,'research_required'),
        ]
        for name,region,form,status in checks:
            with self.subTest(name=name,region=region,shape_hint=form):
                self.assertEqual(self.r.lookup(name,region,form)['classification'],status)
        self.assertEqual(self.r.lookup('Palasik',form='detached_head')['candidates_removed_for_region'],[])

    def test_episode_profile_compile_identity_and_ambiguous_aliases(self):
        with TemporaryDirectory() as td:
            root=Path(td);p=root/'ghost-species.json';doc=local()
            q=deepcopy(doc['profiles'][0]);q.update(id='kabut_kedua',name='Kabut Kedua',aliases=['Penunggu Ranting'],
                    region_tags=['a fictional second grove'])
            # Same surface description deliberately means the label is ambiguous;
            # no result is selected merely because one match was registered first.
            model.write(p,{'schema_version':1,'profiles':[doc['profiles'][0],q]})
            r=Registry.load(root)
            self.assertEqual(r.lookup('Penunggu Ranting')['classification'],'ambiguous')
            self.assertEqual(r.lookup('Penunggu Ranting','a fictional second grove')['profile']['id'],'kabut_kedua')
            c,_=ghost.build_cast(dict(schema_version=1,ghosts=[line(preset='penunggu_ranting')]),r)
            r.verify_cast({'bayang':c[0]})
            self.assertEqual(c[0]['ghost']['modules']['trail'],'mist')
            doc['profiles'][0]['summary']+=' This base description changed.'
            model.write(p,doc)
            with self.assertRaisesRegex(ValueError,'recompile'):Registry.load(root).verify_cast({'bayang':c[0]})
            doc['profiles'][0]['id']='kuyang'
            model.write(p,doc)
            with self.assertRaisesRegex(ValueError,'cannot replace'):Registry.load(root)

    def test_provenance_checks_and_provisional_best_fit(self):
        k=deepcopy(self.r.rows['kuyang'])
        k['claims'][0]['sources']=['obeng']
        with self.assertRaisesRegex(ValueError,'two works'):provenance(k)
        k['status']='provisional'
        self.assertGreater(provenance(k)['attested'],0)
        k['claims'][0]['sources']=['invented']
        with self.assertRaisesRegex(ValueError,'unknown supporting'):provenance(k)
        k=deepcopy(self.r.rows['kuyang'])
        k['sources'][1]['work']=k['sources'][0]['work']
        with self.assertRaisesRegex(ValueError,'repeated work'):provenance(k)
        k=deepcopy(self.r.rows['kuyang']);k['kind']='species'
        for s in k['sources']:s['kind']='academic_context'
        with self.assertRaisesRegex(ValueError,'directly consulted'):provenance(k)
        with TemporaryDirectory() as td:
            d=local();d['profiles'][0]['art']['ghost']['modules']['trail']='remote-svg'
            model.write(Path(td)/'ghost-species.json',d)
            with self.assertRaises(ValueError):Registry.load(Path(td))

    def test_variants_and_legacy_cast_are_independent(self):
        old=json_read(ROOT/'configs'/'ghost-presets.json')
        for p in old:
            a,_=ghost.build_cast(dict(schema_version=1,ghosts=[line(preset=p)]),self.r)
            self.assertEqual(a[0]['ghost'],old[p]['ghost'])
        v,_=ghost.build_cast(dict(schema_version=1,ghosts=[line(preset='pocong_tudung_rapat')]),self.r)
        d=v[0]['ghost']; self.assertEqual(d['form'],'bound_shroud')
        self.assertEqual((d['motion'],d['cover'],d['eyes']),('still','narrow','veiled'))
        self.assertNotIn('lift_m',d)
        self.assertEqual(self.r.art['pocong']['ghost'],old['pocong']['ghost'])

    def test_states_match_existing_timeline_constraints(self):
        p=self.r.rows['kuyang']; design=dict(self.r.art['kuyang'],id='k',rig='apparition')
        a=dict(id='k',heading=180.,path=[dict(t=0,at=[0,6])],acting=[dict(t=0,act='idle',face='front')])
        for mode in ('hidden','faint','partial','soft','distant','full','close','threat','fade'):
            st=state_recipe(p,mode,0.,1.13)
            ghost_stage.check({'id':'shot','duration':2.},dict(a,apparition=st['apparition']),design,24)
        hint=state_recipe(p,'soft',.3,1.)['apparition']
        fade=state_recipe(p,'fade',.3,1.47)['apparition']
        hk=dict(a,apparition=hint); fk=dict(a,apparition=fade)
        self.assertFalse(ghost_stage.presentation(hk,.25,True)[0])
        self.assertEqual(ghost_stage.presentation(hk,.70,True),(True,'edge_left',.52))
        self.assertEqual(ghost_stage.presentation(fk,.62,True),(True,None,1.))
        self.assertLess(ghost_stage.presentation(fk,1.33,True)[2],1.)
        self.assertFalse(ghost_stage.presentation(fk,1.5,True)[0])
        with self.assertRaisesRegex(ValueError,'1.25'):state_recipe(p,'soft',.1,1.7)
        with self.assertRaisesRegex(ValueError,'after|reveal'):state_recipe(p,'fade',.1,.79)
        with self.assertRaises(ValueError):ghost_stage.check({'id':'s','duration':2},dict(a,apparition={**fade,'soft_glimpse':True}),design,24)

    def test_detached_actual_art_shape_motion_and_filtered_face(self):
        p=self.r.rows['kuyang']; design=dict(self.r.art['kuyang'],id='v',rig='apparition')
        cast={'v':design}
        world=World(dict(id='w',extent=32.,objects=[],wind=0.))
        a=dict(id='v',heading=180.,path=[dict(t=0.,at=[-.24,7.]),dict(t=1.43,at=[.31,7.],ease='smooth')],
               acting=[dict(t=0.,act='haunt',face='front')])
        s=dict(id='s',world='w',camera=[dict(t=0,eye=[0.,1.56,4.],look=[0.,1.50,7.],lens=.8)])
        s['duration']=2.
        ghost.verify(s,a,design,world,24)
        c=view(360,640,s,.75,world,cast,.75)
        hint=state_recipe(p,'soft',.25,1.34)['apparition']
        full=state_recipe(p,'full',.25,1.34)['apparition']
        g0=ghost.anchors(world,design,a,.1,.1);g1=ghost.anchors(world,design,a,1.31,1.31)
        self.assertGreater(g1['base'][0]-g0['base'][0],.45)
        empty=apparition(world,design,dict(a,apparition={'stage':'hidden'}),c,palette('rimba_day'),.75,.75,True)
        self.assertIsNone(empty)
        f=apparition(world,design,dict(a,apparition=full),c,palette('rimba_day'),.75,.75,True)
        h=apparition(world,design,dict(a,apparition=hint),c,palette('rimba_day'),.75,.75,True)
        import base64
        from io import BytesIO
        unpack=lambda row:Image.open(BytesIO(base64.b64decode(row['art']))).convert('RGBA')
        f,h=map(unpack,(f,h))
        self.assertLess(len({pixel[:3] for pixel in h.getdata() if pixel[3]>15}),4)
        self.assertGreater(len({pixel[:3] for pixel in f.getdata() if pixel[3]>150}),10)
        self.assertLess(h.getchannel('A').getextrema()[1],145)
        self.assertGreater(g1['base'][1]-g1['ground'][1],1.)


    @skipUnless(os.environ.get('KITKAMPUNG_TEST_WEBGL')=='1','requires local Chromium WebGL2')
    def test_native_detached_plate_does_not_crop_the_generated_trail(self):
        from kampung.render import Renderer
        design=dict(self.r.art['kuyang'],id='v',rig='apparition')
        cast={'v':design};raw=dict(id='w',extent=32.,objects=[],wind=0.)
        a=dict(id='v',heading=180.,path=[dict(t=0.,at=[0.,7.])],
               acting=[dict(t=0.,act='idle',face='front')])
        shot=dict(id='s',world='w',duration=2.,type='reveal',actors=[a],
                  camera=[dict(t=0,eye=[0.,1.48,4.],look=[0.,1.45,7.],lens=.90,anchor=.48)])
        palette_name='late_dusk'
        project=dict(width=360,height=640,palette=palette_name,fps=24,captions='off',
                     renderer='threejs',script_gate='cinematic')
        frame=.70; world=World(raw)
        c=view(360,640,shot,frame,world,cast,frame)
        anc=ghost.anchors(world,design,a,frame,frame)
        start=c.point(anc['crown'])[1];end=c.point(anc['base'])[1]
        with Renderer(project,cast,{'w':raw}) as render:
            a['apparition']={'stage':'hidden'}
            empty=render.frame(shot,frame,frame)
            a['apparition']={'stage':'reveal','start':0.,'end':1.7,'entry':'cut'}
            shape=render.frame(shot,frame,frame)
        left,top,right,bottom=ImageChops.difference(shape,empty).getbbox()
        self.assertLess(abs(top-start),12.)
        self.assertGreater(bottom,start+.85*(end-start))
        self.assertLess(bottom,end+5.)
