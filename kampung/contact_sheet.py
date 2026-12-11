"""A native still contact sheet bound to the same episode revision as picture review."""
import hashlib
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from PIL import Image,ImageDraw,ImageFont

from . import editorial
from .set_activity import moment_frame
from .model import private_file,source_hash,write
from .render import Renderer
from .style import json_read

VERSION=1
PANEL=(342,608)
COLS=2
PER_PAGE=6
PADDING=14
CAPTION_HEIGHT=74
FONT=Path(__file__).parent/'assets'/'fonts'/'OpenSans-Bold.ttf'


def _sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):
            h.update(chunk)
    return h.hexdigest()


def _safe_dir(p, *, create=False):
    # Deliberately pick no directory from an episode manifest or CLI argument.
    if p.resolve()!=p.absolute() or p.is_symlink() or (p.exists() and not p.is_dir()):
        raise ValueError('contact sheet output needs a local directory with no symlink')
    if create:p.mkdir(parents=True,exist_ok=True)
    return p


def timing(project,treatment,plan,proof_rows=(),*,proof=False,settlement=()):
    """Selections are integer encoded frame indices, not rounding display labels."""
    fps=project['fps']
    offset=0
    per={}
    if fps!=plan['fps'] or len(treatment['shots'])!=len(plan['timeline']):
        raise ValueError('contact sheet: plan timing does not match source; run plan')
    for i,(s,p) in enumerate(zip(treatment['shots'],plan['timeline'])):
        n=round(s['duration']*fps)
        if n<=0 or (s['id'],n,i,offset)!=(p['id'],p['frames'],p['index'],p['first_frame']):
            raise ValueError('contact sheet: stale or invalid frame plan; run plan')
        per[s['id']]=(s,p,{})
        offset+=n
    if offset!=plan['frames']:
        raise ValueError('contact sheet: plan frame total does not match source; run plan')

    def mark(shot,index,data):
        s,p,samples=per[shot]
        index=max(0,min(p['frames']-1,index))
        if index not in samples:
            samples[index]=dict(shot=shot,world=s['world'],name=s.get('name',shot),
                   frame=p['first_frame']+index,shot_frame=index,local_s=index/fps,
                   episode_s=(p['first_frame']+index)/fps,marks=[])
        samples[index]['marks'].append(data)

    for shot,(s,p,_) in per.items():
        mark(shot,p['frames']//2,dict(kind='shot',id=shot,description=s.get('name',shot)))
        if not proof:continue
        for key in ('activity_view','set_view'):
            if not (a:=s.get(key)):continue
            t=s['duration']*a.get('sample',.5)
            data=dict(kind='place' if key=='activity_view' else 'depth',id=shot,description=a['why'],authored_s=t)
            data['target']=a['expects'] if key=='activity_view' else {k:a[k] for k in ('near','attention','deep')}
            mark(shot,math.floor(t*fps+.5),data)
            if key=='activity_view':
                for moment in a.get('moments',()):
                    mark(shot,moment_frame(moment['t'],fps),dict(kind='routine',id=shot,
                        description=moment['why'],target=a['expects'],authored_s=moment['t']))
    if proof:
        for q in settlement:
            if q['intent']=='hamlet':
                mark(q['shot'],q['shot_frame'],dict(kind='settlement',id=q['world'],
                    description='Compare independent roof and wall shapes in the actual scene.',authored_s=q['local_s'],
                    target=[r['id'] for r in q['candidates']]))
        for r in proof_rows:
            mark(r['shot'],math.floor(r['time']*fps+.5),dict(kind='beat',id=r['beat'],
                 description=r['must_read'],target=r['target'],authored_s=r['time'],issues=r['issues']))
    return [row for _,_,group in per.values() for _,row in sorted(group.items())]


def _label(draw, inp, face, max_px):
    s=' '.join(str(inp).split())
    if draw.textlength(s,font=face)<=max_px:return s
    while s and draw.textlength(s+'…',font=face)>max_px:s=s[:-1]
    return s.rstrip()+'…'


def _font(size):
    return ImageFont.truetype(str(FONT),size,layout_engine=ImageFont.Layout.BASIC)


def _preview_page(folder,number,total,episode,frames,group,fp):
    w,h=PANEL
    cols=min(COLS,len(frames))
    rows=math.ceil(len(frames)/cols)
    width=PADDING+(w+PADDING)*cols
    height=87+(h+CAPTION_HEIGHT+PADDING)*rows+29
    out=Image.new('RGB',(width,height),'#231e1a')
    d=ImageDraw.Draw(out)
    title,small,label,mark=_font(23),_font(13),_font(16),_font(13)
    d.text((PADDING,12),_label(d,f'KitKampung | {episode}',title,width-PADDING*2),font=title,fill='#f4e6d3')
    d.text((PADDING,45),f'Page {number}/{total} · Source {fp[:12]} · {group}',font=small,fill='#dbcca9')
    d.text((PADDING,64),'Still evidence only · Not motion, sound or picture approval',font=small,fill='#d2bea1')
    colors={'shot':'#d4c5ac','place':'#cbd2a8','depth':'#bbd0d8','beat':'#eac08e','settlement':'#ddd698','routine':'#d8e2ae'}
    for i,(f,frame) in enumerate(frames):
        x=PADDING+(w+PADDING)*(i%cols);y=87+(h+CAPTION_HEIGHT+PADDING)*(i//cols)
        out.paste(frame.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y+h+5),_label(d,f"{f['shot']} · t={f['episode_s']:.3f}s",label,w),font=label,fill='#f4e6d3')
        d.text((x,y+h+26),f"Frame {f['frame']} · {f['shot_frame']} in shot · {f['world']}",font=mark,fill='#d6c6ab')
        extras=[a for a in f['marks'] if a['kind']!='shot']
        if extras:
            kinds=', '.join(dict.fromkeys(a['kind'] for a in extras))
            s=kinds.capitalize()+' · '+extras[0]['description']
        else:s=f['name']
        # Put the first purpose on up to two lines. Overlong input remains
        # complete in sheet.json and does not displace the next portrait.
        ink=colors[extras[0]['kind'] if extras else 'shot']
        words=' '.join(s.split()).split(' ')
        head=[]
        while words and d.textlength(' '.join(head+[words[0]]),font=mark)<=w:
            head.append(words.pop(0))
        if head:
            d.text((x,y+h+44),' '.join(head),font=mark,fill=ink)
            if words:d.text((x,y+h+60),_label(d,' '.join(words),mark,w),font=mark,fill=ink)
        else:
            d.text((x,y+h+44),_label(d,s,mark,w),font=mark,fill=ink)
    d.text((PADDING,height-22),'Frames are zero-based. Full proof marks and exact times are in sheet.json.',font=small,fill='#c2ad8c')
    out.save(folder/f'page-{number:03d}.jpg',quality=93,subsampling=0,optimize=True)


def _receipt(ep,folder,expected,panels,project,group):
    path=private_file(ep,folder.relative_to(ep)/'sheet.json')
    loaded=json_read(path)
    frames=loaded.get('frames',[])
    sheets=loaded.get('pages',[])
    if (loaded.get('schema_version')!=VERSION or loaded.get('source_hash')!=expected
        or loaded.get('approval') is not False
        or loaded.get('mode')!=group or loaded.get('capture_size')!=[project['width'],project['height']]
        or loaded.get('fps')!=project['fps'] or loaded.get('renderer')!=project.get('renderer','legacy')
        or [{k:v for k,v in f.items() if k!='native_rgb_sha256'} for f in frames]!=panels
        or len(sheets)!=math.ceil(len(panels)/PER_PAGE)):
        raise ValueError('contact sheet receipt is stale; regenerate into a fresh build/contact-sheet folder')
    if any(not re.fullmatch(r'[0-9a-f]{64}',f.get('native_rgb_sha256','')) for f in frames):
        raise ValueError('contact sheet receipt is missing native frame digests')
    for i,page in enumerate(sheets,1):
        wanted=dict(file=f'page-{i:03d}.jpg',frames=[p['frame'] for p in panels[(i-1)*PER_PAGE:i*PER_PAGE]])
        if any(page.get(key)!=value for key,value in wanted.items()):
            raise ValueError('contact sheet receipt has invalid page coverage or path')
        if _sha(private_file(ep,folder.relative_to(ep)/wanted['file']))!=page.get('sha256'):
            raise ValueError('contact sheet page has changed; keep the draft or regenerate into a fresh folder')
    if source_hash(ep)!=expected:
        raise ValueError('contact sheet source changed during verification; run plan first')
    return dict(loaded,verified=True,directory=folder.relative_to(ep).as_posix())


def run(ep,project,cast,worlds,treatment,plan,*,ed=None,speech_track=None,
        caption_schedule=(),proof=False,verify_only=False):
    expected=plan['source_hash']
    if not re.fullmatch(r'[0-9a-f]{64}',expected) or source_hash(ep)!=expected:
        raise ValueError('contact sheet needs a current plan')
    authored=editorial.evaluate(ed,project,cast,worlds,treatment,plan) if ed and proof else ()
    from . import habitation
    village=habitation.audit(project,cast,worlds,treatment)[1] if proof else ()
    frames=timing(project,treatment,plan,authored,proof=proof,settlement=village)
    if not frames:raise ValueError('contact sheet needs at least one planned shot')
    mode='proof' if proof else 'overview'
    root=_safe_dir(ep/'build'/'contact-sheet',create=not verify_only)
    folder=_safe_dir(root/f'{expected[:16]}-{mode}')
    if folder.exists() or verify_only:return _receipt(ep,folder,expected,frames,project,mode)

    # Render native engine frames, not native-sized upscales. Pages are display
    # copies. Keep just one small batch in memory; nothing writes to final/.
    plots={s['id']:s for s in treatment['shots']}
    manifest=dict(schema_version=VERSION,mode=mode,source_hash=expected,frames=[],pages=[],
      renderer=project.get('renderer','legacy'),fps=project['fps'],
      capture_size=[project['width'],project['height']],display_size=list(PANEL),
      approval=False,limits='Still-only picture evidence. No motion, audio, creative-quality verdict or approval.')
    total=math.ceil(len(frames)/PER_PAGE)
    with TemporaryDirectory(prefix='.sheet-work-',dir=root) as temp:
        staging=Path(temp)/'bundle';staging.mkdir()
        with Renderer(project,cast,worlds,speech_track,treatment=treatment,caption_schedule=caption_schedule) as r:
            for i in range(total):
                batch=[]
                for f in frames[i*PER_PAGE:(i+1)*PER_PAGE]:
                    pic=r.frame(plots[f['shot']],f['local_s'],f['episode_s'])
                    if pic.size!=tuple(manifest['capture_size']):
                        raise ValueError('contact sheet renderer did not return the native frame dimensions')
                    digest=hashlib.sha256(pic.tobytes()).hexdigest()
                    batch.append((f,pic))
                    manifest['frames'].append(dict(f,native_rgb_sha256=digest))
                _preview_page(staging,i+1,total,ep.name,batch,mode,expected)
                p=staging/f'page-{i+1:03d}.jpg'
                manifest['pages'].append(dict(file=p.name,frames=[f['frame'] for f,_ in batch],sha256=_sha(p)))
        if source_hash(ep)!=expected:raise ValueError('contact sheet source changed during capture; run plan first')
        write(staging/'sheet.json',manifest)
        # Promotion is atomic. Never replace another run's or user's files.
        if folder.exists() or folder.is_symlink():
            raise ValueError('contact sheet location appeared during capture; verify the existing run')
        staging.rename(folder)
    return _receipt(ep,folder,expected,frames,project,mode)
