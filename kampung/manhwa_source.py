"""Reference-preserving vector art with an articulated pose bind.

The runtime consumes reviewed path/gradient records, never SVG markup or
raster reference plates. The existing pose/terrain engine still owns joints.
"""
from functools import lru_cache
from math import atan2, cos, dist, hypot, pi, radians, sin
from pathlib import Path
from types import SimpleNamespace
import json
import numpy as np
from PIL import Image,ImageDraw

from .motion import clamp, ease, mix, sample
from .style import colour
from . import character_v3 as v3, facing

VERSION='manhwa_v3_source'
SOURCE_SHA='86da2f061460a854f0bbd1f62f76b48566b1452677eb604500e2955c1706dbd3'

def enabled(a):return a.get('illustration',{}).get('version')==VERSION

@lru_cache(maxsize=1)
def source():
    q=json.loads(Path(__file__).with_name('character_assets').joinpath('manhwa_source.json').read_text())
    if q.get('source_sha256')!=SOURCE_SHA:raise ValueError('Unexpected Manhwa source table')
    return q

def _flatten(a):
    if 'o' in a:
        x,y,rx,ry=a['o']
        return [(tuple((x+rx*cos(j*pi/32),y+ry*sin(j*pi/32)) for j in range(64)),True)]
    paths=[];p=[];x=y=0.
    for op,*v in a['p']:
        if op=='M':
            if p:paths.append((tuple(p),False))
            x,y=v;p=[(x,y)]
        elif op=='L':
            x,y=v;p.append((x,y))
        elif op=='Z':
            paths.append((tuple(p),True));p=[]
        else:
            n=12 if op=='Q' else 18
            for i in range(1,n+1):
                u=i/n;a0=1.-u
                if op=='Q':a1=2*a0*u;p.append((a0*a0*x+a1*v[0]+u*u*v[2],a0*a0*y+a1*v[1]+u*u*v[3]))
                else:p.append((a0**3*x+3*a0*a0*u*v[0]+3*a0*u*u*v[2]+u**3*v[4],
                               a0**3*y+3*a0*a0*u*v[1]+3*a0*u*u*v[3]+u**3*v[5]))
            x,y=v[-2:]
    if p:paths.append((tuple(p),False))
    return paths

@lru_cache(maxsize=12)
def tables(name,key):
    return tuple((kind,tuple(_flatten(q)),q['f'],q['s'],q['w'])
                 for kind,q in source()['views'][name][key])

def _gradient(tile,poly,name,local):
    def rgb(x):return local(x)[:3]
    g=source()['grad'][name]
    xs,ys=zip(*poly)
    left=max(0,int(min(xs))-1);top=max(0,int(min(ys))-1)
    right=min(tile.layer.width,int(max(xs))+2);bottom=min(tile.layer.height,int(max(ys))+2)
    if right<=left or bottom<=top:return
    w,h=right-left,bottom-top
    m=Image.new('L',(w,h))
    ImageDraw.Draw(m).polygon([(x-left,y-top) for x,y in poly],fill=255)
    yy,xx=np.ogrid[top:bottom,left:right]
    ux=(xx-min(xs))/max(1.,max(xs)-min(xs))
    uy=(yy-min(ys))/max(1.,max(ys)-min(ys))
    if g['radial']:
        u=np.hypot(ux-g.get('cx',.5),uy-g.get('cy',.5))/g.get('r',.5)
    else:
        x=g.get('x1',0.);y=g.get('y1',0.)
        dx=g.get('x2',1.)-x;dy=g.get('y2',0.)-y
        u=((ux-x)*dx+(uy-y)*dy)/max(.00001,dx*dx+dy*dy)
    knots,cols,alpha=zip(*g['stops']);cols=[rgb(x) for x in cols]
    a=np.empty((h,w,4),np.uint8)
    for i in range(3):a[:,:,i]=np.interp(u,knots,[q[i] for q in cols]).round().astype('uint8')
    a[:,:,3]=np.uint8(np.round(np.asarray(m)*np.interp(u,knots,alpha)))
    tile.layer.alpha_composite(Image.fromarray(a),(left,top))

