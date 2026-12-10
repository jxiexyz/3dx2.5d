import copy
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from examples import editorial_story as ex
from kampung.camera import Camera
from kampung.cli import init,main,file_hash
from kampung.composition import anchor,transform
from kampung.editorial import evaluate,fresh_storyboard,optional,storyboard
from kampung.feedback import learn,relevant,resolve
from kampung.model import compiled,load,plan,write
from kampung.render import Renderer
from kampung.style import json_read
from kampung.world import World

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.context=tempfile.TemporaryDirectory()
        self.root=Path(self.context.name);self.ep=self.root/'original'
        init(self.ep);ex.seed(self.ep)
    def tearDown(self):self.context.cleanup()
    def edit(self,fn):
        file=self.ep/'editorial.json'
        d=json_read(file);fn(d);write(file,d)
    def built(self,render=True):
        p=plan(self.ep);data=optional(self.ep)
        if render:result=storyboard(self.ep,data,*load(self.ep),p)
        else:result=dict(evidence=evaluate(data,*load(self.ep),p))
        return p,result
    def test_plan_marks_fixable_small_payoff_then_only_camera_change_clears(self):
        a,board=self.built(False)
        self.assertEqual([row['issues'] for row in board['evidence']],[[],[],['EVIDENCE_TOO_SMALL']])
        original=json_read(self.ep/'treatment.json')
        ex.fix(self.ep)
        changed=json_read(self.ep/'treatment.json')
        original['shots'][-1]['camera']=changed['shots'][-1]['camera']
        self.assertEqual(original,changed)
        with self.assertRaisesRegex(ValueError,'stale plan'):compiled(self.ep)
        b,post=self.built(False)
        self.assertNotEqual(a['source_hash'],b['source_hash'])
        self.assertEqual([x['issues'] for x in post['evidence']],[[],[],[]])
        self.assertGreater(post['evidence'][-1]['samples'][0]['height_fraction'],.12)
    def test_payoff_requires_a_causal_graph_back_to_hook(self):
        self.edit(lambda d:d['beats'][-1].update(answers=['tarik']))
        with self.assertRaisesRegex(ValueError,'answer one or more earlier hooks'):load(self.ep)
    def test_spoken_line_must_be_written_and_coincide_with_evidence(self):
        self.edit(lambda d:d['beats'][0]['line'].update(text='Wrong invented words'))
        with self.assertRaisesRegex(ValueError,'quote the written story'):load(self.ep)
        self.edit(lambda d:d['beats'][0]['line'].update(text=ex.LINES[0],end=1.6))
        with self.assertRaisesRegex(ValueError,'coincide'):load(self.ep)
    def test_inconsistent_location_and_part_rejected(self):
        self.edit(lambda d:d['beats'][0]['evidence'].update(target={'kind':'world','id':'room'}))
        with self.assertRaisesRegex(ValueError,'world differs'):load(self.ep)
        self.edit(lambda d:d['beats'][0]['evidence'].update(target={'kind':'prop','id':'rambu','part':'fake'}))
        with self.assertRaisesRegex(ValueError,'name geometry'):load(self.ep)
    def test_silent_beat_and_required_action_check(self):
        def edit(d):
            b=d['beats'][0];b['line']={'mode':'silent'}
            b['evidence']['target']={'kind':'actor','id':'mira','activity':'point'}
        self.edit(edit)
        _,r=self.built(False)
        self.assertIn('ACTION_NOT_ACTIVE',r['evidence'][0]['issues'])
    def test_evidence_receipts_reject_changed_source_or_image(self):
        a,r=self.built()
        file=self.ep/r['evidence'][0]['path'];file.write_bytes(file.read_bytes()+b'wrong')
        with self.assertRaisesRegex(ValueError,'frame modified'):fresh_storyboard(self.ep,a)
        self.built()
        self.edit(lambda d:d.update(ending_image='Unrelated revised image'))
        with self.assertRaisesRegex(ValueError,'stale plan'):compiled(self.ep)
        b=plan(self.ep)
        with self.assertRaisesRegex(ValueError,'stale evidence'):fresh_storyboard(self.ep,b)
    def test_learn_requires_real_issue_changed_frame_and_relevant_verified_source(self):
        p,r=self.built()
        tags=['pematang','petunjuk'];new=self.root/'new';init(new);ex.seed(new,True)
        with self.assertRaisesRegex(ValueError,'not present'):
            learn(self.ep,p,'kertas','Internal QA','framing','small shape','tighten insert',True,'ACTION_NOT_ACTIVE')
        note=learn(self.ep,p,'kertas','Internal QA','framing','small shape','tighten insert',True,'EVIDENCE_TOO_SMALL')
        self.assertEqual(relevant(new,tags,{'prop'}),[])
        with self.assertRaisesRegex(ValueError,'revised source'):
            resolve(self.ep,p,note['id'],'Internal QA','still the same exposure')
        ex.fix(self.ep);n,_=self.built()
        result=resolve(self.ep,n,note['id'],'Internal QA','checked before and after images')
        self.assertEqual(result['status'],'verified')
        self.assertEqual([v['id'] for v in relevant(new,tags,{'prop'})],[note['id']])
        self.assertEqual(relevant(new,['kota'],{'prop'}),[])
        self.assertEqual(relevant(new,tags,{'actor'}),[])
        self.assertEqual(relevant(self.ep,tags,{'prop'}),[])
        with (self.ep/'story.md').open('a') as f:f.write('\nNew draft\n')
        self.assertEqual(relevant(new,tags,{'prop'}),[])
    def test_approval_requires_matching_rendered_evidence_and_proxy(self):
        p,_=self.built()
        write(self.ep/'build'/'review.json',dict(source_hash=p['source_hash']))
        with patch('kampung.cli.episode',return_value=self.ep):
            cmd=['approve','--episode','original','--by','Internal QA','--note','Checked proof frames']
            self.assertEqual(main(cmd),2)
            proxy=self.ep/'final'/'preview.mp4';proxy.parent.mkdir();proxy.write_bytes(b'fixture proxy bytes')
            write(self.ep/'build'/'proxy-render.json',dict(source_hash=p['source_hash'],sha256=file_hash(proxy)))
            self.assertEqual(main(cmd),2)
            ex.fix(self.ep);p,_=self.built()
            write(self.ep/'build'/'review.json',dict(source_hash=p['source_hash']))
            self.assertEqual(main(cmd),2)

