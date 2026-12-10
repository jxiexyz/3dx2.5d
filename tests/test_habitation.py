"""The ordinary managed CLI rejects a village represented by one building."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from unittest.mock import patch

import numpy as np

from examples import three_production_places as example
from examples.demo import cam
from examples.three_hamlet_story import house,village
from kampung import habitation
from kampung.cli import init
from kampung.model import load,plan,write
from kampung.render import Renderer
from kampung.style import json_read
from test_contact_sheet import execute,FakeNative


class HabitationTests(TestCase):
    def test_new_hybrid_living_marks_default_proof_but_legacy_does_not(self):
        with TemporaryDirectory() as p:
            folder=Path(p)
            self.assertEqual(execute(folder/'new',['init','--renderer','threejs','--living'])[0],0)
            self.assertTrue(json_read(folder/'new'/'project.json')['settlement_gate'])
            self.assertEqual(execute(folder/'legacy',['init','--living'])[0],0)
            self.assertNotIn('settlement_gate',json_read(folder/'legacy'/'project.json'))

    def test_p17_one_house_fails_when_presented_as_a_village_without_opt_in_marker(self):
        with TemporaryDirectory() as p:
            ep=Path(p)/'single';init(ep)
            example.author(ep,'clinic',isolated=True)
            data=json_read(ep/'worlds.json')
            data[0]['setting']['context']='village'
            write(ep/'worlds.json',data)
            plan(ep)
            ret,out,err=execute(ep,['review']);self.assertEqual(ret,0,err)
            doc=json.loads(out)
            w,=doc['warnings']
            self.assertEqual((w['code'],w['severity']),('SETTLEMENT_UNCLEAR','blocker'))
            proof,=doc['settlement']
            self.assertEqual([h['id'] for h in proof['candidates']],['rumah_layanan'])
            args=['approve','--by','Local QA','--note','Only verified test state']
            self.assertIn('correct settlement reveal',execute(ep,args)[2])
            self.assertFalse((ep/'build/approval.json').exists())

    def test_metadata_omission_does_not_silently_pass_an_establishing_shot(self):
        with TemporaryDirectory() as p:
            ep=Path(p)/'missing_context';init(ep);example.author(ep,'clinic',isolated=True)
            a=json_read(ep/'worlds.json')
            a[0].pop('setting');write(ep/'worlds.json',a)
            plan(ep)
            data=json.loads(execute(ep,['review'])[1])
            self.assertEqual([r['code'] for r in data['warnings']],['SETTLEMENT_CONTEXT_MISSING'])
            self.assertIn('Declare a real setting context',execute(ep,['approve','--by','Reviewer','--note','Local test'])[2])

    def test_isolated_and_tight_inhabited_views_do_not_force_more_buildings(self):
        with TemporaryDirectory() as p:
            ep=Path(p)/'remote';init(ep);example.author(ep,'clinic',isolated=True)
            plan(ep)
            self.assertFalse(json.loads(execute(ep,['review'])[1])['warnings'])
            data=json_read(ep/'worlds.json');data[0]['setting']['context']='village';write(ep/'worlds.json',data)
            t=json_read(ep/'treatment.json')
            only=t['shots'][1];only['type']='medium'
            t['shots']=[only];write(ep/'treatment.json',t);plan(ep)
            d=json.loads(execute(ep,['review'])[1])
            self.assertNotIn('settlement',d)
            self.assertTrue(all(q['code']!='SETTLEMENT_UNCLEAR' for q in d['warnings']))

    def test_two_shell_ids_behind_one_contour_do_not_count_against_real_depth(self):
        near=house('near',[0.,7.],[4.05,3.0,2.86],0.,'#ad997e','#78716b','gable')
        far=house('far',[0.,16.],[3.,2.74,2.02],0.,'#827f70','#976c63','hip')
        def measure(far_x):
            a=deepcopy(far);a['at'][0]=far_x
            w=dict(id='lane',extent=34.,objects=[near,a],setting=dict(context='village',landmark='near'))
            s=dict(id='view',world='lane',name='An inhabited village',type='establish',duration=2.,
                actors=[],camera=[cam(0.,[0.,1.64,0.],[0.,1.31,10.],.41,.45)])
            t=dict(shots=[s])
            cfg=dict(renderer='threejs',settlement_gate=True,palette='rimba_day',fps=24)
            warn,rows=habitation.audit(cfg,{},dict(lane=w),t)
            return warn,rows[0]
        hidden,proof=measure(0.)
        self.assertEqual([q['id'] for q in proof['candidates']],['near'])
        self.assertEqual(proof['unread'][0]['wall_px'],0)
        self.assertEqual(hidden[0]['code'],'SETTLEMENT_UNCLEAR')
        clear,proof=measure(6.87)
        self.assertFalse(clear)
        self.assertEqual({q['id'] for q in proof['candidates']},{'near','far'})
        self.assertTrue(all(q['roof_px']>12 and q['wall_px']>=29 for q in proof['candidates']))

    def test_different_existing_hamlet_recipe_delegates_to_same_proof_without_flags(self):
        people,w,t=village()
        # This is the previously published P8 hamlet, not a variation of the clinic.
        for s in t['shots']:s.pop('settlement_view')
        p=dict(renderer='threejs',settlement_gate=True,palette='rimba_day',fps=24)
        warns,rows=habitation.audit(p,{a['id']:a for a in people},{w['id']:w},t)
        self.assertFalse(warns)
        self.assertEqual(len(rows),1)
        self.assertGreaterEqual(len(rows[0]['candidates']),2)

    def test_picture_approval_and_native_render_refuse_stale_or_missing_sheet(self):
        with TemporaryDirectory() as p,patch('kampung.contact_sheet.Renderer',FakeNative):
            ep=Path(p)/'evidence';init(ep);example.author(ep,'clinic')
            plan(ep);self.assertEqual(execute(ep,['review'])[0],0)
            args=['approve','--by','Technical test','--note','Current exact stills, not owner approval']
            self.assertIn('current village still proof required',execute(ep,args)[2])
            n,out,err=execute(ep,['contact-sheet','--proof']);self.assertEqual(n,0,err)
            receipt=json.loads(out)
            self.assertTrue(any(m['kind']=='settlement' for f in receipt['frames'] for m in f['marks']))
            n,out,err=execute(ep,args);self.assertEqual(n,0,err)
            state=json_read(ep/'build/approval.json')
            self.assertEqual(len(state['settlement_proof']),64)
            page=ep/receipt['directory']/receipt['pages'][0]['file']
            page.write_bytes(page.read_bytes()+b'x')
            with patch('kampung.cli.render_video',side_effect=AssertionError('must not render MP4')):
                self.assertIn('page has changed',execute(ep,['render'])[2])
            self.assertFalse((ep/'final').exists())

    @skipUnless(os.getenv('KITKAMPUNG_TEST_WEBGL'),'requires Chromium WebGL')
    def test_visible_neighbor_geometry_changes_two_separate_phone_picture_regions(self):
        with TemporaryDirectory() as p:
            env=Path(p)
            results=[]
            for isolated in (True,False):
                folder=env/str(isolated);init(folder);example.author(folder,'clinic',isolated=isolated)
                pp,c,w,t=load(folder)
                wide=t['shots'][0]
                with Renderer(pp,c,w,treatment=t) as r:
                    results.append(np.asarray(r.frame(wide,1.,1.,(360,640))).astype(np.int16))
            b,a=results;delta=np.max(np.abs(a-b),axis=2)
            # Real silhouette change at BOTH sides of the same composition;
            # identical clinic art occupies the middle. No edit of the camera.
            self.assertGreater(np.count_nonzero(delta[175:390,5:100]>14),275)
            self.assertGreater(np.count_nonzero(delta[175:390,274:355]>14),275)
            self.assertLess(np.count_nonzero(delta[200:465,148:198]>14),55)
