"""Manhwa V3 art, driven by the established articulated metric rig.

The bundled path table is a code/data port of supplied art, not an external
raster or an SVG interpreter. All yaw samples have one silhouette/matte.
"""
from copy import copy
from functools import lru_cache
from math import cos,sin,pi,radians,hypot
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageChops

from .motion import clamp,ease,mix,sample
from .style import colour,tint
from . import facing

VERSION='manhwa_v3'
ANGLE=(0.,48.,90.,136.,180.)
KEY=('front','qfront','side','qrear','rear')
POSE_COLORS={'rana':'#bfa188','ika':'#8daab5'}
TINTS={'skin':'#e8b89a','hair':'#302a32','shirt':None}
HEAD_ORDER=('ear0','ear1','face','face_shade','ear_line','blush0','blush1','brow0','brow1',
            'eye0','eye1','iris0','iris1','spark0','spark1','lid0','lid1','nose',
            'mouth','mouth_light','hair','shimmer0','shimmer1','wave0','wave1','strands')
BODY_ORDER=('shirt','fold','cuff','folds','glint','collar0','collar1','collar_edge','placket','button')


def enabled(design):
    return design.get('illustration',{}).get('version')==VERSION


def modern(design):
    return design.get('illustration',{}).get('version') in (VERSION,'manhwa_v3_source','manhwa_v8','kampung_riso','organic_v2')


@lru_cache(maxsize=1)
def library():
    with Path(__file__).with_name('character_assets').joinpath('manhwa_v3.json').open(encoding='utf-8') as f:
        return json.load(f)


def model(design):return design['illustration']['model']


def lod(head_px):
    """Stable pixel-scale filtering for small decoration, not silhouette/yaw."""
    return ease(clamp((head_px-15.)/42.),'smooth')


def variants(angle):
    ang=facing.wrap(angle)
    # Exact opposite sides share the single authored rear datum.
    val=abs(ang)
    for i,(a,b) in enumerate(zip(ANGLE,ANGLE[1:])):
        if val<=b:
            u=ease((val-a)/(b-a),'smooth')
            return KEY[i],KEY[i+1],u,ang<0
    return 'rear','rear',0.,False


@lru_cache(maxsize=1)
def tables():
    def node(row):
        if 'oval'in row:
            x,y,rx,ry=row['oval']
            curves=[(tuple((x+rx*cos(i*pi/20),y+ry*sin(i*pi/20)) for i in range(40)),True)]
        else:
            curves=[];out=[];xy=(0,0)
            for op,*c in row['curves']:
                if op=='M':
                    if out:curves.append((tuple(out),False))
                    xy=tuple(c);out=[xy]
                elif op=='L':
                    xy=tuple(c);out.append(xy)
                elif op=='Z':
                    curves.append((tuple(out),True));out=[]
                else:
                    a,b=xy
                    n=10 if op=='Q' else 14
                    for j in range(1,n+1):
                        t=j/n;v=1-t
                        if op=='Q':
                            out.append((v*v*a+2*v*t*c[0]+t*t*c[2],v*v*b+2*v*t*c[1]+t*t*c[3]))
                        else:
                            out.append((v**3*a+3*v*v*t*c[0]+3*v*t*t*c[2]+t**3*c[4],
                                        v**3*b+3*v*v*t*c[1]+3*v*t*t*c[3]+t**3*c[5]))
                    xy=tuple(c[-2:])
            if out:curves.append((tuple(out),False))
        return curves,row['fill'],row['stroke'],row['sw']
    return {model:{body:{view:{key:node(r) for key,r in slots.items()} for view,slots in src.items()}
                  for body,src in d.items()} for model,d in library()['models'].items()}


def area(a):
    return sum(x*w-y*z for (x,y),(z,w) in zip(a,(*a[1:],a[0])))


@lru_cache(maxsize=1600)
def walk_path(points, closed, n):
    if not points:return ()
    if closed and area(points)<0:points=tuple(reversed(points))
    p=(*points,points[0]) if closed else points
    d=np.zeros(len(p))
    coords=np.asarray(p)
    if len(p)>1:d[1:]=np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))
    t=np.linspace(0,d[-1],n,endpoint=not closed)
    a=np.interp(t,d,coords[:,0]);b=np.interp(t,d,coords[:,1])
    return tuple(zip(a,b))


