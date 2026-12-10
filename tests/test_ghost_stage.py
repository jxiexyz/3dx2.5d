"""Test actual frame presentation plus strict narrative gate and clock edge cases."""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PIL import ImageChops
from examples.ghost_staging_rehearsal import author
from kampung import cli, ghost_stage, narrative
from kampung.model import load, plan, write
from kampung.render import Renderer
from kampung.style import json_read


class ApparitionStageTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.ep=Path(temp.name)/'ep';cli.init(self.ep,True)
        author(self.ep,'pocong')

    def get(self,name):return json_read(self.ep/(name+'.json'))
    def change(self,name,fn):
        v=self.get(name);fn(v);write(self.ep/(name+'.json'),v)

    def codes(self):
        doc=narrative.report_for(self.ep,load(self.ep))
        return {x['code'] for x in doc['issues']}

    def test_both_forms_bind_real_glimpse_and_clear_frames(self):
        for form in ('pocong','rambut_panjang'):
            author(self.ep,form)
            r=narrative.report_for(self.ep,load(self.ep))
            self.assertEqual(r['issues'],[])
            claims=r['apparition_staging']['windows']
            self.assertGreaterEqual(claims[0]['scope_seconds'][0],.65)
            self.assertLessEqual(r['apparition_staging']['total_glimpse_seconds'],1.25)
            self.assertGreater(claims[1]['scope_seconds'][0],4.)
            self.assertEqual([x['stage'] for x in claims],['glimpse','reveal'])

    def test_real_raster_has_no_ghost_outside_window_and_partial_low_contrast_inside(self):
        for form in ('pocong','rambut_panjang'):
            author(self.ep,form)
            proj,cast,worlds,treat=load(self.ep); s=treat['shots'][0]
            r=Renderer(proj,cast,worlds)
            absent=deepcopy(s);absent['actors'].pop()
            legacy=deepcopy(s);legacy['actors'][-1].pop('apparition')
            old=Renderer({k:v for k,v in proj.items() if k!='script_gate'},cast,worlds)
            t=1.17
            render=lambda e,shot,u:e.frame(shot,u,u,(360,640))
            for ut in (.30,1.91):
                self.assertEqual(render(r,s,ut).tobytes(),render(r,absent,ut).tobytes())
            self.assertEqual(render(r,legacy,t).tobytes(),render(r,absent,t).tobytes())
            delta=ImageChops.difference(render(r,s,t),render(r,absent,t))
            clear=ImageChops.difference(render(old,legacy,t),render(r,absent,t))
            self.assertIsNotNone(delta.getbbox(),form)
            b,d=delta.getbbox(),clear.getbbox()
            self.assertLess((b[2]-b[0])*(b[3]-b[1]),.78*(d[2]-d[0])*(d[3]-d[1]),form)
            self.assertLess(max(v[1] for v in delta.getextrema()),max(v[1] for v in clear.getextrema()))

    def test_missing_label_cannot_pass_by_selecting_an_earlier_cli(self):
        self.change('treatment',lambda t:t['shots'][0]['actors'][-1].pop('apparition'))
        plan(self.ep)
        self.assertIn('GHOST_STAGE_REQUIRED',self.codes())
        text=io.StringIO()
        with patch('kampung.cli.episode',return_value=self.ep),contextlib.redirect_stderr(text):
            c=cli.main(['render','--proxy','--episode','ep'])
        self.assertEqual(c,2)
        self.assertIn('GHOST_STAGE_REQUIRED',text.getvalue())
        self.assertFalse((self.ep/'final'/'preview.mp4').exists())

    def test_legacy_ghost_can_appear_without_staging_and_new_hidden_is_not_pixels(self):
        self.change('project',lambda q:q.pop('script_gate'))
        self.change('treatment',lambda t:[a.pop('apparition',None) for s in t['shots'] for a in s['actors']])
        (self.ep/'narrative.json').unlink()
        proj,cast,worlds,treat=load(self.ep); s=treat['shots'][2]
        r=Renderer(proj,cast,worlds)
        hidden=deepcopy(s);hidden['actors'][0]['apparition']={'stage':'hidden'}
        absent={**deepcopy(s),'actors':[]}; absent.pop('direction')
        # Use the same keyed camera (the directed camera needs its target).
        hidden.pop('direction')
        empty=r.frame(absent,.8,5.,(270,480))
        self.assertEqual(r.frame(hidden,.8,5.,(270,480)).tobytes(),empty.tobytes())
        self.assertNotEqual(r.frame(s,.8,5.,(270,480)).tobytes(),empty.tobytes())

    def test_early_clear_cut_or_without_climax_is_blocked(self):
        self.change('treatment',lambda t:t['shots'][0]['actors'][-1].update(apparition=dict(stage='reveal',start=0.,end=1.1,entry='cut')))
        self.assertIn('GHOST_CLEAR_COUNT',self.codes())
        self.change('treatment',lambda t:t['shots'][2]['actors'][0].update(apparition=dict(stage='hidden')))
        self.assertIn('GHOST_CLEAR_BEFORE_CLIMAX',self.codes())
        self.change('narrative',lambda n:n['apparitions'][0].pop('climax'))
        self.assertIn('GHOST_CLEAR_WITHOUT_CLIMAX',self.codes())

    def test_glimpses_at_adjacent_cuts_cannot_act_as_a_continuous_appearance(self):
        def more(t):
            a=deepcopy(t['shots'][0]['actors'][-1]);t['shots'][0]['actors'][-1]['apparition'].update(start=.88,end=2.06)
            a['apparition'].update(start=0.,end=1.1);t['shots'][1]['actors'].append(a)
        self.change('treatment',more)
        self.change('screenplay',lambda s:s['scenes'][1]['cast'].append('simpul'))
        self.change('narrative',lambda n:n['scenes'][1]['wants'].append(dict(actor='simpul',goal='Remain unresolved at this early point.')))
        self.assertIn('GHOST_CONTINUOUS_GLIMPSE',self.codes())

    def test_cumulative_glimpse_budget_across_otherwise_separated_shots(self):
        def more(t):
            for i in range(2):
                s=deepcopy(t['shots'][0]);s['id']=f'extra_{i}';t['shots'].insert(i+1,s)
        self.change('treatment',more)
        self.change('screenplay',lambda s:s['scenes'][0]['shots'].extend(['extra_0','extra_1']))
        self.assertIn('GHOST_GLIMPSE_BUDGET',self.codes())

    def test_single_lingering_glimpse_and_giant_distant_silhouette_rejected(self):
        self.change('treatment',lambda t:t['shots'][0]['actors'][-1]['apparition'].update(start=.15,end=1.73))
        with self.assertRaisesRegex(ValueError,'each glimpse must last'):
            load(self.ep)
        self.change('treatment',lambda t:t['shots'][0]['actors'][-1]['apparition'].update(start=.67,fragment='distant'))
        self.assertIn('GHOST_DISTANT_TOO_LARGE',self.codes())

    def test_hidden_cannot_be_used_as_visual_evidence(self):
        self.change('treatment',lambda t:t['shots'][2]['actors'][0].update(apparition={'stage':'hidden'}))
        self.assertIn('GHOST_EVIDENCE_HIDDEN',self.codes())

    def test_silhouette_limits_are_not_available_on_non_ghost_rigs(self):
        self.change('treatment',lambda t:t['shots'][0]['actors'][0].update(apparition={'stage':'hidden'}))
        with self.assertRaisesRegex(ValueError,'requires rig: apparition'):
            load(self.ep)


if __name__=='__main__':unittest.main()
