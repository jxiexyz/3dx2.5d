"""Inert Simple v2 curves; preserve ink and offset paint in the owner's order."""
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import ImageDraw


SOURCE = Path(__file__).with_name('character_assets')/'kampung_riso.json'
TOKEN = re.compile(r'[MLCAZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)')


@dataclass(frozen=True)
class PathPaint:
    points: np.ndarray
    closed: bool
    fill: str
    ink: str
    width: float
    offset: tuple
    feature: str


@lru_cache(maxsize=1)
def ledger():
    return json.loads(SOURCE.read_text(encoding='utf-8'))


def arc(a, b, rx, ry, large, sweep):
    """The audited source only uses axis-aligned half ellipse pairs."""
    m = (a+b)*.5
    if not (abs(a[1]-b[1])<1e-7 and abs(abs(a[0]-b[0])-2*rx)<1.e-6 and large==1 and sweep==0):
        raise ValueError('unexpected Simple v2 arc')
    t0=0. if a[0]>b[0] else math.pi
    t=t0-np.linspace(0,math.pi,25)[1:]
    return m+np.column_stack((rx*np.cos(t),ry*np.sin(t)))


def sample(path):
    tokens=TOKEN.findall(path)
    if ''.join(tokens)!=re.sub(r'[\s,]','',path):
        raise ValueError('unexpected Simple v2 path token')
    segments=[];i=0; closed=False
    while i<len(tokens):
        code=tokens[i];i+=1
        n={'M':2,'L':2,'C':6,'A':7,'Z':0}[code]
        a=np.asarray(list(map(float,tokens[i:i+n])));i+=n
        if code=='M':
            if segments:raise ValueError('Simple v2 expects independent paths')
            segments.append(a)
        elif code=='L':
            segments.append(a)
        elif code=='C':
            tip=segments[-1]
            count=max(6,min(32,int((np.linalg.norm(a[:2]-tip)+np.linalg.norm(a[2:4]-a[:2])+
                                     np.linalg.norm(a[4:]-a[2:4]))/3)+1))
            t=np.linspace(0,1,count+1)[1:,None]
            pts=(1-t)**3*tip+3*t*(1-t)**2*a[:2]+3*t*t*(1-t)*a[2:4]+t**3*a[4:]
            segments.extend(pts)
        elif code=='A':
            if a[2]!=0:raise ValueError('rotated Simple v2 arc unsupported')
            segments.extend(arc(segments[-1],a[5:],*a[:2],a[3],a[4]))
        elif code=='Z':
            closed=True
    p=np.asarray(segments)
    p.setflags(write=False)
    return p,closed


def classify(group,xy,fill,stroke):
    """Attribution in source coordinates, never a guess from raster pixels."""
    lo=xy.min(axis=0);hi=xy.max(axis=0)
    if group=='head':
        if fill=='#111112' and 65<lo[1]<68 and 74<hi[1]<76:return 'pupil'
        if fill=='none' and stroke=='#111112':
            if 62<lo[1]<68 and 64<hi[1]<68:return 'lid'
            if 53<lo[1]<58 and 56<hi[1]<60:return 'brow'
            if 86<lo[1]<92 and hi[1]<92:return 'mouth'
    if group.startswith('arm') and lo[1]>246 and hi[1]<268:
        return 'plaster'
    return ''


@lru_cache(maxsize=8)
def view(name):
    rows=[]
    for name0, paths in ledger()['views'][name]:
        items=[]
        for d,fill,ink,width,dx,dy in paths:
            xy,closed=sample(d)
            items.append(PathPaint(xy,closed,fill,ink,width,(dx,dy),classify(name0,xy,fill,ink)))
        rows.append((name0,tuple(items)))
    return tuple(rows)


def side_piece(ops,i):
    return tuple(op for op in ops if (float(op.points[:,0].mean())<100.)==(i==0))


def paint(ctx,op,points,width,fill,ink):
    xy=[(float(x),float(y)) for x,y in points]
    if fill!='none':ctx.polygon(xy,fill=fill)
    if ink!='none' and width>=.52:
        w=max(1,round(width))
        ctx.line(xy+xy[:1] if op.closed else xy,fill=ink,width=w,joint='curve')
        if not op.closed and w>=2:
            r=w*.5
            for x,y in (xy[0],xy[-1]):
                ctx.ellipse((x-r,y-r,x+r,y+r),fill=ink)


def draw_piece(image,operations,fit,style,scale):
    draw=ImageDraw.Draw(image)
    for op in operations:
        pc=style(op,op.fill)
        ic=style(op,op.ink)
        if pc!='none' or ic!='none':
            paint(draw,op,fit(op,op.points+op.offset),scale*op.width,pc,ic)