class CompositionTests(unittest.TestCase):
    def test_part_turn_moves_points_but_keeps_the_pivot(self):
        w=World(ex.WORLD[0]);o=w.objects['rambu'];arrow=o['parts'][2]
        v=arrow['pivot'];g=arrow['points'][0]
        a=transform(w,o,v,arrow,0);b=transform(w,o,v,arrow,2.7)
        self.assertEqual(a,b)
        self.assertGreater(math.dist(transform(w,o,g,arrow,0),transform(w,o,g,arrow,2.7)),.20)
        self.assertGreater(math.dist(anchor(w,o,'layang',0),anchor(w,o,'panah',0)),2.)
    def test_assembled_prop_part_motion_changes_real_frame(self):
        p=dict(width=270,height=480,palette='magrib',captions='off')
        w=copy.deepcopy(ex.WORLD[0]);w['wind']=0.
        r=Renderer(p,{x['id']:x for x in ex.CAST},{w['id']:w})
        s=ex.staged(True)[0];s['actors']=[];s['wind']=0.;s['camera']=s['camera'][:1]
        a=np.asarray(r.frame(s,.8,.5));b=np.asarray(r.frame(s,.8,2.53))
        self.assertGreater(np.count_nonzero(a!=b),80)
        self.assertTrue(np.array_equal(a[:160],b[:160]))
    def test_actor_wearable_is_optional_and_view_specific(self):
        p=dict(width=450,height=800,palette='magrib',captions='off')
        cast=copy.deepcopy(ex.CAST[0]); no_parts=dict(cast,parts=[])
        world=ex.WORLD[0];w0={world['id']:world}
        q=ex.staged(True)[1];q['actors'][0]['acting']=[dict(t=0.,act='idle',face='front')]
        a=Renderer(p,{'mira':cast},w0);b=Renderer(p,{'mira':no_parts},w0)
        self.assertGreater(np.count_nonzero(np.asarray(a.frame(q,1,4.3))!=np.asarray(b.frame(q,1,4.3))),30)
        q['actors'][0]['acting'][0]['face']='rear'
        self.assertEqual(a.frame(q,1,4.3).tobytes(),b.frame(q,1,4.3).tobytes())