@lru_cache(maxsize=1600)
def align(A,B,closed):
    n=max(14,min(92,max(len(A),len(B))))
    x=walk_path(A,closed,n);y=walk_path(B,closed,n)
    if closed:
        z=np.asarray(y);a=np.asarray(x)
        # Landmark alignment in the same head coordinates, with no bitmap or
        # hidden second face to alpha-dissolve. Only the vertices move.
        r=min(range(n),key=lambda i:np.square(np.roll(z,i,axis=0)-a).sum())
        y=y[-r:]+y[:-r] if r else y
    elif sum(hypot(a-x,b-y) for (a,b),(x,y) in zip(x,y))>sum(
            hypot(a-x,b-y) for (a,b),(x,y) in zip(x,reversed(y))):
        y=tuple(reversed(y))
    return x,y


def reflect(src):
    # Opposite side is a vector counterpart of the appropriate angle, not
    # a front/profile plate sold as a 3/4 image. Front/rear stay unreflected.
    out={}
    switch=('ear','brow','eye','iris','spark','lid','blush')
    for k,(rings,fill,stroke,width) in src.items():
        nk=k[:-1]+('1' if k[-1]=='0' else '0') if k[-1] in '01' and k[:-1] in switch else k
        out[nk]=([(tuple((240-x,y) for x,y in poly),cl) for poly,cl in rings],fill,stroke,width)
    return out


@lru_cache(maxsize=96)
def view_data(name,section,key,opposite):
    source=tables()[name][section].get(key,{})
    return reflect(source) if opposite and key not in ('front','rear') else source


def _vanish(a,q,closed):
    center=(sum(x for x,_ in a)/len(a),sum(y for _,y in a)/len(a))
    return tuple((mix(center[0],x,q),mix(center[1],y,q)) for x,y in a),closed


def shape_between(A,B,u):
    if not A and not B:return None
    if not A or not B:
        if (not A and u<=.007) or (not B and u>=.993):return None
        rings,fill,stroke,w=A or B
        g=1.-u if A else u
        return [_vanish(a,g,cl) for a,cl in rings],fill,stroke,w*max(.03,g)
    if u<=1.e-8:return A
    if u>=1.-1.e-8:return B
    x,f,st,sw=A;y,g,st2,s2=B
    rings=[]
    for i in range(max(len(x),len(y))):
        a,ca=x[i] if i<len(x) else (None,False)
        b,cb=y[i] if i<len(y) else (None,False)
        if a is None or b is None:
            rings.append(_vanish(a or b,1.-u if a is not None else u,ca if a is not None else cb))
        else:
            a,b=align(a,b,ca and cb)
            rings.append((tuple((mix(x,X,u),mix(y,Y,u)) for (x,y),(X,Y) in zip(a,b)),ca and cb))
    def blend(c,d):
        return (c,d,u) if c!=d and c.startswith('#') and d.startswith('#') else (c if u<.5 else d)
    return rings,blend(f,g),blend(st,st2),mix(sw,s2,u)


def surface(tag):
    if tag in ('ear0','ear1','face','face_shade','neck','neck_shade','bare_arm','arm_shade'):return 'skin'
    if tag.startswith(('hair','shimmer','wave','strand')):return 'hair'
    if tag in BODY_ORDER:return 'shirt'
    return None


def base_color(value,surface,name,design,local):
    if isinstance(value,tuple):
        a,b,u=value
        return tint(base_color(a,surface,name,design,local),base_color(b,surface,name,design,local),u)
    orig=colour(value);key=surface
    if key=='shirt':source=POSE_COLORS[name];dest=design['shirt']
    elif key=='skin':source=TINTS[key];dest=design['skin']
    elif key=='hair':source=TINTS[key];dest=design['hair_color']
    else:return local(value)
    origin=colour(source);target=colour(dest)
    d=tuple(int(clamp(a+(b-c)*.82,0,255)) for a,b,c in zip(orig,target,origin))
    return local('#'+''.join(f'{x:02x}' for x in d))


