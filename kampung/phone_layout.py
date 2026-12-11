"""Versioned local illustrated phone pages; no network, web, or script evaluation."""
from dataclasses import dataclass
from functools import lru_cache
from PIL import Image, ImageDraw
from .captions import font
from .motion import clamp, ease

VERSION = 1
_layout_font=lru_cache(maxsize=96)(font)
ICONS = ('alert','chat','check','clock','cloud','moon','pin','rain','arrow')


@dataclass(frozen=True)
class LayoutFrame:
    page: dict
    offsets: dict
    brightness: float


def phone_layout(screen):
    return 'pages' in screen


def _extent(item):
    return max(y for _,y in item['points']) if item['kind']=='path' else item['box'][3]


def _max_scroll(item):
    return max(0.,max(_extent(child) for child in item['layers'])-1.)


def _viewport(page,label):
    return next((q for q in page['layers'] if q['kind']=='viewport' and q['id']==label),None)


def verify_pages(doc,label):
    if doc['initial'] not in doc['pages']:
        raise ValueError(f'{label}: initial page must name an authored phone page')
    for key,page in doc['pages'].items():
        tag=f'{label}.{key}'
        viewports=set()
        count=sum(1+len(q.get('layers',())) for q in page['layers'])
        if count>48:raise ValueError(f'{tag}: at most 48 total screen layers per page')
        def check(rows,child=False):
            ymax=4. if child else 1.
            for q in rows:
                k=q['kind']
                if k=='path':
                    if any(y>ymax for _,y in q['points']) or len(set(tuple(x) for x in q['points']))<2:
                        raise ValueError(f'{tag}: path needs at least two distinct points in its canvas')
                    continue
                l,t,r,b=q['box']
                small=.002 if k=='rect' else .01
                if not l+small<=r or not t+small<=b or b>ymax:
                    raise ValueError(f'{tag}: layer boxes must be ordered and inside their canvas')
                if k=='text' and not q['text'].strip():
                    raise ValueError(f'{tag}: text layers cannot be whitespace only')
                if k=='viewport':
                    name=q['id']
                    if name in viewports:raise ValueError(f'{tag}: duplicate viewport {name}')
                    viewports.add(name)
                    check(q['layers'],True)
                    if q.get('scroll_y',0.)>_max_scroll(q)+1.e-7:
                        raise ValueError(f'{tag}: scroll_y overflows the authored viewport contents')
        check(page['layers'])


def verify_cue(doc,cue,current,tag):
    if any(k in cue for k in ('title','body','scroll','reels')):
        raise ValueError(f'{tag}: use named pages or viewport_scroll for a layout phone, not legacy text cues')
    if not any(k in cue for k in ('page','viewport_scroll','brightness')):
        raise ValueError(f'{tag}: a layout cue must change a page, viewport or brightness')
    if 'page' in cue:
        name=cue['page']
        if name not in doc['pages']:
            raise ValueError(f'{tag}: unknown phone page {name}')
        if 'viewport_scroll' in cue:
            raise ValueError(f'{tag}: cut to a new page before scrolling its contents')
        current=name
    if go:=cue.get('viewport_scroll'):
        vp=_viewport(doc['pages'][current],go['id'])
        if vp is None:
            raise ValueError(f"{tag}: unknown viewport {go['id']} on page {current}")
        if go['to']>_max_scroll(vp)+1.e-7:
            raise ValueError(f'{tag}: scroll target overflows the authored viewport contents')
    return current


def sample(doc,keys,t):
    # Re-evaluate from initial state; scrub order and cut order never change a frame.
    current=doc['initial']; offsets={}; brightness=doc.get('brightness',1.)
    for cue in keys:
        age=t-cue['at']
        if age<-1.e-8:break
        if 'page' in cue:
            current=cue['page']; offsets={}
        target=cue.get('brightness',brightness)
        if go:=cue.get('viewport_scroll'):
            name=go['id']; vp=_viewport(doc['pages'][current],name)
            y0=offsets.get(name,vp.get('scroll_y',0.))
            delta=ease(clamp(age/go['duration']),'smooth')
            offsets[name]=y0+(go['to']-y0)*delta
            if delta<1.:
                return LayoutFrame(doc['pages'][current],offsets,brightness+(target-brightness)*delta)
        brightness=target
    return LayoutFrame(doc['pages'][current],offsets,brightness)


def _box(box,w,h,scroll=0.):
    l,t,r,b=box
    return round(l*w),round((t-scroll)*h),round(r*w),round((b-scroll)*h)


