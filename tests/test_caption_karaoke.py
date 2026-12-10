from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageColor
from kampung import caption_karaoke as cap, cli
from kampung.captions import srt, paint_title
from kampung.model import load, write
from kampung.style import json_read


class Karaoke(TestCase):
    def cue(self):
        return {"text":"Nisa, simpan beras yang masih kering.","start":.2,"end":3.55,"speaker":"Sari",
                "words":[dict(text=x,t=t) for x,t in zip("Nisa, simpan beras yang masih kering.".split(),
                                                       (.38,.94,1.38,1.94,2.41,2.91))]}

    def test_pauses_and_boundary_have_one_or_zero_active_words(self):
        row=self.cue();row["words"][2]["end"]=1.75
        first,last=cap.groups(row)
        self.assertEqual(first.text,"Nisa, simpan beras")
        self.assertEqual(last.text,"yang masih kering.")
        self.assertIsNone(first.active(.25))
        self.assertEqual(first.active(.39),0)
        self.assertEqual(first.active(.94),1)
        self.assertEqual(first.active(1.38),2)
        self.assertIsNone(first.active(1.75))
        self.assertEqual(first.end,last.start)
        self.assertEqual(last.active(1.94),0)
        self.assertIsNone(last.active(3.55))
        self.assertFalse(first.estimated or last.estimated)

    def test_punctuation_whitespace_unicode_are_not_extra_visible_words(self):
        row=dict(text="— Héy   Nisa ?\nmañana;  pulang   dulu !",start=.05,end=3.2)
        groups=cap.groups(row)
        self.assertEqual([s.text for s in groups],["—Héy Nisa? mañana;","pulang dulu!"])
        self.assertTrue(all(g.estimated for g in groups))
        self.assertTrue(all(len(g.text.split())<=3 for g in groups))
        self.assertTrue(all(a.end==b.start for a,b in zip(groups,groups[1:])))
        self.assertEqual(groups[-1].end,row["end"])

    def test_clear_errors_for_performance_directives_bad_word_bounds_and_overflow(self):
        for text in ("[whispers] chéc", "<b>Pulang</b>","?! .."):
            with self.subTest(text=text),self.assertRaisesRegex(ValueError,"out of karaoke|need spoken words"):
                cap.groups(dict(text=text,start=0,end=1))
        with self.assertRaisesRegex(ValueError,"portrait safe"):
            cap.validate(dict(text="W"*136,start=0,end=1))
        row=self.cue()
        row["words"][0]["end"]=1.13
        with self.assertRaisesRegex(ValueError,"overlap"):
            cap.validate(row)

    def test_exact_white_yellow_and_safe_bounds_with_title_unchanged(self):
        def still(t):
            image=Image.new("RGB",(450,800),"#141018")
            cap.paint(image,cap.groups(self.cue()),t)
            return image
        white=ImageColor.getrgb(cap.WHITE)
        yellow=ImageColor.getrgb(cap.YELLOW)
        px=lambda img,c:sum(n for n,rgb in img.getcolors(360000) if rgb==c)
        prep=still(.25);colored=still(1.1)
        self.assertGreater(px(prep,white),150)
        self.assertEqual(px(prep,yellow),0)
        self.assertGreater(px(colored,white),100)
        self.assertGreater(px(colored,yellow),40)
        self.assertEqual(px(still(3.55),yellow),0)
        from PIL import ImageChops
        a=ImageChops.difference(colored,Image.new("RGB",colored.size,"#141018")).getbbox()
        self.assertGreater(a[0],.1*450);self.assertLess(a[2],.9*450)
        self.assertGreater(a[1],.70*800);self.assertLess(a[3],.826*800)
        horror=dict(text="Lonceng Senja",subtitle="Sebelum Magrib",style="horror",size="large",start=0.,end=3.5)
        original=Image.new("RGB",(450,800),"#141018");revised=original.copy()
        paint_title(original,horror,1.1);paint_title(revised,horror,1.1)
        cap.paint(revised,cap.groups(self.cue()),1.1)
        self.assertEqual(original.crop((0,0,450,520)).tobytes(),revised.crop((0,0,450,520)).tobytes())

    def test_cross_cut_does_not_restart_and_plain_srt_is_grouped(self):
        text="satu dua tiga empat lima enam tujuh"
        shots=[dict(id="before",duration=1.,captions=[dict(start=.22,end=1.,text=text)]),
               dict(id="after",duration=1.,captions=[dict(start=0.,end=.88,text=text)])]
        schedule=[dict(first_frame=7,end_frame_exclusive=56,text=text,
                       caption_spans=[dict(shot="before",index=0,first_frame=7,end_frame_exclusive=30),
                                      dict(shot="after",index=0,first_frame=30,end_frame_exclusive=56)])]
        tracks=cap.tracks(shots,30,schedule)
        clock=cap.groups(dict(text=text,start=7/30,end=56/30))
        before=next(g for g in tracks["before"] if g.start<=.999<g.end)
        after=next(g for g in tracks["after"] if g.start<=.001<g.end)
        for group,time in [(before,.999),(after,1.001)]:
            correct=next(g for g in clock if g.start<=time<g.end)
            self.assertEqual(group.text,correct.text)
            self.assertEqual(group.active(time-(1 if group is after else 0)),correct.active(time))
        self.assertTrue(all(g.estimated for v in tracks.values() for g in v))
        with TemporaryDirectory() as d:
            path=Path(d)/"captions.srt"
            srt(path,dict(timeline=[dict(start=0,end=1),dict(start=1,end=2)]),shots,karaoke_groups=tracks)
            rows=path.read_text().strip().split("\n\n")
            self.assertGreater(len(rows),2)
            self.assertTrue(all(len(" ".join(row.splitlines()[2:]).split())<=3 for row in rows))
            self.assertNotIn("<",path.read_text())

    def test_new_default_is_opt_in_for_existing_sources_and_report_is_honest(self):
        with TemporaryDirectory() as d:
            ep=Path(d)/"ep"
            cli.init(ep)
            f=ep/"project.json";h=ep/"treatment.json"
            p=json_read(f)
            self.assertEqual(p["caption_style"],cap.STYLE)
            t=json_read(h)
            t["shots"][0]["captions"]=[dict(start=0.,end=1.,text="[whispers] Kamu dengar?")]
            write(h,t)
            with self.assertRaisesRegex(ValueError,"acting notes"):
                load(ep)
            p.pop("caption_style")
            write(f,p)
            self.assertNotIn("caption_style",load(ep)[0])
            p["caption_style"]=cap.STYLE;write(f,p)
            t["shots"][0]["captions"][0]["text"]="Kamu dengar suara itu?"
            write(h,t)
            with patch("kampung.cli.episode",return_value=ep),redirect_stdout(StringIO()),redirect_stderr(StringIO()):
                self.assertEqual(cli.main(["plan","--episode","ep"]),0)
                self.assertEqual(cli.main(["review","--episode","ep"]),0)
            q=json_read(ep/"build/review.json")["caption_timing"]
            self.assertEqual(q["shots"],[dict(shot="place",authored_groups=0,estimated_groups=2)])
            self.assertIn("not the recorded audio",q["notes"])
