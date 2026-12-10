"""Three-word timed caption display, local data only; never recognizes speech."""
from dataclasses import dataclass, replace
from functools import lru_cache
import re

from PIL import ImageDraw

STYLE = "karaoke_3"
WHITE = "#ffffff"
YELLOW = "#ffdf34"
RIM = "#211821"
_CONTROL = re.compile(r"\[[^\]]*\]|<[^>]*>")


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Group:
    start: float
    end: float
    words: tuple
    estimated: bool

    @property
    def text(self):
        return " ".join(word.text for word in self.words)

    def active(self, time):
        return next((i for i,w in enumerate(self.words) if w.start<=time<w.end),None)


def _estimate(tokens,start,end):
    # The authored cue duration is the only timing evidence. Use bounded length
    # and punctuation weights for a repeatable rehearsal, not audio alignment.
    weights=[min(9, max(2,sum(ch.isalnum() for ch in word)))+(.9 if word[-1] in ",.!?…;:" else 0.)
             for word in tokens]
    scale=(end-start)/sum(weights)
    starts=[start]
    for weight in weights[:-1]:
        starts.append(starts[-1]+weight*scale)
    return [Word(word,a,b) for word,a,b in zip(tokens,starts,starts[1:]+[end])]


def groups(cue):
    text=cue["text"]; start=cue["start"]; end=cue["end"]
    if _CONTROL.search(text):
        raise ValueError("keep bracketed acting notes and markup out of karaoke caption text")
    tokens=text.split()
    if not any(ch.isalnum() for token in tokens for ch in token):
        raise ValueError("karaoke captions need spoken words")
    marks=cue.get("words")
    if marks:
        if [row["text"] for row in marks]!=tokens:
            raise ValueError("each karaoke word time must name one exact caption token")
        raw=[]
        for i,mark in enumerate(marks):
            limit=marks[i+1]["t"] if i+1<len(marks) else end
            word_end=mark.get("end",limit)
            if not start<=mark["t"]<word_end<=limit:
                raise ValueError("karaoke word end must follow onset and not overlap the next word or cue")
            raw.append(Word(mark["text"],mark["t"],word_end))
    else:
        raw=_estimate(tokens,start,end)
    words=[];prefix=[]
    for item in raw:
        if any(ch.isalnum() for ch in item.text):
            words.append(replace(item,text="".join([*prefix,item.text])))
            prefix.clear()
        elif words:
            words[-1]=replace(words[-1],text=words[-1].text+item.text)
        else:
            prefix.append(item.text)
    out=[]
    for i in range(0,len(words),3):
        a=start if i==0 else words[i].start
        b=words[i+3].start if i+3<len(words) else end
        out.append(Group(a,b,tuple(words[i:i+3]),not bool(marks)))
    return tuple(out)


def _clip(seq,lo,hi,offset=0.):
    """Slice one global sequence without resetting word position at a picture cut."""
    out=[]
    for g in seq:
        a,b=max(lo,g.start),min(hi,g.end)
        if b>a:
            out.append(Group(a-offset,b-offset,tuple(replace(w,start=w.start-offset,end=w.end-offset)
                                                       for w in g.words),g.estimated))
    return tuple(out)


def tracks(shots,fps,schedule=()):
    result={s["id"]:[] for s in shots}
    base={};ends={};f=0
    for s in shots:
        base[s["id"]]=f
        f+=round(s["duration"]*fps)
        ends[s["id"]]=f
    bridged=set()
    for row in schedule:
        spans=row.get("caption_spans",[])
        if len(spans)<2:continue
        shape=groups({"text":row["text"],"start":row["first_frame"]/fps,"end":row["end_frame_exclusive"]/fps})
        for part in spans:
            sid=part["shot"]
            bridged.add((sid,part["index"]))
            result[sid].extend(_clip(shape,part["first_frame"]/fps,part["end_frame_exclusive"]/fps,base[sid]/fps))
    for s in shots:
        sid=s["id"]
        for i,cue in enumerate(s.get("captions",())):
            if (sid,i) not in bridged:
                result[sid].extend(_clip(groups(cue),0.,(ends[sid]-base[sid])/fps))
        result[sid].sort(key=lambda g:g.start)
    return {k:tuple(v) for k,v in result.items()}


def timing_report(project,treatment,schedule=()):
    if project.get("caption_style")!=STYLE or project.get("captions")=="off":
        return None
    seq=tracks(treatment["shots"],project["fps"],schedule)
    return dict(style=STYLE,shots=[dict(shot=k,authored_groups=sum(not g.estimated for g in v),
                    estimated_groups=sum(g.estimated for g in v)) for k,v in seq.items() if v],
                notes="Estimated word positions use only caption windows and text, not the recorded audio.")


@lru_cache(maxsize=2048)
def layout(text,w):
    from .captions import font,token_lines
    high=max(1,round(w*.064))
    low=max(1,round(w*.037))
    for px in range(high,low-1,-1):
        f=font(px)
        lines=token_lines(enumerate(text),f.getlength,w*.76)
        if len(lines)<=2 and all(f.getlength(" ".join(x[1] for x in line))<=w*.76 for line in lines):
            return f,tuple(tuple(line) for line in lines)
    raise ValueError("karaoke caption is too wide for the portrait safe area; shorten a long word")


def validate(cue):
    for g in groups(cue):
        layout(tuple(x.text for x in g.words),1080)
        layout(tuple(x.text for x in g.words),450)


def paint(image,seq,t):
    group=next((g for g in seq if g.start<=t<g.end),None)
    if group is None:return
    w,h=image.size
    face,lines=layout(tuple(x.text for x in group.words),w)
    d=ImageDraw.Draw(image); active=group.active(t)
    leading=round(w*.081)
    y=round(h*.768-(len(lines)-1)*leading*.5)
    for i,line in enumerate(lines):
        what=[word for _,word in line]
        x=(w-face.getlength(" ".join(what)))/2
        for j,(idx,word) in enumerate(line):
            pre=" ".join(what[:j])+(" " if j else "")
            d.text((x+face.getlength(pre),y+i*leading),word,font=face,anchor="lm",
                   fill=YELLOW if active==idx else WHITE,stroke_width=max(1,round(w*.0046)),stroke_fill=RIM)