def _text(img,layer,area,scale):
    l,t,r,b=area;pw,ph=r-l,b-t
    if pw<3 or ph<3 or r<=0 or l>=img.width or b<=0 or t>=img.height:return
    n=layer.get('max_lines',1)
    size=max(5,min(round(scale*layer['size']),round(ph*.8)))
    loc=Image.new('RGBA',(pw,ph))
    d=ImageDraw.Draw(loc)
    # Wrap only at explicit whitespace, and shorten a line if its box cannot
    # hold it. Never paint over another layer's box.
    def rows(f):
        out=[]
        for para in layer['text'].splitlines():
            bag=[]
            for word in para.split():
                q=' '.join(bag+[word])
                if bag and d.textlength(q,font=f)>pw-2:
                    out.append(' '.join(bag));bag=[]
                bag.append(word)
            out.append(' '.join(bag))
        return out or ['']
    face=_layout_font(size);words=rows(face)
    low=max(5,round(size*.73))
    while size>low and (len(words)>n or max(d.textlength(q,font=face) for q in words)>pw-2):
        size-=1;face=_layout_font(size);words=rows(face)
    maxlines=max(1,min(n,ph//max(size+2,1)))
    fill=layer['color']
    step=size+max(2,round(size*.14))
    align=layer.get('align','left')
    for i,line in enumerate(words[:maxlines]):
        omitted=i==maxlines-1 and len(words)>maxlines
        suffix='…' if omitted else ''
        while line and d.textlength(line+suffix,font=face)>pw-2:
            line=line[:-1].rstrip();suffix='…'
        text=line+suffix
        tw=d.textlength(text,font=face)
        x=0 if align=='left' else (pw-tw)*(.5 if align=='center' else 1.)
        d.text((int(x),i*step),text,font=face,fill=fill,anchor='lt')
    img.paste(loc,(l,t),loc)


def _icon(d,name,area,color):
    l,t,r,b=area;cx=(l+r)*.5;cy=(t+b)*.5; q=max(1.,min(r-l,b-t)*.48)
    def p(x,y):return(cx+q*x,cy+q*y)
    def line(points,s=.10):d.line([p(x,y) for x,y in points],fill=color,width=max(1,round(q*s)),joint='curve')
    def poly(points):d.polygon([p(x,y) for x,y in points],fill=color)
    def ellipse(x0,y0,x1,y1,outline=False):
        d.ellipse((*p(x0,y0),*p(x1,y1)),fill=None if outline else color,
                  outline=color if outline else None,width=max(1,round(q*.115)))
    if name=='chat':
        d.rounded_rectangle((*p(-.83,-.61),*p(.85,.52)),radius=max(1,round(q*.19)),fill=color)
        poly([(-.56,.44),(-.54,.83),(-.12,.44)])
    elif name=='alert':
        poly([(-.94,.71),(0,-.89),(.94,.71)])
    elif name=='cloud' or name=='rain':
        ellipse(-.84,-.11,-.23,.49);ellipse(-.49,-.57,.52,.52);ellipse(.16,-.03,.86,.49)
        if name=='rain':
            for x in (-.53,0,.5):line([(x,.64),(x-.16,.89)])
    elif name=='check':
        line([(-.74,.02),(-.15,.59),(.74,-.59)],.20)
    elif name=='arrow':
        line([(-.78,0),(.70,0),(.28,-.48)],.18); line([(.70,0),(.28,.48)],.18)
    elif name=='pin':
        ellipse(-.60,-.75,.60,.30,True);line([(-.46,.13),(0,.84),(.46,.13)],.13)
        ellipse(-.19,-.39,.19,-.01)
    elif name=='clock':
        ellipse(-.77,-.77,.77,.77,True);line([(0,-.49),(0,0),(.35,.22)],.13)
    elif name=='moon':
        poly([(.53,.43),(.10,.76),(-.37,.72),(-.74,.29),(-.77,-.20),(-.53,-.63),
              (-.10,-.80),(-.24,-.34),(-.06,.12),(.26,.40)])


def _draw_rows(img,layers,offsets,scroll=0.):
    w,h=img.size
    for q in layers:
        k=q['kind']
        if k=='path':
            path=[(round(x*w),round((y-scroll)*h)) for x,y in q['points']]
            ImageDraw.Draw(img).line(path,fill=q['color'],width=max(1,round(w*q['width'])),joint='curve')
            continue
        area=_box(q['box'],w,h,scroll);l,t,r,b=area
        if r<=l or b<=t or b<=0 or t>=h:continue
        if k=='viewport':
            pane=Image.new('RGBA',(r-l,b-t),q.get('fill',(0,0,0,0)))
            _draw_rows(pane,q['layers'],{},offsets.get(q['id'],q.get('scroll_y',0.)))
            img.paste(pane,(l,t),pane)
        elif k=='text':
            _text(img,q,area,w)
        elif k=='icon':
            _icon(ImageDraw.Draw(img),q['name'],area,q['color'])
        elif k=='rect':
            radius=round(min(r-l,b-t)*q.get('radius',0.))
            ImageDraw.Draw(img).rounded_rectangle((l,t,r-1,b-1),radius=radius,fill=q['fill'],
                                                   outline=q.get('stroke'),width=max(1,round(w*.007)))


def draw(img,frame):
    img.paste(frame.page['background'],(0,0,*img.size))
    _draw_rows(img,frame.page['layers'],frame.offsets)