def aperture_mask(tile,points,gradient,colors):
    xy=[tile.xy(x) for x in points]
    left=max(0,int(min(x for x,_ in xy))-2);top=max(0,int(min(y for _,y in xy))-2)
    right=min(tile.layer.width,int(max(x for x,_ in xy))+3);btm=min(tile.layer.height,int(max(y for _,y in xy))+3)
    if right<=left or btm<=top:return
    x,y=xy[0]
    w,h=right-left,btm-top
    alpha=Image.new('L',(w,h));draw=ImageDraw.Draw(alpha)
    draw.polygon([(x-left,y-top) for x,y in xy],fill=255)
    yy,xx=np.ogrid[0:h,0:w]
    if gradient['kind']=='radialGradient':
        v=np.clip(np.hypot((xx-(w-1)/2)/max(1.,w*.5),(yy-(h-1)/2)/max(1.,h*.5)),0.,1.)
    else:
        gx,gy=gradient['x2'],gradient['y2']
        v=np.clip((xx*gx/max(1,w-1)+yy*gy/max(1,h-1))/max(.5,gx*gx+gy*gy),0.,1.)
    rows=gradient['stops'];stops=[a[0] for a in rows]
    pixels=np.empty((h,w,4),np.uint8)
    for j in range(3):pixels[:,:,j]=np.interp(v,stops,[c[j] for c in colors]).round().astype(np.uint8)
    pixels[:,:,3]=np.uint8(np.asarray(alpha)*np.interp(v,stops,[a[2] for a in rows]))
    tile.layer.alpha_composite(Image.fromarray(pixels),(left,top))


def paint(tile,record,tf,tag,unit,name,design,local,gain=1.):
    if not record or gain<.015:return
    rings,fill,stroke,w=record
    category=surface(tag)
    usegrad=isinstance(fill,str) and fill in library()['gradients']
    # Always preserve the original coloured outline; optional fine marks grow
    # from sub-pixel widths with distance, never replace the core head/matte.
    encode=lambda paint:base_color(paint,category,name,design,local)
    edge=encode(stroke) if stroke!='none' else None
    thickness=w*unit*gain
    if tag in ('hair_far_strokes','strands','folds','glint') and gain<.25:return
    for poly,closed in rings:
        if len(poly)<2:continue
        verts=[tf(x,y) for x,y in poly]
        if fill!='none' and len(verts)>2:
            if usegrad:
                gr=library()['gradients'][fill]
                aperture_mask(tile,verts,gr,[encode(x[1]) for x in gr['stops']])
            else:tile.shape(verts,encode(fill),None,0,0)
        if edge and thickness*tile.upscale>=.31 and (closed or len(poly)>2 or thickness>.18):
            tile.line([*verts,verts[0]] if closed else verts,edge,max(.19,thickness))


def _wind_vector(world,when,at,pos,wind):
    wx=wz=0.
    if world.weather and not world.weather.sheltered(pos):
        wx,wz=world.weather.wind_field(when,at)
    if not world.weather or not world.weather.sheltered(pos):
        wx+=.30*wind*(.65+.35*sin(when*1.8+at[1]*.29))
    return wx,wz


def hair_response(world,actor,t,elapsed,m,c,wind,design):
    """Project a deterministic, causal delayed world-space response at cut-safe time."""
    from .performance import source
    a,shared=source(actor,t)
    right=c.basis[1],-c.basis[0]
    at=sample(a['path'],shared,'at');head=m['head'];h=design['height']
    profile=design['illustration'].get('hair_motion',1.)
    # Different response delays/weights prevent hair ribbons moving as a single sheet.
    result=[]
    now=facing.rig_state(a,shared,c)['head']
    for lag,mass in ((.095,.91),(.155,1.),(.23,1.10)):
        R=0.;Y=0.
        for offset,weight in ((0.,.28),(.055,.32),(.115,.24),(.185,.16)):
            u=max(0.,shared-lag-offset)
            q=sample(a['path'],u,'at');old=sample(a['path'],max(0.,u-.09),'at')
            vel=((q[0]-old[0])/.09,(q[1]-old[1])/.09)
            wx,wz=_wind_vector(world,max(0.,elapsed-(shared-u)),q,head,wind)
            shift=(9.3*wx-3.15*vel[0],9.3*wz-3.15*vel[1])
            yaw=facing.wrap(now-facing.rig_state(a,u,c)['head'])
            R+=weight*(shift[0]*right[0]+shift[1]*right[1]-.079*yaw)
            Y+=weight*(.63*hypot(wx,wz)+.64*hypot(*vel))+weight*.010*abs(yaw)
        # Couches/beds suppress movement to prevent hair lifting independently
        # out of a reclined silhouette or clipping through an authored pillow.
        s=profile*mass*(1.-.80*m.get('laid',0.))
        result.append((clamp(R*s,-18.,18.),clamp(Y*s,0.,6.5)))
    return tuple(result)


