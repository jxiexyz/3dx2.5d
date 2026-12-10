"""Unvoiced three-word subtitle rehearsal over the existing village scene."""
import argparse
from copy import deepcopy

from kampung.model import episode, untouched_story, write
from kampung.style import json_read
from .tutup_kaleng import fixture, fx


def author(ep):
    if not untouched_story(ep):
        raise ValueError("start with a fresh episode using plain init")
    people,world,source=fixture()
    first,second=deepcopy(source["shots"][:2])
    first["duration"]=3.6
    second["duration"]=2.2
    words="Nisa, simpan beras yang masih kering.".split()
    first["captions"]=[dict(start=.20,end=3.48,text=" ".join(words),
        words=[dict(text=w,t=t) for w,t in zip(words,(.38,.94,1.38,1.94,2.41,2.91))])]
    first["captions"][0]["words"][2]["end"]=1.75
    second["captions"]=[dict(start=.17,end=2.06,text="Jangan taruh dekat air.")]
    project=json_read(ep/"project.json")
    project.update(palette="late_dusk",captions="burn",caption_style="karaoke_3")
    write(ep/"project.json",project)
    write(ep/"cast.json",people)
    write(ep/"worlds.json",[world])
    write(ep/"treatment.json",dict(shots=[first,second],continuity=source["continuity"],
        audio=[dict(source["audio"][0],duration=5.8),dict(source["audio"][1])]))
    fx(ep/"audio")
    (ep/"story.md").write_text("# Tiga kata\n\nUji waktu subtitle tanpa suara manusia; hanya hujan dan suara serok.\n",encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode",required=True)
    author(episode(parser.parse_args().episode))