def paint(tile,rec,transform,scale,local):
    _,paths,fill,stroke,width=rec
    edge=None if stroke=='none' else tuple(local(stroke)[:3])
    sw=max(1,round(width*scale*tile.upscale))
    for poly,closed in paths:
        # Subdivide straight seams as well as Beziers before skinning, so a
        # long cuff/pants edge bends over its actual knee without a kink.
        pp=[]
        for i,a in enumerate(poly):
            if i:
                b=poly[i-1];n=int(dist(a,b)//8)
                for j in range(1,n+1):
                    t=j/(n+1);pp.append(tile.xy(transform(mix(b[0],a[0],t),mix(b[1],a[1],t))))
            pp.append(tile.xy(transform(*a)))
        if fill!='none' and len(pp)>2:
            if fill in source()['grad']:_gradient(tile,pp,fill,local)
            else:tile.draw.polygon(pp,fill=tuple(local(fill)[:3]))
        if edge and len(pp)>1:
            line=pp+[pp[0]] if closed else pp
            tile.draw.line(line,fill=edge,width=sw,joint='curve')
            if sw>=2:
                h=sw*.5
                for x,y in (line[0],line[-1]):
                    tile.draw.ellipse((x-h,y-h,x+h,y+h),fill=edge)

# Perspective illustration keys are deliberately drawn from the reference
# cardinals, not the old mannequin. These sculpted x/y cages define a front
# oblique and a rear oblique; no independent artwork exists in the input.
CAGES={
    'qfront':{'face':(.90,6.0,0.),'backhair':(.88,-4.0,0.),'neck':(.88,2.3,0.),
              'torso':(.87,0.0,0.),'arm0':(.90,0.5,.3),'arm1':(.81,-1.7,1.7),
              'trousers':(.90,1.4,0.),'shoe0':(.96,4.1,0.),'shoe1':(.91,4.8,-1.7)},
    'qrear':{'face':(.91,4.4,0.),'backhair':(.89,-2.9,0.),'neck':(.91,1.2,0.),
              'torso':(.90,0.6,0.),'arm0':(.81,2.7,-1.4),'arm1':(.95,-.3,.2),
              'trousers':(.91,.8,0.),'shoe0':(.91,2.8,-1.4),'shoe1':(.94,3.6,0.)}
}

def view_key(theta):
    a=abs(facing.wrap(theta))
    if a<=61.:
        return 'front','qfront',ease(a/61.,'smooth')
    if a<122.:
        bend=(90.-a)/(29. if a<90. else 32.)
        return 'side','profile',bend
    return 'rear','qrear',ease((180.-a)/58.,'smooth')

def cage(key,kind,x,y,u):
    if key=='profile':
        # Perspective profile stays true at 90°. Slightly open shoulder,
        # forehead and toes on approach to or departure from its drawing.
        dx=(x-120.)
        reach={'face':4.,'neck':1.8,'torso':1.9,'shoe0':2.,'shoe1':-1.2}.get(kind,0.)
        return 120.+dx*(1.-.11*abs(u))+reach*u,y
    k,dx,dy=CAGES[key].get(kind,(1.,0.,0.))
    extra=0.
    if kind=='face':
        # Distinct cheek/jaw turn in the diagonal cage. Eyes and brows
        # follow the angular plane without stamping another face.
        t=ease(clamp((y-64.)/22.),'smooth')*(1.-ease(clamp((y-102.)/20.),'smooth'))
        extra=t*3.35*clamp((x-129.)/22.,0.,1.)
    if kind.startswith('shoe'):extra=4.*clamp((y-461.)/21.)*clamp((x-93.)/47.)
    return 120.+(x-120.)*mix(1.,k,u)+(extra+dx)*u,y+dy*u

def bind(world,design,actor,t,c,m):
    """Neutral physical bind at the current location and current world heading."""
    from .terrain_motion import pose
    at=sample(actor['path'],t,'at')
    # Standing reference is calibrated before stance/lift or weighted hip
    # motion. Terrain comes from the same support solver as the live rig.
    h=world.path_support(at,continuous=True)
    flat=SimpleNamespace(path_support=lambda at,**_:h)
    event=dict(t=0.,act='idle',face='front')
    a=dict(path=[dict(t=0.,at=at)],acting=[event])
    q=pose(flat,design,a,0.,c,orientation=dict(at=at,body=m['body_yaw'],event=event,walk_history=False))
    floor=[c.point((p[0],y,p[2])) for p,y in zip(q['feet'],q['heel_y'])]
    mid=c.point((at[0],h,at[1]))
    if mid is None:return None
    unit=c.pixels((at[0],h,at[1]))*m['height']/460.
    # Baseline artist chart is straight and on the same ground plane.
    # Head and limb motion are deviations from this neutral physical stance.
    return q,mid,unit,floor

def _sub(a,b):
    if None in (a,b):return (0.,0.)
    return a[0]-b[0],a[1]-b[1]

def blend(a,b,u):return (mix(a[0],b[0],u),mix(a[1],b[1],u))

class Warps:
    def __init__(self,world,design,actor,c,t,m,rest,unit,elapsed,wind,contacts):
        self.m=m;self.c=c;self.unit=unit
        q,mid,_,floor=rest
        self.mid=mid
        self.far_near=tuple(sorted((0,1),key=lambda i:c.depth(q['knees'][i])))
        self.left_right=tuple(sorted((0,1),key=lambda i:(c.point(q['hips'][i]) or (i,0))[0]))
        self.grip={i:max((contacts or {}).get(i,(None,0.))[1],
                         1. if ('left_hand' if i==0 else 'right_hand') in design.get('_hand_mounts',()) else 0.)
                   for i in (0,1)}
        self.j={k:_sub(c.point(m[k]),c.point(q[k])) for k in ('hip','chest','head')}
        for k in ('hips','knees','feet','shoulders','elbows','hands'):
            self.j[k]=[_sub(c.point(m[k][i]),c.point(q[k][i])) for i in (0,1)]
        self.heel=[];self.sole=[];self.floor=[]
        for i in (0,1):
            a=m['feet'][i];b=q['feet'][i]
            actual=c.point((a[0],m['heel_y'][i],a[2]))
            ref=c.point((b[0],q['heel_y'][i],b[2]))
            dv=_sub(actual,ref)
            # Preserve each real support height on slopes/steps. Pure
            # perspective changes are already resolved in the posed tokens.
            dy=(m['heel_y'][i]-q['heel_y'][i])*c.pixels(a)
            # At rest, keep the author's near/far sole heights, not the
            # camera's foreshortened spacing of two physical heel marks.
            # The delta still follows actual support elevation and swing.
            self.heel.append(dv)
            self.sole.append(actual)
            self.floor.append(dy)
        self.hair=v3.hair_response(world,actor,t,t if elapsed is None else elapsed,m,c,
             world.data.get('wind',0.) if wind is None else wind,design) if design.get('hair')=='long' else ((0.,0.),)*3

    def base(self,x,y):return (self.mid[0]+(x-120.)*self.unit,self.mid[1]+(y-482.)*self.unit)
    def side(self,j,key):
        return self.far_near[j] if key=='side' else self.left_right[j]

    def segment(self,x,y,lo,hi,x0,x1,a,b):
        # Move the two endpoints with the rig while rotating the authored
        # cross-section around their axis. Identity at the SVG neutral bind.
        u=clamp((y-lo)/(hi-lo))
        delta=blend(a,b,u)
        off=(x-mix(x0,x1,u))*self.unit
        vx=(x1-x0)*self.unit+b[0]-a[0]
        vy=(hi-lo)*self.unit+b[1]-a[1]
        ox=(x1-x0)*self.unit;oy=(hi-lo)*self.unit
        ang=atan2(vy,vx)-atan2(oy,ox)
        return delta[0]+off*(cos(ang)-1.),delta[1]+off*sin(ang)

    def bend(self,x,y,levels,centres,dirs):
        k=next((i for i in range(len(levels)-1) if y<=levels[i+1]),len(levels)-2)
        def pass_at(i):
            return self.segment(x,y,levels[i],levels[i+1],centres[i],centres[i+1],dirs[i],dirs[i+1])
        if k>0 and abs(y-levels[k])<12.:
            return blend(pass_at(k-1),pass_at(k),ease((y-levels[k]+12.)/24.,'smooth'))
        if k<len(levels)-2 and abs(y-levels[k+1])<12.:
            return blend(pass_at(k),pass_at(k+1),ease((y-levels[k+1]+12.)/24.,'smooth'))
        return pass_at(k)

    def art(self,kind,key,theta,x,y):
        h=self.j
        if kind in ('face','backhair'):
            if self.hair!=((0.,0.),)*3 and y>83.:
                x,y=v3.strand(x,y,self.hair,kind=='backhair')
            dp=h['head']
        elif kind=='neck':
            dp=blend(h['head'],h['chest'],ease(clamp((y-100.)/27.),'smooth'))
        elif kind=='torso':
            dp=blend(h['chest'],h['hip'],ease(clamp((y-151.)/111.),'smooth'))
            if key!='side' and 124.<y<182.:
                pos=0 if x<120. else 1
                q=ease(clamp((abs(x-120.)-24.)/28.),'smooth')*ease(clamp((y-124.)/46.),'smooth')
                dp=blend(dp,h['shoulders'][self.side(pos,key)],q)
        elif kind.startswith(('arm','sleeve')):
            j=self.side(int(kind[-1]),key)
            p,q,r=(h[k][j] for k in ('shoulders','elbows','hands'))
            if key=='side':
                centres=(104.,108.,108.) if theta>=0. else (136.,132.,132.)
            elif int(kind[-1])==0:centres=(81.,80.,76.)
            else:centres=(159.,160.,164.)
            dp=self.bend(x,y,(149.,215.,277.),centres,(p,q,r))
            g=self.grip[j]*ease(clamp((y-235.)/41.),'smooth')
            if g>0. and kind.startswith('arm'):
                wrist=self.c.point(self.m['hands'][j])
                elbow=self.c.point(self.m['elbows'][j])
                if wrist and elbow:
                    dx=wrist[0]-elbow[0];dy=wrist[1]-elbow[1];d=max(.001,hypot(dx,dy))
                    tx,ty=dx/d,dy/d
                    # Retarget the artist's drawn fingers onto the same
                    # physical grip. Fold the palm instead of letting an
                    # idle long hand pierce the carried object.
                    w=(x-centres[-1])*self.unit*.84
                    v=(y-275.)*self.unit*.34
                    goal=(wrist[0]+ty*w+tx*v,wrist[1]-tx*w+ty*v)
                    bx,by=self.base(x,y)
                    return blend((bx+dp[0],by+dp[1]),goal,g)
        elif kind.startswith('shoe'):
            j=self.side(int(kind[-1]),key)
            dp=self.heel[j]
            # Each original sole moves as a rigid shell on the actual heel
            # during stance and lift; no generated hull or image stamp.
        else:
            def leg(j):
                i=self.side(j,key)
                ds=[h['hips'][i],h['knees'][i],h['feet'][i],self.heel[i]]
                if key=='side':
                    cx=(115.,108.,108.,109.) if j==0 else (124.,133.,132.,135.)
                    if theta<0.:cx=tuple(240.-a for a in cx)
                else:cx=(101.,101.,99.,99.) if j==0 else (139.,139.,141.,141.)
                if y<281.:return blend(h['hip'],ds[0],ease(clamp((y-244.)/37.),'smooth'))
                v=self.bend(x,y,(281.,371.,447.,466.),cx,ds)
                if y<323.:
                    # Real waistband and hips are a common suspension;
                    # divergence begins below the fork, not at the belt.
                    return blend(ds[0],v,ease(clamp((y-281.)/42.),'smooth'))
                return v
            if kind=='trousers':dp=blend(leg(0),leg(1),ease(clamp((x-111.)/18.),'smooth'))
            else:dp=leg(int(kind[-1]))
        a,b=self.base(x,y)
        return a+dp[0],b+dp[1]

@lru_cache(maxsize=24)
def cloth_widths(name,key,j):
    # Measure actual intersections of the source trousers at thigh, knee,
    # calf and cuff, instead of falling back to the legacy limb radii.
    kind='leg'+str(j) if key=='side' else 'trousers'
    poly=next(row[1][0][0] for row in tables(name,key) if row[0]==kind)
    result=[]
    for y in (273.,319.,371.,406.,448.,457.):
        sides=[]
        for a,b in zip(poly,(*poly[1:],poly[0])):
            if min(a[1],b[1])<=y<max(a[1],b[1]):
                t=(y-a[1])/(b[1]-a[1]);sides.append(mix(a[0],b[0],t))
        sides.sort()
        if key!='side':
            q=[]
            for x0,x1 in zip(sides[::2],sides[1::2]):
                a,b=(x0,min(x1,120.)) if j==0 else (max(x0,120.),x1)
                if b>a:q.extend((a,b))
            sides=q
        if len(sides)<2:return ()
        result.append(((sides[0]+sides[-1])*.5,(sides[-1]-sides[0])*.5))
    return tuple(result)


def fold_bridges(tile,warp,name,key,theta,local):
    # The independently moving trouser panels overlap at a deep bend. A
    # source-width panel keeps fabric joined across the visible inner knee
    # instead of allowing the shared trouser outline to self-intersect.
    h=warp.m
    if h['action'] not in ('sit_down','sit','seated','stand_up','crouch_down','crouched',
                           'crouch_up','crouch','bend','reach_low','reach_low_hold','straighten','bed_sit'):
        return
    def vector(a,b):return b[0]-a[0],b[1]-a[1]
    def normal(v):
        n=hypot(*v)
        return (-v[1]/n,v[0]/n) if n>.001 else (1.,0.)
    for j in (1,0):
        width=cloth_widths(name,key,j)
        if len(width)!=6:continue
        yn=(273.,319.,371.,406.,448.,457.)
        cx=[240.-x if theta<0. and key=='side' else x for x,_ in width]
        right='leg'+str(j)
        pts=[warp.art(right,key,theta,x,y) for x,y in zip(cx,yn)]
        a=normal(vector(pts[0],pts[2]));b=normal(vector(pts[2],pts[-1]))
        # At ordinary extension the author-made continuous pants already
        # suffice; no duplicate geometry for a standing reference plate.
        gain=ease(clamp((1.-a[0]*b[0]-a[1]*b[1]-.28)/.78),'smooth')
        if gain<.08:continue
        sl=[]
        sr=[]
        for i,((x,y),(_,w)) in enumerate(zip(pts,width)):
            nx,ny=normal(vector(pts[max(0,i-1)],pts[min(5,i+1)]))
            rr=w*warp.unit*mix(.42,.85,gain)
            sl.append((x+nx*rr,y+ny*rr));sr.append((x-nx*rr,y-ny*rr))
        ink=local('#343b49') if j==1 else local('#414a5c')
        tile.shape(sl+sr[::-1],ink,local('#343039'),max(.40,warp.unit*.88),2)


FACE_KEYS={
 'rana':{
  'front':'ear0 ear1 face face_shade brow0 eye0 iris0 spark0 lid0 brow1 eye1 iris1 spark1 lid1 nose mouth mouth_light hair shimmer0 shimmer1 strands',
  'side':'face face_shade ear0 ear_line brow0 eye0 iris0 spark0 mouth mouth_light hair shimmer0 strands',
  'rear':'ear0 ear1 face hair shimmer0 strands'},
 'ika':{
  'front':'ear0 ear1 face face_shade brow0 eye0 iris0 spark0 lid0 blush0 brow1 eye1 iris1 spark1 lid1 blush1 nose mouth mouth_light hair shimmer0 shimmer1 wave0 wave1 strands',
  'side':'face face_shade ear0 ear_line brow0 eye0 iris0 spark0 mouth mouth_light blush0 hair shimmer0 strands',
  'rear':'hair shimmer0 shimmer1 strands'}}

@lru_cache(maxsize=16)
def named_head(name,key,left):
    if key in ('qfront','qrear'):
        # These are the independently drawn manhwa diagonal head assets,
        # for which no source sheet counterpart exists. Only those new
        # angle keys are shared with the previous staged illustration.
        return v3.view_data(name,'head',key,left)
    rows=tables(name,key)
    q={name:row[1:] for name,row in zip(FACE_KEYS[name][key].split(),[r for r in rows if r[0]=='face'])}
    q.update({k:r[1:] for k,r in zip(('hair_far','hair_far_strokes'),[r for r in rows if r[0]=='backhair'])})
    return v3.reflect(q) if left and key=='side' else q


def head_instances(name,theta):
    a,b,w,left=v3.variants(theta)
    if w<1.e-10 and a in ('front','side','rear') and not (left and a=='side'):return None
    if w>1.-1.e-10 and b in ('front','side','rear') and not (left and b=='side'):return None
    m=named_head(name,a,left);n=named_head(name,b,left)
    tags=('hair_far','hair_far_strokes')+v3.HEAD_ORDER
    out=[]
    for tag in tags:
        q=v3.shape_between(m.get(tag),n.get(tag),w)
        if not q:continue
        geom,fill,stroke,sw=q
        if isinstance(fill,tuple):
            fill='#'+''.join(f'{round(mix(i,j,fill[2])):02x}' for i,j in zip(colour(fill[0]),colour(fill[1])))
        if isinstance(stroke,tuple):
            stroke='#'+''.join(f'{round(mix(i,j,stroke[2])):02x}' for i,j in zip(colour(stroke[0]),colour(stroke[1])))
        out.append((('backhair' if tag.startswith('hair_far') else 'face',geom,fill,stroke,sw),tag))
    return out


def draw_reference(tile,world,design,actor,t,c,m,mouth,keep,*,elapsed=None,wind=None,contacts=None):
    from .character_art import delta
    bd=facing.wrap(m['body_angle']);hd=facing.wrap(m['head_angle'])
    name=design['illustration']['model']
    from .performance import source as resolve
    actor,t=resolve(actor,t)
    rest=bind(world,design,actor,t,c,m)
    if not rest:return
    warp=Warps(world,design,actor,c,t,m,rest,rest[2],elapsed,wind,contacts)
    h=m['height']
    ck,cr,cu=view_key(bd)
    hk,hr,hu=view_key(hd)
    body=tables(name,ck);head=tables(name,hk)
    n=head_instances(name,hd)
    if n is None:n=[(q,None) for q in head if q[0] in ('face','backhair')]
    rows=[(q,tag) for q,tag in n if q[0]=='backhair']+[(q,None) for q in body if q[0] not in ('face','backhair')]+[(q,tag) for q,tag in n if q[0]=='face']
    face_index=0
    last=None
    bridged=False
    # The authored colour management is unchanged in neutral light.
    # World practical lights are still applied by the Hybrid compositor.
    local=colour
    def plane(kind,key):
        if kind.startswith(('arm','sleeve','shoe','leg')):
            j=warp.side(int(kind[-1]),key)
            if kind.startswith(('arm','sleeve')):return [m[x][j] for x in ('shoulders','elbows','hands')],.025*h
            if kind.startswith('shoe'):return [m['feet'][j],(m['feet'][j][0],m['heel_y'][j],m['feet'][j][2])],.029*h
            return [m[x][j] for x in ('hips','knees','feet')],.029*h
        return {'backhair':([m['head'],m['chest']],.016*h),'face':([m['head']],.048*h),
                'trousers':([m['hip'],m['knees'][0],m['feet'][0]],.019*h),
                'neck':([m['head'],m['chest']],.031*h),'torso':([m['chest'],m['hip']],.042*h)}[kind]
    for row,tag in rows:
        kind=row[0];headpart=kind in ('face','backhair')
        key,cid,f,theta=(hk,hr,hu,hd) if headpart else (ck,cr,cu,bd)
        ident=kind,key
        if last is not None and ident!=last:keep(*plane(*last))
        last=ident
        if not bridged and kind.startswith(('leg','trousers')):
            fold_bridges(tile,warp,name,ck,bd,local)
            bridged=True
        opposite=theta<0.
        opening=mouth and mouth[0]>.12 and abs(hd)<106.
        if kind=='face':
            face_index+=1
        original_centre=101.5 if key=='side' else 103.
        talking_key=((9,10) if key=='side' else ((18,19) if name=='ika' else (16,17)))
        speaking=(kind=='face' and (tag in ('mouth','mouth_light') if tag else key!='rear' and face_index in talking_key))
        def transform(x,y):
            if tag is None:
                if opposite and key!='side':
                    x,y=cage(cid,kind,240.-x,y,f)
                    x=240.-x
                else:
                    x,y=cage(cid,kind,x,y,f)
                    if opposite:x=240.-x
            eyes=(6,7,8) if key=='side' else ((6,7,8,9,12,13,14,15) if name=='ika' else (6,7,8,9,11,12,13,14))
            lid,brow,mood,gaze=m.get('perception',(0.,0.,0.,0.))
            if kind=='face' and abs(hd)<106. and (tag.startswith(('eye','iris','spark','lid')) if tag else face_index in eyes) and 65.<y<87.:
                blink=1.-ease(clamp(1.-abs((t%4.17)-.12)/.095),'smooth')
                y=77.8+(y-77.8)*clamp(blink*(1.+lid*.53),.18,1.35)
                if tag and tag.startswith(('iris','spark')):x+=gaze*1.25
            if tag and tag.startswith('brow'):y+=brow*2.45
            if tag=='mouth':y-=mood*(1.-abs(x-123.)/30.)*1.6
            return warp.art(kind,key,theta,x,y)
        if speaking and opening:
            if tag=='mouth' or (tag is None and face_index==talking_key[0]):
                pts=row[1][0][0]
                x=sum(a for a,_ in pts)/len(pts)
                y=sum(b for _,b in pts)/len(pts)
                q=transform(x,y)
                r0=warp.unit*(5.3+2.5*mouth[1])
                r1=warp.unit*(.6+3.1*mouth[0])
                # Hand-authored speaking aperture; anchored to original
                # lip position, not a re-styled static face.
                tile.oval(q,(1.,0.),(0.,1.),r0,r1,local('#54323a'),local('#9f6264'),warp.unit*.77)
            continue
        paint(tile,row,transform,warp.unit,local)
    if last is not None:keep(*plane(*last))