def strand(x,y,force,far=False):
    # Top of each lock is pinned to the same curved cap. Three causal response
    # lanes drive independent left/right/far mass with continuous falloff.
    if y<=83.:return x,y
    g=ease(clamp((y-83.)/128.),'smooth')
    a,b,c=force
    u=ease(clamp((x-104.)/32.),'smooth')
    dx,dy=c if far else (mix(a[0],b[0],u),mix(a[1],b[1],u))
    return x+g*dx,y-g*dy



@lru_cache(maxsize=20)
def hair_field(key,opposite):
    """A compact *runtime* field generated from the original curved outline.

    Long front and rear curtains have different topology. Whole-perimeter
    correspondence alone can pull a lobe through both eyes during the turn.
    A signed distance interior cannot appear where neither authored outline
    covers. The single blended level set avoids both that fold and a dissolve.
    """
    shape=view_data('ika','head',key,opposite)['hair'][0][0][0]
    mask=Image.new('L',(482,450));ImageDraw.Draw(mask).polygon([(2*x,2*y) for x,y in shape],fill=255)
    occupied=np.asarray(mask)>0
    def spread(seed):
        d=np.where(seed,0.,65.).astype(np.float32)
        sides=((slice(1,None),slice(None),slice(None,-1),slice(None),1.),
               (slice(None,-1),slice(None),slice(1,None),slice(None),1.),
               (slice(None),slice(1,None),slice(None),slice(None,-1),1.),
               (slice(None),slice(None,-1),slice(None),slice(1,None),1.))
        for i in range(44):
            b=d.copy()
            for a,x,c,y,n in sides:
                np.minimum(b[a,x],d[c,y]+n,out=b[a,x])
            for step in (-1,1):
                j,k=(slice(1,None),slice(None,-1)) if step==1 else (slice(None,-1),slice(1,None))
                for dx in (-1,1):
                    i0,i1=(slice(1,None),slice(None,-1)) if dx==1 else (slice(None,-1),slice(1,None))
                    np.minimum(b[j,i0],d[k,i1]+1.4142,out=b[j,i0])
            d=b
        return d
    return np.where(occupied,.5-spread(~occupied),spread(occupied)-.5)*.5


def hair_distance(theta,x,y):
    a,b,u,neg=variants(theta)
    A=hair_field(a,neg);B=hair_field(b,neg)
    # Interpolate scalar spatial coverage before deriving a unique opaque matte.
    q=A*(1.-u)+B*u
    return interp_field(q,x*2.,y*2.)


def interp_field(q,x,y):
    x=np.clip(x,0.,480.999);y=np.clip(y,0.,448.999)
    ix=x.astype(np.intp);iy=y.astype(np.intp);u=x-ix;v=y-iy
    return (1-v)*((1-u)*q[iy,ix]+u*q[iy,ix+1])+v*((1-u)*q[iy+1,ix]+u*q[iy+1,ix+1])


def true_hair(tile,head,r,up,unit,width,angle,force,name,design,local):
    # Paint on a bounded native subrect; the existing high-resolution tile
    # still handles antialiasing against the face, scene and transparent cutout.
    from .character_art import add
    tf=lambda x,y:add(add(head,r,(x-120.)*width*unit),up,(68.-y)*unit)
    corners=[tile.xy(tf(*v)) for v in ((17,12),(223,12),(17,222),(223,222))]
    left=max(0,int(min(x for x,_ in corners))-2);top=max(0,int(min(y for _,y in corners))-2)
    right=min(tile.layer.width,int(max(x for x,_ in corners))+3)
    bottom=min(tile.layer.height,int(max(y for _,y in corners))+3)
    if right<=left or bottom<=top:return
    ww,hh=right-left,bottom-top
    nx=max(2,round(ww/tile.upscale));ny=max(2,round(hh/tile.upscale))
    yy,xx=np.ogrid[0:ny,0:nx]
    baseX=(left+(xx+.5)*ww/nx)/tile.upscale+tile.left-head[0]
    baseY=(top+(yy+.5)*hh/ny)/tile.upscale+tile.top-head[1]
    x=120.+(baseX*r[0]+baseY*r[1])/(width*unit)
    y=68.-(baseX*up[0]+baseY*up[1])/unit
    a,b,_=force
    def ramp(z):
        v=np.clip(z,0.,1.)
        return v*v*(3.-2.*v)
    X=x;Y=y
    for i in range(3):
        fall=ramp((Y-83.)/128.);split=ramp((X-104.)/32.)
        X=x-fall*(a[0]+(b[0]-a[0])*split)
        Y=y+fall*(a[1]+(b[1]-a[1])*split)
    d=hair_distance(angle,X,Y)
    feather=max(.48,.65/unit)
    opaque=np.clip(.5-d/feather,0,1)
    fill=np.clip(.5-(d+.91)/feather,0,1)
    u=np.clip((X-64.)/113.,0.,1.);v=np.clip((Y-23.)/192.,0.,1.)
    level=np.clip((.85*u+v)/(1.+.85*.85),0.,1.)
    stops=library()['gradients']['hair']['stops']
    shades=[base_color(q[1],'hair',name,design,local) for q in stops]
    edge=base_color('#211e28','hair',name,design,local)
    sample=np.empty((ny,nx,4),np.uint8)
    for i in range(3):
        x0=np.interp(level,[s[0] for s in stops],[q[i] for q in shades])
        sample[:,:,i]=np.uint8(np.clip(edge[i]+fill*(x0-edge[i]),0,255))
    sample[:,:,3]=np.uint8(255.*opaque)
    image=Image.fromarray(sample).resize((ww,hh),Image.Resampling.LANCZOS)
    tile.layer.alpha_composite(image,(left,top))

