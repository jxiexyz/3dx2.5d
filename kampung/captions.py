"""Clean SRT plus optional authored word emphasis in a safe low-center band."""
from functools import lru_cache
from pathlib import Path
from PIL import ImageDraw,ImageFont
try:
    import os
    OSFONT=os.getenv('KAMPUNG_FONT','')
except ImportError:
    OSFONT=''
FONTS=(OSFONT,'/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
       '/System/Library/Fonts/Supplemental/Arial Bold.ttf','C:/Windows/Fonts/arialbd.ttf',
       'DejaVuSans-Bold.ttf')
@lru_cache(maxsize=24)
def font(px):
    for f in FONTS:
        if f:
            try:return ImageFont.truetype(f,px)
            except OSError:pass
    return ImageFont.load_default(size=px)

def token_lines(tokens, measure, maxpx):
    lines=[]; a=[]
    for token in tokens:
        if a and measure(' '.join(x[1] for x in a+[token]))>maxpx:
            lines.append(a);a=[]
        a.append(token)
    if a:lines.append(a)
    return lines

def measure_lines(text,w):
    f=font(round(.040*w))
    return token_lines(enumerate(text.split()),f.getlength,w*.72)

def paint(img,cues,t,rimba=False):
    active=None
    row=next((b for b in cues if b['start']<=t<b['end']),None)
    if row is None:return
    w,h=img.size; f=font(round(.040*w)); d=ImageDraw.Draw(img)
    lines=measure_lines(row['text'],w)
    line=round(w*.061); y=round(h*.769-(len(lines)-1)*line*.5)
    words=row.get('words') or []
    if words:
        active=max((i for i,x in enumerate(words) if x['t']<=t),default=-1)
    if row.get('speaker'):
        tag=font(round(.021*w))
        d.text((w/2,y-line*.79),row['speaker'].upper(),font=tag,anchor='mm',fill='#e3c5a4',
               stroke_width=max(1,w//390),stroke_fill='#382b35')
    for i,a in enumerate(lines):
        st=' '.join(k[1] for k in a); start=(w-f.getlength(st))/2
        for j,(idx,word) in enumerate(a):
            co='#f0dfc7' if active is None or idx<=active else '#c9b1a5'
            if active is not None and idx==active:co='#ffd094'
            if rimba:co=('#f5f1e8' if active is None or idx<=active else '#b6b4af') if idx!=active else '#fff7e4'
            offset=f.getlength(' '.join(b[1] for b in a[:j])+(' ' if j else ''))
            d.text((start+offset,y+i*line),word,font=f,fill=co,anchor='lm',stroke_width=max(1,w//465),stroke_fill='#382c35')

@lru_cache(maxsize=24)
def title_font(px,style='plain'):
    if style=='horror':
        from importlib.resources import files
        from io import BytesIO
        asset=files('kampung').joinpath('assets','fonts','Creepster-Regular.ttf')
        try:return ImageFont.truetype(BytesIO(asset.read_bytes()),px)
        except OSError as e:
            raise ValueError('Horror title needs bundled Creepster-Regular.ttf; restore the licensed project asset.') from e
    try:return ImageFont.truetype('DejaVuSerif-Bold.ttf',px)
    except OSError:return font(px)

def title_size(w,size='classic'):
    return round(w*(.121 if size=='large' else .078))

def title_lines(text,w,style='plain',size='classic'):
    f=title_font(title_size(w,size),style)
    return [' '.join(v[1] for v in line) for line in token_lines(enumerate(text.split()),f.getlength,w*.78)]

def title_subtitle_font(w):
    return font(round(w*.038))

def title_subtitle_lines(text,w):
    f=title_subtitle_font(w)
    return [' '.join(v[1] for v in line) for line in token_lines(enumerate(text.split()),f.getlength,w*.69)]

def paint_title(img,row,t):
    # Optional authored overlay, not a title card or a speech caption/SRT item.
    if not row or not row['start']<=t<row['end']:return
    from PIL import Image,ImageColor
    w,h=img.size;style=row.get('style','plain');size=row.get('size','classic')
    large=size=='large'
    f=title_font(title_size(w,size),style);lines=title_lines(row['text'],w,style,size)
    fade=min(.22,(row['end']-row['start'])/3)
    o=round(255*min(1.,(t-row['start'])/fade,(row['end']-t)/fade))
    if o<=0:return
    strip=Image.new('RGBA',img.size);d=ImageDraw.Draw(strip);y=.37*h
    fill=(*ImageColor.getrgb(row.get('color','#ef3639' if large else '#c55245')),o)
    leading=w*(.139 if large else .095)
    width=max(1,w//(245 if large else 315))
    outline=(42,16,27,o) if large else (36,24,31,o)
    ink_bottom=0
    for i,line in enumerate(lines):
        xy=(w/2,y+(i-(len(lines)-1)/2)*leading)
        d.text(xy,line,anchor='mm',font=f,fill=fill,stroke_width=width,stroke_fill=outline)
        ink_bottom=max(ink_bottom,d.textbbox(xy,line,anchor='mm',font=f,stroke_width=width)[3])
    if row.get('subtitle'):
        sub=title_subtitle_font(w);rim=max(1,w//380)
        next_top=ink_bottom+w*.022
        for line in title_subtitle_lines(row['subtitle'],w):
            xy=(w/2,0)
            _,top,_,bottom=d.textbbox(xy,line,anchor='mm',font=sub,stroke_width=rim)
            d.text((xy[0],next_top-top),line,anchor='mm',font=sub,fill=(247,226,207,o),
                   stroke_width=rim,stroke_fill=(38,24,27,o))
            next_top+=bottom-top+w*.010
    img.paste(strip,(0,0),strip)

def fmt(t):
    q=round(t*1000)
    return f"{q//3600000:02d}:{q//60000%60:02d}:{q//1000%60:02d},{q%1000:03d}"

def srt(path,plan,shots,enabled=True,*,karaoke_groups=None):
    rows=[]
    if enabled:
        for e,s in zip(plan['timeline'],shots):
            if karaoke_groups is not None:
                from .caption_karaoke import layout
                for g in karaoke_groups[s['id']]:
                    start,stop=fmt(e['start']+g.start),fmt(min(e['end'],e['start']+g.end))
                    if start==stop:continue
                    _,lines=layout(tuple(x.text for x in g.words),1080)
                    lines=[' '.join(z[1] for z in line) for line in lines]
                    rows.append(f"{len(rows)+1}\n{start} --> {stop}\n"+'\n'.join(lines))
            else:
                for b in s.get('captions',[]):
                    lines=[' '.join(z[1] for z in a) for a in measure_lines(b['text'],1080)]
                    rows.append(f"{len(rows)+1}\n{fmt(e['start']+b['start'])} --> {fmt(min(e['end'],e['start']+b['end']))}\n"+'\n'.join(lines))
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('\n\n'.join(rows)+ ('\n' if rows else ''),encoding='utf-8')
