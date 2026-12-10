"""Native-village proof: measured roof and wall exposure plus exact visual receipt."""
import math
import numpy as np

from . import composition,place,timber
from .style import palette

W,H=180,320  # proofs measured at discardable low resolution, not final output
RULE_VERSION=1


def enforced(project):
    return project.get('renderer')=='threejs' and project.get('settlement_gate',False)


def intent(raw):
    place_cfg=raw.get('setting',{})
    authored=place_cfg.get('settlement',{})
    group=place_cfg.get('context')=='village' or authored.get('intent')=='hamlet'
    return group,authored


def selection(project,worlds,treat):
    """Place views only, not every shot that happens to have a rural world ID."""
    explicit=set()
    for shot in treat['shots']:
        if shot['type']=='black':continue
        purpose=shot.get('coverage',{}).get('purpose')
        if shot.get('settlement_view') or purpose=='place' or (shot['type']=='establish' and purpose is None):
            explicit.add(shot['world'])
    first_wide=set();queue=[]
    for shot in treat['shots']:
        if shot['type']=='black':continue
        wid=shot['world'];raw=worlds[wid]
        purpose=shot.get('coverage',{}).get('purpose')
        describes_place=purpose=='place' or (shot['type']=='establish' and purpose is None)
        # Where no explicit establishing shot exists, treat the initial wide
        # without a narrower coverage purpose as the authorial place promise.
        initial_wide=wid not in first_wide and wid not in explicit and shot['type']=='wide' and purpose is None
        if initial_wide:first_wide.add(wid)
        if not (describes_place or initial_wide or shot.get('settlement_view')):continue
        group,authored=intent(raw)
        # P8/earlier explicit settlement declarations used isolated/hamlet
        # independently of the generic village context and per-shot opt-in.
        # Keep that exact old choice unless the project enables the new gate.
        if authored and not enforced(project):
            group=authored['intent']=='hamlet'
        automatic=enforced(project) or (not authored and raw.get('setting',{}).get('context')=='village')
        if (group and automatic) or shot.get('settlement_view') or enforced(project) and not raw.get('setting'):
            queue.append((shot,group,authored))
    return queue


def _clip(c,points):
    src=[c.coordinates(q) for q in points]
    out=[]
    for a,b in zip(src[-1:]+src[:-1],src):
        ia=a[2]>=c.near;ib=b[2]>=c.near
        if ia!=ib:
            t=(c.near-a[2])/(b[2]-a[2])
            out.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,c.near))
        if ib:out.append(b)
    return [(*c.from_camera(p),1./p[2]) for p in out]


class Matte:
    def __init__(self):
        self.depth=np.zeros((H,W),dtype=np.float32)
        self.ids=np.zeros((H,W),dtype=np.int16)
        self.kind=np.zeros((H,W),dtype=np.uint8)
        self.samples=np.ogrid[:H,:W]
    def draw(self,c,pts,index,k):
        vert=_clip(c,pts)
        if len(vert)<3:return
        for v1,v2 in zip(vert[1:],vert[2:]):
            v0=vert[0];xs,ys,zs=zip(v0,v1,v2)
            l=max(0,math.floor(min(xs)));r=min(W,math.ceil(max(xs)))
            t=max(0,math.floor(min(ys)));b=min(H,math.ceil(max(ys)))
            if r<=l or b<=t:continue
            y=self.samples[0][t:b]+.5;x=self.samples[1][:,l:r]+.5
            dx=xs[1]-xs[0];dy=ys[1]-ys[0];ux=xs[2]-xs[0];uy=ys[2]-ys[0]
            den=dx*uy-dy*ux
            if abs(den)<1e-7:continue
            qx=x-xs[0];qy=y-ys[0]
            u=(qx*uy-qy*ux)/den;v=(dx*qy-dy*qx)/den
            inv=zs[0]+u*(zs[1]-zs[0])+v*(zs[2]-zs[0])
            front=(u>=-.00001)&(v>=-.00001)&(u+v<=1.00001)&(inv>=self.depth[t:b,l:r]-1e-7)
            self.depth[t:b,l:r][front]=inv[front]
            self.ids[t:b,l:r][front]=index
            self.kind[t:b,l:r][front]=k


def _rect_shell(o):
    x,z=o['at'];w,d,h=o.get('dimensions',(3.5,2.6,2.45))
    y=o.get('rise',.15);roof=y+h+w*.27; e=y+h
    a,b=x-w*.5,x+w*.5;l,r=z-d*.5,z+d*.5
    low=[(a,y,l),(b,y,l),(b,y,r),(a,y,r)]
    high=[(a,e,l),(b,e,l),(b,e,r),(a,e,r)]
    for j in range(4):
        k=(j+1)%4
        yield [low[j],low[k],high[k],high[j]],1
    f,g=(x,roof,l-.30),(x,roof,r+.30)
    for q in (a-.3,b+.3):
        yield [(q,e-.12,l-.30),f,g,(q,e-.12,r+.30)],2


def _shells(w,p):
    from .three_geometry import enclosure
    decks={d.source['id']:d for d in w.decks}
    for o in w.objects.values():
        name=o['id'];k=o['kind']
        if name in w.neighbors:
            d=w.neighbors[name];cut=d.floor+d.height-.09;floor=d.floor
            faces=[q for q,_ in d.mesh(p)]
        elif k in timber.ENCLOSURES:
            d=decks[name];cut=d.floor+d.height-.18;floor=d.floor
            faces=[r[0] for r in enclosure(d,w.objects.values(),p)]
        elif k=='house' or k=='stilt_house':
            yield o['id'],tuple(_rect_shell(o));continue
        else:continue
        packed=[]
        for q in faces:
            middle=sum(v[1] for v in q)/len(q)
            part=2 if middle>cut else 1 if middle>floor+.26 else 0
            packed.append((q,part))
        yield name,packed