def head_options(design,m):
    name=model(design);a,b,u,neg=variants(m['head_angle'])
    return name,view_data(name,'head',a,neg),view_data(name,'head',b,neg),u


def fine_brow(tile,record,transform,tag,unit,local,detail,arched):
    """One articulated eyebrow shape with optional close-shot hair marks."""
    xy=record[0][0][0]
    if len(xy)<2:return
    if (xy[0][0]>xy[-1][0])!=(tag=='brow1'):xy=tuple(reversed(xy))
    half=record[3]*.51
    outlinea=[];outlineb=[]
    for i,(x,y) in enumerate(xy):
        q=i/(len(xy)-1)
        if not arched:y=mix(mix(xy[0][1],xy[-1][1],q),y,.28)
        # The outside tip is fine; most density sits near the inner portion.
        breadth=half*sin(pi*pow(q,.64))**.55*(.41+q*.78)
        outlinea.append(transform(x,y-breadth))
        outlineb.append(transform(x,y+breadth*.81))
    tile.shape(outlinea+outlineb[::-1],local('#41353e'),None,0,0)
    if not arched or detail<.29 or record[3]<.68:return
    direction=1 if tag=='brow0' else -1
    for i in (.33,.49,.66,.82):
        x,y=xy[round(i*(len(xy)-1))]
        a=transform(x,y+half*.44)
        b=transform(x-direction*half*.97,y-half*1.55)
        tile.line((a,b),local('#55434a'),max(.19,unit*detail*.25))


def cheek_surface(tile,record,transform,unit):
    """Paint pigments on, not beyond, the current skin vector matte."""
    poly=[tile.xy(transform(x,y)) for x,y in record[0][0][0]]
    if not poly:return None
    left=max(0,int(min(x for x,_ in poly))-1);top=max(0,int(min(y for _,y in poly))-1)
    right=min(tile.layer.width,int(max(x for x,_ in poly))+2)
    bottom=min(tile.layer.height,int(max(y for _,y in poly))+2)
    if right<=left or bottom<=top:return None
    size=right-left,bottom-top
    xy=[(x-left,y-top) for x,y in poly]
    mask=Image.new('L',size)
    draw=ImageDraw.Draw(mask)
    draw.polygon(xy,fill=255)
    # Preserve the antialiased outline when darker shading touches the edge.
    draw.line(xy+[xy[0]],fill=0,width=max(1,round(record[3]*unit*tile.upscale)),joint='curve')
    pad=copy(tile)
    pad.left+=left/tile.upscale;pad.top+=top/tile.upscale
    return (pad,mask,(left,top))


def skin_paint(tile,surface,draw):
    if not surface:return
    pad,mask,at=surface
    pad.layer=Image.new('RGBA',mask.size)
    pad.draw=ImageDraw.Draw(pad.layer)
    draw(pad)
    pad.layer.putalpha(ImageChops.multiply(pad.layer.getchannel('A'),mask))
    tile.layer.alpha_composite(pad.layer,at)


