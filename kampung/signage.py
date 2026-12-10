"""Bounded, local world-surface typography for the optional Three.js renderer."""
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import unicodedata as ud

from PIL import Image, ImageDraw, ImageFont

from . import bilik, composition, timber
from .style import colour, tint
from .three_illustration import png

FONT = Path(__file__).with_name('assets')/'fonts'/'OpenSans-Bold.ttf'
WALL_MARGIN = .033
# This lies beyond the visible 4 mm plank relief and still well inside the trim.
WALL_INK = .0065


def _cross(a, b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))


def _diff(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _rect(points, label):
    a, b, c, d = points
    x, y = _diff(b, a), _diff(d, a)
    w, h = math.hypot(*x), math.hypot(*y)
    if (min(w, h) < .012 or abs(sum(u*v for u, v in zip(x, y)))/(w*h) > .001
        or any(abs(p+q-r-s) > .001 for p, q, r, s in zip(a, c, b, d))):
        raise ValueError(f'{label}: use a planar rectangular face in upper-left, upper-right, lower-right, lower-left order')
    return w,h


def _crop(points, rect):
    a, b, _, d = points
    u, v = _diff(b, a), _diff(d, a)
    l,t,r,f = rect
    return [tuple(x+uu*i+vv*j for x,uu,vv in zip(a,u,v))
            for i,j in ((l,t),(r,t),(r,f),(l,f))]


def _box_face(part, face):
    (x,y,z),(X,Y,Z) = part['points']
    return {
        'front':[(x,Y,z),(X,Y,z),(X,y,z),(x,y,z)],
        'back':[(X,Y,Z),(x,Y,Z),(x,y,Z),(X,y,Z)],
        'left':[(x,Y,Z),(x,Y,z),(x,y,z),(x,y,Z)],
        'right':[(X,Y,z),(X,Y,Z),(X,y,Z),(X,y,z)],
    }[face]


def _wall(row, deck, label):
    side = row['wall']; out = row['face'] == 'outside'
    l,b,r,t = row['rect']
    half = bilik.width(deck,side)*.5
    if not (-half+WALL_MARGIN <= l < r <= half-WALL_MARGIN and WALL_MARGIN <= b < t <= deck.height-WALL_MARGIN):
        raise ValueError(f'{label}: wall rect is [left, bottom, right, top] in metres inside the solid wall')
    for hole in bilik.openings(deck):
        if hole.side != side:continue
        s,e=hole.spans
        if l<e+WALL_MARGIN and s-WALL_MARGIN<r and b<hole.top+WALL_MARGIN and hole.bottom-WALL_MARGIN<t:
            raise ValueError(f'{label}: lettering crosses a door/window or its trim; keep it on a single solid wall area')
    mirror=(side in ('back','left')) == out
    a,c=(r,l) if mirror else (l,r)
    dx,dz={'front':(0,-1),'back':(0,1),'left':(-1,0),'right':(1,0)}[side]
    sign=1 if out else -1
    def pt(u,v):
        x,y,z=bilik.p(deck,side,u,v)
        vx,_,vz=deck.point(dx*sign,0,dz*sign)
        return (x+(vx-deck.x)*WALL_INK,y,z+(vz-deck.z)*WALL_INK)
    return [pt(a,t),pt(c,t),pt(c,b),pt(a,b)]


def _front_text(text,label):
    value=ud.normalize('NFC',text)
    if any(not x.strip() for x in value.split('\n')) or value.count('\n')>2:
        raise ValueError(f'{label}: use one to three nonblank lines')
    if any(c!='\n' and (ud.category(c)[0] in 'CM' or ud.bidirectional(c) in ('R','AL','AN')) for c in value):
        raise ValueError(f'{label}: use supported left-to-right printable characters and normal line breaks')
    bad=_missing(tuple(sorted(set(value.replace('\n','')))))
    if bad:
        raise ValueError(f'{label}: unsupported glyph {bad!r} in bundled Open Sans; use a visible Latin equivalent')
    return '\n'.join(' '.join(line.split()) for line in value.split('\n'))


@lru_cache(maxsize=64)
def _font(px):
    # Fixed layout engine: Latin signage uses our own tracking without any
    # dependency on system fallback fonts or optional HarfBuzz/Pango builds.
    return ImageFont.truetype(str(FONT), px, layout_engine=ImageFont.Layout.BASIC)


@lru_cache(maxsize=256)
def _missing(chars):
    font=_font(32)
    def ink(c):
        mask=font.getmask(c)
        return mask.size,bytes(mask)
    fallback=ink(chr(0x10FFFF))
    return next((c for c in chars if not c.isspace() and ink(c)==fallback),None)


@lru_cache(maxsize=120)
def _layout(text,w,h,preferred,tracking,wrap):
    # Proportional canvas with an upper limit on memory; the physical face,
    # rather than the number of pixels in the texture, sets image dimensions.
    scale=1024/max(w,h)
    width, height = max(12,round(w*scale)),max(12,round(h*scale))
    pad=round(min(width,height)*.063)
    span=width-2*pad
    top=round(height*preferred)
    bottom=max(3,round(.13*height))
    def choose(px):
        font=_font(px)
        step=tracking*px
        def run(line):
            return sum(font.getlength(c) for c in line)+step*(len(line)-1)
        lines=[]
        for segment in text.split('\n'):
            if wrap:
                part=''
                for word in segment.split():
                    probe=(part+' '+word).strip()
                    if part and run(probe)>span:
                        lines.append(part)
                        part=word
                    else:part=probe
                lines.append(part)
            else:lines.append(segment)
        row=[round(run(x),3) for x in lines]
        bounds=[font.getbbox(x,anchor='ls') for x in lines]
        advance=max(1,round(px*1.10))
        cap=font.getbbox('H',anchor='ls')[3]-font.getbbox('H',anchor='ls')[1]
        min_y=min(a[1]+i*advance for i,a in enumerate(bounds))
        max_y=max(a[3]+i*advance for i,a in enumerate(bounds))
        if len(lines)>3 or max(row)>span-4 or max_y-min_y>height-2*pad or cap<bottom:return None
        return (width,height,pad,px,tuple(lines),tuple(row),advance,min_y,max_y,cap)
    # Font pixels have integer hinting. Try the largest fit first without
    # binary-searching over discontinuous word wraps.
    pref=top/.72
    for px in range(min(780,max(6,round(pref))),max(5,round(bottom/.76))-1,-2):
        if result:=choose(px):return result
    return None


@lru_cache(maxsize=50)
def _texture(layout, ink, opacity, align, tracking):
    w,h,pad,px,lines,widths,advance,lo,hi,_=layout
    font=_font(px)
    mask=Image.new('L',(w,h))
    draw=ImageDraw.Draw(mask)
    y=(h-lo-hi)/2.
    for i,(line,text_width) in enumerate(zip(lines,widths)):
        x=pad if align=='left' else w-pad-text_width if align=='right' else (w-text_width)/2.
        for c in line:
            draw.text((x,y+i*advance),c,fill=round(opacity*255),font=font,anchor='ls')
            x+=font.getlength(c)+px*tracking
    im=Image.new('RGBA',(w,h),(*ink,0))
    im.putalpha(mask)
    return png(im)


@dataclass
class Sign:
    row:dict
    host:dict|None
    part:dict|None
    local:list
    layout:tuple
    receiver:int=0

    @property
    def id(self):return self.row['id']

    @property
    def moving(self):
        return bool(self.part and (self.part.get('turn') or self.part.get('offset_keys')))

    def points(self, world, elapsed, moved=None):
        if self.part is None:return self.local
        host=(moved or {}).get(self.host['id'],self.host)
        return [composition.transform(world,host,p,self.part,elapsed) for p in self.local]

    def image(self, palette):
        ink=colour(self.row['ink'])
        if palette.get('night'):ink=tint(ink,palette['ink'],.42)
        return _texture(self.layout,tuple(ink),self.row.get('opacity',.94),self.row.get('align','center'),self.row.get('tracking',.035))


def compile(world):
    signs=[]
    deck_ids={d.source['id']:(i,d) for i,d in enumerate(world.decks)}
    seen=set()
    surfaces={}
    for row in world.data.get('signage',()):
        label=f"{world.data['id']}/{row['id']}"
        if row['id'] in seen:raise ValueError(f'{label}: duplicate sign ID')
        seen.add(row['id'])
        target=row['target']
        key=(target['object'],target.get('part'),target.get('wall'),target['face'])
        host=world.objects.get(target['object'])
        part=None; receiver=0
        if 'wall' in target:
            deck=deck_ids.get(target['object'])
            if not deck or not host or host['kind'] not in timber.ENCLOSURES:
                raise ValueError(f'{label}: wall target must name a rendered timber or bilik enclosure')
            i,deck=deck
            points=_wall(target,deck,label)
            rect=target['rect']
            receiver=1+4*i+bilik.SIDES.index(target['wall'])
        else:
            if not host or host['kind']!='authored':
                raise ValueError(f'{label}: part target must name an authored object or component placement')
            part=next((p for p in host['parts'] if p['id']==target['part']),None)
            if not part or part['kind']=='line':
                raise ValueError(f'{label}: sign target needs a real box or rectangular polygon, not an absent part/line')
            if part['kind']=='box':base=_box_face(part,target['face'])
            else:
                if target['face'] not in ('front','back') or len(part['points'])!=4:
                    raise ValueError(f'{label}: rectangular polygons offer only front and back faces')
                base=list(part['points'])
                if target['face']=='back':base=[base[i] for i in (1,0,3,2)]
            _rect(base,label)
            rect=target['uv']
            l,b,r,t=rect
            if not (.01<=l<r<=.99 and .01<=b<t<=.99):
                raise ValueError(f'{label}: uv [left, top, right, bottom] must leave 1% or more inside the selected face')
            points=_crop(base,rect)
            # A tiny fixed offset in part-local metres, never a screen-layer
            # bias. The local normal follows every authored plane rotation.
            n=_cross(_diff(points[1],points[0]),_diff(points[3],points[0]))
            if math.hypot(*n)>1e-8:
                points=[tuple(x+.00115*v/math.hypot(*n) for x,v in zip(p,n)) for p in points]
        l,b,r,t=rect
        if any(l<z and a<r and b<high and low<t for a,low,z,high in surfaces.get(key,())):
            raise ValueError(f'{label}: text regions overlap on the same physical face')
        surfaces.setdefault(key,[]).append(rect)
        w,h=_rect(points,label)
        scale=host.get('scale',1.) if part else 1.
        if w*scale<.14 or h*scale<.095 or not .12<=w/h<=19.:
            raise ValueError(f'{label}: lettering area is too small or outside the supported aspect ratio')
        text=_front_text(row['text'],label)
        layout=_layout(text,round(w,5),round(h,5),row.get('size',.52),row.get('tracking',.035),row.get('wrap',False))
        if not layout:
            raise ValueError(f'{label}: lettering does not fit; shorten the message, expand the region or try wrap on a taller surface')
        signs.append(Sign(row,host,part,points,layout,receiver))
    return tuple(signs)
