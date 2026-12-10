"""The real narrative report invites companion voice, never forces it."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from examples import voice_companion, voice_first_story, narrative_rehearsals, tutup_kaleng
from kampung import cli, narrative, screenplay, speech
from kampung.model import load, write
from kampung.style import json_read


class Companion(unittest.TestCase):
    def setup_episode(self, author, *args):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ep=Path(tmp.name)/'ep'
        cli.init(ep,cinematic=True)
        author(ep,*args)
        return ep

    def mutate(self,ep,name,func):
        path=ep/(name+'.json')
        doc=json_read(path)
        func(doc)
        write(path,doc)

    def result(self,ep):
        f=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep),contextlib.redirect_stdout(f):
            self.assertEqual(cli.main(['plan','--episode','ep']),0)
        f=io.StringIO()
        with patch('kampung.cli.episode',return_value=ep),contextlib.redirect_stdout(f):
            self.assertEqual(cli.main(['review','--episode','ep']),0)
        return json.loads(f.getvalue()),json_read(ep/'build/narrative.json')

    def test_cinematic_cli_has_open_middle_and_late_voice_without_stepping_on_reveal(self):
        ep=self.setup_episode(voice_companion.author)
        r,n=self.result(ep)
        self.assertFalse(n['issues'])
        lane=r['narrative_edit']['narration_edit']
        self.assertEqual(lane['approach'],'companion')
        self.assertEqual([c['narrative_stage'] for c in lane['cues']],['opening','development','resolution'])
        self.assertEqual(lane['companion_prompts'],[])
        vals=load(ep)
        frames,sched=screenplay.bind(screenplay.optional(ep),*vals,speech.optional(ep))[2:4]
        guard=next(q for q in n['first_experiences'] if q['beat']=='balasan')
        mid=next(q for q in sched if q['id']=='jangan_disusul')
        self.assertLess(mid['end_frame_exclusive'],guard['quiet_frames'][0])
        hush=frames['hening_sejenak']['frame']
        self.assertFalse(any(q['first_frame']<hush+15 and q['end_frame_exclusive']>hush for q in sched))

    def test_opening_only_companion_has_actionable_locators_not_blocks(self):
        ep=self.setup_episode(voice_companion.author,True)
        r,n=self.result(ep)
        self.assertFalse(n['issues'])
        self.assertFalse(any(w['code'].startswith('VO_') for w in r['warnings']))
        rows=r['narrative_edit']['narration_edit']['companion_prompts']
        self.assertEqual([p['beat'] for p in rows],['kembali_melangkah','pantangan'])
        self.assertTrue(all(isinstance(p['evidence_seconds'],float) for p in rows))
        self.assertFalse(any(p['beat'] in {'hening_sejenak','bersiul','balasan','nama_dipanggil'} for p in rows))
        self.mutate(ep,'screenplay',lambda s:s['narration'].update(approach='selective'))
        r,n=self.result(ep)
        self.assertFalse(n['issues'])
        self.assertEqual(r['narrative_edit']['narration_edit']['companion_prompts'],[])

    def test_dialogue_led_or_no_spoken_cue_needs_no_narration(self):
        for author,args in ((narrative_rehearsals.author,('room',)),(tutup_kaleng.author,())):
            ep=self.setup_episode(author,*args)
            r,n=self.result(ep)
            self.assertFalse(n['issues'])
            self.assertEqual(r['narrative_edit']['narration_edit']['approach'],'none')
            self.assertEqual(r['narrative_edit']['narration_edit']['companion_prompts'],[])

    def test_companion_choice_does_not_allow_spoiler_recap_or_overlap(self):
        for case,code in [('reply','VO_PREEMPTS_FIRST_EXPERIENCE'),('recap','VO_RETELLS_FIRST_EXPERIENCE'),
                          ('overlap','VO_COVERS_FIRST_EXPERIENCE')]:
            ep=self.setup_episode(voice_first_story.author,case)
            self.mutate(ep,'screenplay',lambda s:s['narration'].update(approach='companion'))
            r,n=self.result(ep)
            self.assertIn(code,{x['code'] for x in n['issues']})
            self.assertTrue(any(x['code']==code and x['severity']=='blocker' for x in narrative.blockers(n)))

    def test_constellation_of_existing_legacy_cues_keeps_its_own_style(self):
        ep=self.setup_episode(voice_first_story.author)
        _,n=self.result(ep)
        self.assertEqual(n['narration_edit']['approach'],'unspecified')
        self.assertEqual(n['narration_edit']['companion_prompts'],[])
        self.assertEqual(len(n['narration_edit']['cues']),2)
        self.assertFalse(n['issues'])

if __name__=='__main__':
    unittest.main()