def portrait(tile,head,chest,scale,design,m,t,age,local,force,mouth,*,far=False,only_hair=False,no_hair=False):
    from .character_art import normalized,delta,perp,add
    from .character_v2 import anatomy
    h,v=normalized(delta(head,chest)),perp(normalized(delta(head,chest)))
    name,A,B,u=head_options(design,m)
    k=scale*anatomy(design)[3]/462.
    width={'oval':1.,'round':1.071,'tapered':.965,'square':1.035}[design.get('face_shape','oval')]
    dim=lod(k*99.)
    scene=m.get('art_time',t)
    blinkphase=(scene+.073*design.get('blink_offset',0))%4.17
    blink=1.-ease(clamp(1.-abs(blinkphase-.12)/.095),'smooth')
    lid,brow,mood,gaze=m.get('perception',(0.,0.,0.,0.))
    eye_factor=clamp(blink*(1.+lid*.53),.09,1.37)
    offer=[]
    if far:offer=('hair_far','hair_far_strokes')
    elif only_hair:offer=tuple(x for x in HEAD_ORDER if surface(x)=='hair')
    elif no_hair:offer=tuple(x for x in HEAD_ORDER if surface(x)!='hair')
    else:offer=HEAD_ORDER
    masked_hair=name=='ika' and only_hair
    if masked_hair:
        prior_layer=tile.layer
        tile.layer=Image.new('RGBA',prior_layer.size)
        tile.draw=ImageDraw.Draw(tile.layer)
        true_hair(tile,head,v,h,k,width,m['head_angle'],force,name,design,local)
        under=tile.layer
        cut=under.getchannel('A')
        tile.layer=Image.new('RGBA',under.size)
        tile.draw=ImageDraw.Draw(tile.layer)
        offer=tuple(q for q in offer if q!='hair')
    theta=facing.wrap(m['head_angle'])
    far_eye='1' if theta>=0 else '0'
    skin_mask=None
    for tag in offer:
        if mouth and mouth[0]>.12 and tag in ('mouth','mouth_light'):continue
        q=shape_between(A.get(tag),B.get(tag),u)
        if not q:continue
        category=surface(tag)
        if tag.startswith(('eye','iris','spark','lid')) and q[0]:
            # Pin the first lid stripe to the exact source eye line. A blink
            # compresses curves; gaze shifts iris/spark only, not the eyelids.
            gy=77.8
        else:gy=0.
        def tf(x,y):
            if category=='hair' and name=='ika':x,y=strand(x,y,force,far)
            # The far ear passes behind the skull during the turn; shrinking
            # its oval at the old world-facing extreme leaves a cheek nub.
            if tag=='ear'+far_eye and 0.<abs(theta)<48.:
                x-= (1. if theta>=0 else -1.) * 6.5*ease(clamp((abs(theta)-8.)/26.),'smooth')
            if tag.startswith(('eye','iris','spark','lid')):
                y=gy+(y-gy)*eye_factor
                if tag.startswith(('iris','spark')):x+=gaze*1.28*max(.25,eye_factor)
            if tag.startswith('brow'):y+=brow*2.75
            if tag=='mouth':y-=mood*(1.-abs(x-123.)/30.)*1.9
            return add(add(head,v,(x-120.)*width*k),h,(68.-y)*k)
        tiny=(.25+.75*dim) if tag in ('strands','hair_far_strokes','lid0','lid1','ear_line','mouth_light') else 1.
        if tag[:-1] in ('brow','lid','eye','iris','spark') and tag[-1]==far_eye:
            g=1.-ease(clamp((abs(theta)-58.)/23.),'smooth')
            q=shape_between(None,q,g) if g<.999 else q
            if not q:continue
        if tag.startswith('spark'):
            q=shape_between(None,q,dim*ease(clamp((blink-.35)/.47),'smooth'))
        elif tag.startswith('iris'):
            q=shape_between(None,q,ease(clamp((blink-.13)/.57),'smooth'))
        if name=='ika' and tag.startswith('brow'):
            fine_brow(tile,q,tf,tag,k,local,dim,design.get('brow_shape')!='straight')
        elif tag in ('face_shade','blush0','blush1'):
            skin_paint(tile,skin_mask,lambda target:paint(target,q,tf,tag,k,name,design,local,tiny))
        else:
            paint(tile,q,tf,tag,k,name,design,local,tiny)
            if tag=='face':skin_mask=cheek_surface(tile,q,tf,k)
    if masked_hair:
        tile.layer.putalpha(ImageChops.multiply(tile.layer.getchannel('A'),cut))
        under.alpha_composite(tile.layer)
        prior_layer.alpha_composite(under)
        tile.layer=prior_layer
        tile.draw=ImageDraw.Draw(prior_layer)
    if not(far or only_hair) and mouth and mouth[0]>.12 and abs(facing.wrap(m['head_angle']))<113.:
        q=shape_between(A.get('mouth'),B.get('mouth'),u)
        if q and q[0]:
            pts=q[0][0][0]; x=sum(v[0] for v in pts)/len(pts);y=sum(v[1] for v in pts)/len(pts)
            center=add(add(head,v,(x-120)*k*width),h,(68-y)*k)
            half=(5.8+2.9*mouth[1]-1.4*mouth[2])*k
            slit=(.54+mouth[0]*3.35)*k
            def voiced(target):
                target.oval(center,v,h,max(.42,half),max(.24,slit),local('#54323a'),local('#8d5359'),max(.29,k*.86))
                if slit>2.4 and dim>.44:
                    target.line([add(add(center,v,d*half),h,slit*.40) for d in (-.55,.0,.55)],local('#f4dfd6'),max(.42,slit*.30))
            skin_paint(tile,skin_mask,voiced)