def _obstacles(w,elapsed):
    """Model opaque geometry without asserting full-pixel image semantics."""
    for o in w.objects.values():
        if o['kind']=='authored':
            yield from (pts for pts,part,_ in composition.sample_planes(w,o,None,elapsed) if part['kind']!='line')
    if w.landform and w.landform.terrain:
        yield from (t for t,_,_ in w.landform.terrain.faces)


def _measure(camera,shells,occluders,eligible):
    matte=Matte()
    for j,(name,faces) in enumerate(shells,1):
        for points,k in faces:matte.draw(camera,points,j,k)
    for points in occluders:matte.draw(camera,points,0,0)
    picks=[];partial=[]
    for j,(name,_) in enumerate(shells,1):
        if name not in eligible:continue
        visible=matte.ids==j
        wall=int(np.count_nonzero(visible & (matte.kind==1)))
        roof=int(np.count_nonzero(visible & (matte.kind==2)))
        y,x=np.where(visible & (matte.kind>0))
        span=[int(x.max()-x.min()+1),int(y.max()-y.min()+1)] if len(y) else [0,0]
        row=dict(id=name,roof_px=roof,wall_px=wall,span_px=span)
        # At roughly half phone dimensions, evidence must have both a roof
        # and a vertical wall, not a tiny roof sliver behind other geometry.
        if roof>=12 and wall>=29 and span[0]>=11 and span[1]>=12:
            picks.append(row)
        else:partial.append(row)
    return picks,partial


LIMITS=('Depth-ranked projected native roof/wall and opaque authored/ground geometry; '
        'foliage, actors, open doors, atmosphere and narrative perception still need contact-sheet inspection.')


def audit(project,cast,worlds,treatment):
    from .world import World
    from .zoom import view
    selected={s['id']:(group,a) for s,group,a in selection(project,worlds,treatment)}
    fps=project['fps']
    strict=enforced(project)
    warns=[];rows=[];current=0;runtime={}
    for shot in treatment['shots']:
        wid=shot['world'];n=round(shot['duration']*fps)
        if shot['id'] not in selected:
            current+=n;continue
        group,a=selected[shot['id']]
        cfg=worlds[wid].get('setting',{})
        def warning(code,message):
            warns.append(dict(shot=shot['id'],code=code,message=message,
                 **({'severity':'blocker'} if strict else {})))
        if strict and not cfg:
            warning('SETTLEMENT_CONTEXT_MISSING','Declare a real setting context and landmark for this place reveal, e.g. inhabited village, isolated home/outpost, forest or city.')
            current+=n;continue
        if group and a.get('intent')=='isolated' and strict:
            warning('SETTLEMENT_CONTRADICTORY','An inhabited village reveal cannot be marked isolated. If the shot introduces a lone outpost, declare its actual home/custom/forest context instead.')
        if wid not in runtime:
            runtime[wid]=World(worlds[wid])
        w=runtime[wid]
        pal=palette(shot.get('palette',project['palette']))
        shells=list(_shells(w,pal))
        eligible=set(a.get('homes',[o['id'] for o in w.objects.values() if o['kind'] in place.HOUSES]))
        projections=[]
        for k in sorted({min(n-1,round(n*f)) for f in (.28,.5,.72)}):
            t=k/fps;absolute=(current+k)/fps
            c=view(W,H,shot,t,w,cast,absolute)
            picks,unread=_measure(c,shells,list(_obstacles(w,absolute)),eligible)
            projections.append((len(picks),-abs(k-n*.5),k,picks,unread))
        _,_,k,picks,unread=max(projections,key=lambda r:r[:2])
        if group and len(picks)<2:
            warning('SETTLEMENT_UNCLEAR',
                    f'This inhabited-village reveal separates roof and wall on only {len(picks)} building(s). Show another inhabited structure in a real gap, at useful scale; review the same portrait frame or declare a genuinely isolated location.')
        rows.append(dict(shot=shot['id'],world=wid,intent='hamlet' if group else a.get('intent','isolated'),
            why=a.get('why','Introduce the inhabited place through separately visible dwellings and open routes.'),
            candidates=picks,unread=unread,shot_frame=k,episode_frame=current+k,local_s=k/fps,
            required=bool(group and strict),grid_px=[W,H],limits=LIMITS))
        current+=n
    return warns,rows


def approval_proof(ep,project,cast,worlds,treat,plan,ed=None):
    if not enforced(project):return None
    w,views=audit(project,cast,worlds,treat)
    if w:
        raise ValueError(f"correct settlement reveal before approval: {w[0]['shot']} · {w[0]['message']}")
    if not any(row['required'] for row in views):return None
    from . import contact_sheet
    try:
        sheet=contact_sheet.run(ep,project,cast,worlds,treat,plan,ed=ed,proof=True,verify_only=True)
    except (FileNotFoundError,ValueError) as exc:
        raise ValueError('current village still proof required: run contact-sheet --proof and inspect the actual roofs and walls. '+str(exc)) from exc
    import hashlib,json
    return hashlib.sha256(json.dumps(dict(version=RULE_VERSION,views=views,
        sheets=sheet['pages'],source=plan['source_hash']),sort_keys=True).encode()).hexdigest()