def tailored_shirt(design,theta):
    """A fitted, fully clothed stock silhouette for the adult Ika art family."""
    art=design.get('illustration',{})
    if not enabled(design) or art.get('model')!='ika' or design.get('portrait_age')!='adult':
        return 0.
    if art.get('shirt_fit','tailored')=='straight':return 0.
    return 1.-ease(clamp((abs(theta)-91.)/41.),'smooth')


def blouse_contour(x,y,theta,fit):
    if not fit:return x
    side=sin(radians(theta))
    upper=ease(clamp((y-139.)/26.),'smooth')*(1.-ease(clamp((y-173.)/24.),'smooth'))
    centre=120.
    front=1.35*clamp((x-centre)/26.,-1.,1.)*(1.-abs(side))
    direction=1. if side>=0. else -1.
    rim=ease(clamp(((x-centre)*direction-8.)/18.),'smooth')
    return x+fit*upper*(front+side*rim*6.0)


def torso_options(design,m):
    name=model(design);a,b,u,left=variants(m['body_angle'])
    # Upright sleeves are partly drawn with the original outline; posed arms
    # and all hand contacts are still authored by the existing skeletal stage.
    split={'qfront':'front','qrear':'rear'}
    ms=view_data(name,'body',split.get(a,a),left)
    ns=view_data(name,'body',split.get(b,b),left)
    if a=='qfront' and b=='side':u=.36+.64*u
    elif a=='front' and b=='qfront':
        ns=view_data(name,'body','side',left);u*=.36
    elif a=='side' and b=='qrear':u*=.65
    elif a=='qrear' and b=='rear':
        ms=view_data(name,'body','side',left);u=.65+.35*u
    return name,ms,ns,u


def collar_shift(x,y,theta):
    """Localized opening; outside shoulder, chest and hem are unchanged."""
    side=abs(sin(radians(theta)))
    centre=120.-3.*side
    if theta<0.:centre=240.-centre
    across=1.-ease(clamp((abs(x-centre)-12.)/14.),'smooth')
    yband=ease(clamp((y-102.)/16.),'smooth')*(1.-ease(clamp((y-133.)/30.),'smooth'))
    front=1.-.62*ease(clamp((abs(theta)-93.)/66.),'smooth')
    return 8.8*across*yband*front


def torso_space(chest,hip,scale,design,theta,fit):
    from .character_art import normalized,delta,perp,add
    from .character_v2 import anatomy
    up=normalized(delta(chest,hip));right=perp(up)
    frame,drape,_,_=anatomy(design)
    span=hypot(chest[0]-hip[0],chest[1]-hip[1])
    unit=scale/462.
    centre=120.-7.*sin(radians(theta))
    fx=unit*design.get('build',1.)*frame
    def transform(x,y):
        x=blouse_contour(x,y,theta,fit)
        y+=collar_shift(x,y,theta)
        f=(256.-y)/138.
        xy=add(hip,up,-.027*scale+f*(span+.072*scale))
        width=1.+(drape-1.)*ease(clamp((y-123.)/116.),'smooth')
        return add(xy,right,(x-centre)*fx*width)
    return transform


def neck(tile,head,chest,hip,scale,design,m,local):
    """Retarget the source throat vector between the unchanged head and torso."""
    from .character_art import normalized,delta,perp,add,mixp
    from .character_v2 import anatomy
    name,A,B,u=torso_options(design,m)
    theta=facing.wrap(m['body_angle'])
    unit=scale/462.
    shirt_tf=torso_space(chest,hip,scale,design,theta,0.)
    axis=normalized(delta(head,chest))
    side=perp(axis)
    k=unit*anatomy(design)[3]
    c=120.-2.*sin(radians(theta))
    def tf(x,y):
        # Top is underneath the changing jaw. The base flares under the
        # same collar space as the shirt; only the exposed slice is visible.
        drop=ease(clamp((y-101.)/24.),'smooth')
        upper=add(add(head,side,(x-120.)*k),axis,(68.-y)*k)
        lower=shirt_tf(c+(x-c)*(1.+.11*drop),y+6.)
        return mixp(upper,lower,drop)
    q=shape_between(A.get('neck'),B.get('neck'),u)
    if not q:return
    rings,fill,_,sw=q
    q=rings,fill,'#635057',sw*.65
    paint(tile,q,tf,'neck',unit,name,design,local)
    mask=cheek_surface(tile,q,tf,unit)
    shade=shape_between(A.get('neck_shade'),B.get('neck_shade'),u)
    # The source cel is beneath the jaw; let the lit skin bleed through
    # rather than making a solid contrasting stripe in an exposed collar.
    tint_shadow=lambda colour:(*local(colour)[:3],151)
    skin_paint(tile,mask,lambda target:paint(target,shade,tf,'neck_shade',unit,name,design,tint_shadow))


def collar_detail(left,right,u):
    """A turning lapel folds into its sewn neckline corner, not midair."""
    if bool(left)==bool(right):return shape_between(left,right,u)
    q=1.-u if left else u
    if q<.018:return None
    rings,fill,stroke,width=left or right
    x0,y0=rings[0][0][0]
    rings=[(tuple((mix(x0,x,q),mix(y0,y,q)) for x,y in pts),cl) for pts,cl in rings]
    return rings,fill,stroke,width*q


def shirt(tile,head,chest,hip,scale,design,m,local):
    name,ms,ns,u=torso_options(design,m)
    unit=scale/462.
    theta=facing.wrap(m['body_angle'])
    fit=tailored_shirt(design,theta)
    tf=torso_space(chest,hip,scale,design,theta,fit)
    prior=tile.layer
    tile.layer=Image.new('RGBA',prior.size);tile.draw=ImageDraw.Draw(tile.layer)
    q=shape_between(ms.get('shirt'),ns.get('shirt'),u)
    paint(tile,q,tf,'shirt',unit,name,design,local)
    cloth=tile.layer
    coverage=cloth.getchannel('A')
    tile.layer=Image.new('RGBA',prior.size);tile.draw=ImageDraw.Draw(tile.layer)
    if fit>.015:
        # A broad fold of fabric, not a drawn body outline or paired circles.
        # Both silhouette and cloth share the actual moving chest/hip frame.
        side=abs(sin(radians(theta)))
        sign=-1. if theta<0. else 1.
        def cloth_point(u,v):return tf(120.+sign*(u+7.*side),v)
        shade=[cloth_point(x,y) for x,y in ((-21.,169.),(-13.,173.),(-3.,176.),(7.,175.8),
            (16.,171.8),(22.,167.7),(15.,174.4),(8.,179.),(-3.,180.4),(-14.,175.8))]
        rgb=base_color('#5b7787','shirt',name,design,local)
        tile.shape(shade,(*rgb[:3],round(108*fit)),None,0,2)
        if unit*95.>23.:
            seam=[cloth_point(x,y) for x,y in ((-14.,173.),(-6.,175.6),(4.,175.9),(12.,173.7))]
            tile.line(seam,(*rgb[:3],round(76*fit)),max(.32,unit*.52))
    for tag in BODY_ORDER[1:]:
        combine=collar_detail if name=='ika' and tag in ('collar0','collar1') else shape_between
        q=combine(ms.get(tag),ns.get(tag),u)
        # The crew-neck seam follows the outlined shirt edge. The insert
        # retains its cloth colour without tracing a second dark neckline.
        if q and name=='rana' and tag=='collar0':q=q[0],q[1],'none',q[3]
        paint(tile,q,tf,tag,unit,name,design,local,.55+.45*lod(unit*100.))
    tile.layer.putalpha(ImageChops.multiply(tile.layer.getchannel('A'),coverage))
    cloth.alpha_composite(tile.layer)
    prior.alpha_composite(cloth)
    tile.layer=prior;tile.draw=ImageDraw.Draw(prior)
