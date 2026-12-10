"""Procedural opaque woven wall, timber frame, ordinary roof and metric stairs."""
from functools import lru_cache
import math
import numpy as np
from PIL import Image,ImageDraw
from . import bilik
from .style import colour,tint

TEXELS=16

@lru_cache(maxsize=28)
def _tile(base,detail,face,fiber):
    # Sasag-like illustrated over/under strips. The source tile has its own
    # colour in every pixel; it has no transparent holes between the fibres.
    n=TEXELS; tile=Image.new('RGB',(n*2,n*2),base);d=ImageDraw.Draw(tile)
    for i in range(2):
        for j in range(2):
            x=i*n;y=j*n
            step=((i+j+face)%2)
            bright=tint(base,(228,194,129),detail*(.235 if step else .173))
            shade=tint(base,(43,37,31),detail*(.140 if step else .188))
            edge=tint(base,(48,40,31),detail*.205)
            d.rectangle((x,y,x+n-1,y+n-1),fill=tint(base,bright,.47 if step else .17))
            if step:
                d.rectangle((x,y+1,x+n-1,y+2),fill=bright)
                d.rectangle((x,y+n-4,x+n-1,y+n-2),fill=shade)
                d.line((x,y+n-1,x+n-1,y+n-1),fill=edge)
                if fiber:
                    for k in (5,9,12):
                        d.line((x,y+k,x+n-1,y+k+1),fill=tint(base,edge,.25*fiber),width=1)
            else:
                d.rectangle((x+1,y,x+2,y+n-1),fill=bright)
                d.rectangle((x+n-4,y,x+n-2,y+n-1),fill=shade)
                d.line((x+n-1,y,x+n-1,y+n-1),fill=edge)
                if fiber:
                    for k in (5,9,12):
                        d.line((x+k,y,x+k+1,y+n-1),fill=tint(base,edge,.25*fiber),width=1)
    return tile

@lru_cache(maxsize=12)
def _atlas(base,detail,phase,nu,nv,fiber):
    tile=_tile(base,detail,phase,fiber)
    img=Image.new('RGB',(nu*TEXELS*2,nv*TEXELS*2),base)
    for i in range(nu):
        for j in range(nv):img.paste(tile,(i*TEXELS*2,j*TEXELS*2))
    return img

def weave_coverage(deck,side,c,pitch,uv):
    u,v=uv
    a=c.point(bilik.p(deck,side,u,v));x=c.point(bilik.p(deck,side,u+pitch,v));y=c.point(bilik.p(deck,side,u,v+pitch))
    if a is None or x is None or y is None:return 0.
    v0=(x[0]-a[0],x[1]-a[1]);v1=(y[0]-a[0],y[1]-a[1])
    # Account for foreshortening, including a grazing wall view.
    return abs(v0[0]*v1[1]-v0[1]*v1[0])/max(math.hypot(*v0),math.hypot(*v1),1e-5)

def lod(projected_px):
    # Fade as a smooth material, never switch to a dense hard hatch at distance.
    w=max(0.,min(1.,(projected_px-2.5)/5.5))
    return w*w*(3-2*w)

def layout(deck,side):
    w=bilik.width(deck,side)*.5; height=deck.height
    holes=[a for a in bilik.openings(deck) if a.side==side]
    # Build solids around authored joinery, including closed shutters as distinct rectangles.
    u=sorted({-w,w,*[v for a in holes for v in a.spans]})
    y=sorted({0.,height,*[v for a in holes for v in (a.bottom,a.top)]})
    panels=[]
    for a,b in zip(u,u[1:]):
        for lo,hi in zip(y,y[1:]):
            if any(h.contains((a+b)*.5,(lo+hi)*.5) for h in holes):continue
            panels.append((a,b,lo,hi))
    return panels,holes

def _warp_matrix(deck,side,c,pitch,left,top):
    w=bilik.width(deck,side)*.5
    origin=np.array(c.coordinates(bilik.p(deck,side,-w,0.)))
    along=np.array(c.coordinates(bilik.p(deck,side,-w+1,0.)))-origin
    up=np.array(c.coordinates(bilik.p(deck,side,-w,1.)))-origin
    f=c.height*c.lens
    screen=np.array([[f,0,c.width*c.center_x],[0,-f,c.horizon],[0,0,1.]])
    matrix=screen @ np.array([along,up,origin]).T
    try:inv=np.linalg.inv(matrix)
    except np.linalg.LinAlgError:return None
    inv=inv @ np.array([[1.,0.,left],[0.,1.,top],[0.,0.,1.]])
    pixels=TEXELS/pitch
    a,b,d=(inv[0]*pixels,inv[1]*pixels,inv[2])
    if abs(d[-1])<1e-12:return None
    return tuple(np.concatenate([a,b,d[:2]])/d[-1])

def _bounds(poly,c):
    xs,ys=zip(*poly)
    x0=max(0,math.floor(min(xs)));x1=min(c.width,math.ceil(max(xs))+1)
    y0=max(0,math.floor(min(ys)));y1=min(c.height,math.ceil(max(ys))+1)
    if x1<=x0 or y1<=y0:return None
    return x0,y0,x1,y1

def weave_panel(img,d,c,deck,side,rect,poly,base,inside,material):
    a,b,y0,y1=rect; pitch=deck.source['bilik'].get('pitch',.066)
    d.polygon(poly,fill=base)
    resolved=weave_coverage(deck,side,c,pitch,(0.,deck.height*.50))
    strength=.84*lod(resolved)
    # The silhouette of each woven strip stays. Only its fine longitudinal fibres
    # have a separate sampling limit, so the camera cannot invent a fine screen hatch.
    fiber=1.
    if 'weave_fiber' in material:
        fiber=round(material['weave_fiber']*lod(resolved/3.0)*16)/16
    # Quantize cache keys in increments below the strongly visible contrast.
    if strength<.055:return
    strength=round(strength*16)/16
    area=_bounds(poly,c)
    if area is None:return
    x,y,x1,y1=area
    coeff=_warp_matrix(deck,side,c,pitch,x,y)
    if coeff is None:return
    nu=math.ceil(bilik.width(deck,side)/(2*pitch))+1
    nv=math.ceil(deck.height/(2*pitch))+1
    phase=(bilik.SIDES.index(side)+(1 if inside else 0))%2
    atlas=_atlas(base,strength,phase,nu,nv,fiber)
    tile=atlas.transform((x1-x,y1-y),Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BILINEAR,fillcolor=base)
    mask=Image.new('L',tile.size);ImageDraw.Draw(mask).polygon([(a-x,b-y) for a,b in poly],fill=255)
    img.paste(tile,(x,y),mask)

def _uv_grid(deck,side,c,left,top,w,h):
    # Invert a plane into continuous world coordinates (pitch=TEXELS maps to 1 texture pixel/metre).
    m=_warp_matrix(deck,side,c,float(TEXELS),left,top)
    if m is None:return
    yy,xx=np.ogrid[:h,:w]; a,b,d,e,f,g,r,s=m
    scale=r*xx+s*yy+1
    # This function also runs over pixels outside the physical polygon, masked later.
    scale=np.where(abs(scale)<1e-10,np.nan,scale)
    u=(a*xx+b*yy+d)/scale-bilik.width(deck,side)*.5
    v=(e*xx+f*yy+g)/scale
    return u,v

def paint_lamp_through(img,c,deck,side,polygon,room_lights,inside):
    cfg=deck.source['bilik']
    factor=cfg.get('light_seep',0.)
    if not room_lights or (not inside and factor<=0):return
    box=_bounds(polygon,c)
    if not box:return
    fits=[]
    for light in room_lights:
        x,z=deck.inverse(*light['at']);h=light['height']
        u,pad={'front':(x,z+deck.hd),'back':(x,deck.hd-z),
               'left':(z,x+deck.hw),'right':(z,deck.hw-x)}[side]
        r=min(1.09 if inside else .75,max(.27,light['radius']*.49))
        if pad<r*1.36 and light['intensity']>0:fits.append((u,h,pad,r,light['intensity']))
    if not fits:return
    x,y,x1,y1=box
    coords=_uv_grid(deck,side,c,x,y,x1-x,y1-y)
    if coords is None:return
    u,v=coords; accum=np.zeros((y1-y,x1-x),np.float32)
    for target,h,pad,rad,power in fits:
        s=((u-target)**2+((v-h)*1.16)**2)/rad**2
        strength=max(0.,1.-pad/max(rad*1.36,.01))*power
        accum+=np.nan_to_num(np.maximum(0.,1-s)**2*strength)
    # A bounded tint in bamboo, not light shafts/alpha; exterior energy is low.
    intensity=np.minimum(1.,accum)*(24 if inside else 55*factor)
    if not np.any(intensity>.4):return
    tile=np.asarray(img.crop(box),np.float32)+intensity[:,:,None]*np.array([1.,.63,.28],np.float32)
    mask=Image.new('L',(x1-x,y1-y));ImageDraw.Draw(mask).polygon([(a-x,b-y) for a,b in polygon],fill=255)
    img.paste(Image.fromarray(np.clip(tile,0,255).astype('uint8')),(x,y),mask)

def paint(img,d,c,p,deck,objects,flashlight=(),walkers=(),door_angle=None,emit_surface=None):
    hw,hd,y,e=deck.hw,deck.hd,deck.floor,deck.floor+deck.height
    inside=None if emit_surface else deck.inside(c.eye)
    wood_cfg=deck.source.get('timber')
    is_wood=wood_cfg is not None
    if is_wood:from . import timber_art
    night=p.get('night',False) or (p.get('family') is None and p['sky_top'][0]<49)
    # Specified house colour remains a material, not a global palette change.
    bamboo=colour(deck.source.get('wall','#ad936b'))
    base=tint(bamboo,p['wall'],.76 if night else .26)
    timber=tint(p['wall'],p['trim'],.61)
    wood_end=tint(p['wall'],p['dry'],.29)
    trim=tint(timber,p['ink'],.32)
    bright=tint(timber,bamboo,.19 if night else .31)
    floor=tint(base,p['dry'],.49)
    roof=colour(deck.source.get('roof',p['roof']))
    if night:roof=tint(roof,p['roof'],.69)
    if is_wood:
        base=tint(bamboo,p['wall'],.37 if night else .16)
        timber=colour(wood_cfg.get('trim','#765342'))
        timber=tint(timber,p['trim'],.38 if night else .26)
        wood_end=tint(timber,(199,152,105),.21)
        trim=tint(timber,p['ink'],.61)
        bright=tint(timber,(200,155,108),.38 if night else .34)
        floor=tint(base,wood_end,.59)
    depth=0 if emit_surface else c.depth((deck.x,y,deck.z))
    shade=min(.40,max(0.,depth-10)*.012)
    col=lambda a:tint(a,p['haze'],shade)
    items=[]
    porch_roof=[]
    roof_mode=False
    room_lights=([] if is_wood else bilik.lights(deck,objects)) if night else []
    mounts=[q for q in objects if q.get('_host')==deck and q.get('_mount')] if is_wood and night else []
    def add(pts,fill,detail=None):
        if emit_surface is not None:
            emit_surface(pts,fill,detail)
            return
        xy=c.polygon(pts)
        if len(xy)>=3:
            dst=porch_roof if roof_mode else items
            dst.append((sum(c.depth(q) for q in pts)/len(pts),xy,col(fill),detail))
    def arch(pts,fill):
        add([deck.point(*q) for q in pts],fill)
    def block(xa,xb,za,zb,lo,hi,top,side):
        arch([(xa,hi,za),(xb,hi,za),(xb,hi,zb),(xa,hi,zb)],top)
        for a,b,c1,d1 in ((xa,za,xb,za),(xb,za,xb,zb),(xb,zb,xa,zb),(xa,zb,xa,za)):
            arch([(a,lo,b),(c1,lo,d1),(c1,hi,d1),(a,hi,b)],side)
    z0=deck.edge
    if not inside:
        for x in (-hw+.14,hw-.14):
            for z in (z0+.08,-hd+.22,hd-.22):
                block(x-.063,x+.063,z-.058,z+.058,0,y,wood_end,timber)
        block(-hw-.036,hw+.036,z0-.035,hd+.036,y-.15,y,wood_end,trim)
        for z in (z0+.16,hd-.18):
            block(-hw+.11,hw-.11,z-.041,z+.041,y-.20,y-.13,bright,timber)
    if is_wood:
        marks=sorted({z0,-hd,hd,*[z0+(hd-z0)*i/6 for i in range(1,6)]})
        for za,zb in zip(marks,marks[1:]):
            geom=[deck.point(a,y,b) for a,b in ((-hw,za),(hw,za),(hw,zb),(-hw,zb))]
            add(geom,floor,('wood_floor',za,zb,trim,bright) if emit_surface else ('wood_floor',za,zb))
    else:
        # One floor plane, painted as wood strips rather than a separate mesh of lines.
        start=z0
        step=.155
        n=max(2,math.ceil((hw*2)/step))
        for i in range(n):
            a=-hw+i*(hw*2/n);b=-hw+(i+1)*(hw*2/n)
            v=(i*17+i*i*7)%23/23.
            arch([(a,y,start),(b,y,start),(b,y,hd),(a,y,hd)],tint(floor,trim,.11+v*.19))
            if i%3==0:
                za=start+.80+((i*7)%9)*.35
                if za+.016<hd:arch([(a,y+.002,za),(b,y+.002,za),(b,y+.002,za+.016),(a,y+.002,za+.016)],timber)
    if inside is not False:
        arch([(-hw,e,-hd),(hw,e,-hd),(hw,e,hd),(-hw,e,hd)],tint(roof,trim,.62))
        if is_wood:
            # Real joists break the blank lid in interior shots and shade the two faces.
            for joist in (-hd+.36, -.14, hd-.35):
                block(-hw,hw,joist-.066,joist+.066,e-.116,e+.005,
                      tint(timber,bright,.25),tint(timber,trim,.48))
    looks=bilik.SIDES
    xx,zz=(0,0) if emit_surface else deck.inverse(c.eye[0],c.eye[2])
    for n,side in enumerate(looks):
        outside={'front':zz<-hd,'back':zz>hd,'right':xx>hw,'left':xx<-hw}[side]
        # The reverse face of each far wall can be seen through an actual opening.
        facing_inside=False if emit_surface else inside or not outside
        w=bilik.width(deck,side)*.5; height=deck.height
        panels,holes=layout(deck,side)
        material=tint(base,trim,.10+(.075 if n in (1,2) else 0)+(.19 if facing_inside else 0))
        if is_wood:material=tint(material,bright,(.06,.0,.13,.22)[n])
        v=lambda a,b,lo,hi:bilik.rectangle(deck,side,a,b,lo,hi)
        for a,b,l,h in panels:
            add(v(a,b,l,h),material,(side,(a,b,l,h),facing_inside))
        def surface(a,b,l,h,fill):
            pts=v(a,b,l,h)
            if emit_surface is None:
                add(pts,fill)
                return
            # Draw rails/shutter details on both faces without coplanar flicker.
            padr=0.009
            for sign in (-1,1):
                shifted=[]
                for x,yy,z in pts:
                    u,w=deck.inverse(x,z)
                    if side in ('front','back'):w+=sign*padr*(-1 if side=='front' else 1)
                    else:u+=sign*padr*(-1 if side=='left' else 1)
                    shifted.append(deck.point(u,yy,w))
                add(shifted,fill)
        for hole in holes:
            a,b=hole.spans;l,h=hole.bottom,hole.top
            if not hole.open:
                middle=(a+b)*.5
                for j,(u0,u1) in enumerate(((a,middle),(middle,b))):
                    surface(u0,u1,l,h,tint(material,timber,.55+.14*j))
                    surface(u0+.025,u1-.025,l+.055,l+.092,bright)
                    surface(u0+.025,u1-.025,h-.108,h-.071,bright)
                surface(middle-.013,middle+.014,l,h,trim)
                uu=middle+.055 if hole.door else middle+.045
                surface(uu,uu+.043,l+(h-l)*.49,l+(h-l)*.49+.038,bright)
            if is_wood:
                xa,xb,za,zb=(-.048,.048,-.055,.055)
                def beam(A,B,L,H,fill):
                    org={'front':-hd,'back':hd,'right':hw,'left':-hw}[side]
                    if side in ('front','back'):
                        block(A,B,org+za,org+zb,y+L,y+H,bright,fill)
                    else:
                        block(org+xa,org+xb,A,B,y+L,y+H,bright,fill)
                beam(a-.054,a+.012,l,h+.058,timber)
                beam(b-.012,b+.054,l,h+.058,timber)
                beam(a-.057,b+.057,h-.012,h+.064,bright)
                if l>0:beam(a-.040,b+.045,l-.046,l+.003,bright)
                if hole.door and hole.open:
                    beam(a,b,-.025,.014,bright)
                continue
            surface(a-.044,a+.015,l,h+.041,timber)
            surface(b-.015,b+.044,l,h+.041,timber)
            surface(a-.062,b+.062,h-.008,h+.064,bright)
            if l>0:surface(a-.052,b+.053,l-.043,l+.008,bright)
        surface(-w,w,0,.066,timber)
        surface(-w,w,height-.102,height,bright)
        if is_wood:
            # Continuous solid corner timbers shared by both joined walls. The
            # door and window jambs above are separate metric volumes.
            if side in ('front','back'):
                z_base=-hd if side=='front' else hd
                for x in (-hw,hw):
                    block(x-.061,x+.061,z_base-.061,z_base+.061,y,e,bright,timber)
            surface(-w,w,height-.157,height-.109,trim)
            continue
        # Middle posts are attached rails, interrupted above and below any aperture.
        for u in (-w,w,*[j for j in (-w*.49,w*.49) if w>1.17]):
            runs=[0.,height]
            for h in holes:
                a,b=h.spans
                if a-.034<u<b+.034:runs.extend([max(0,h.bottom-.035),min(height,h.top+.045)])
            runs=sorted(set(runs))
            for lo,hi in zip(runs,runs[1:]):
                if any(a.contains(u,(lo+hi)*.5) for a in holes):continue
                surface(max(-w,u-.043),min(w,u+.043),lo,hi,timber)
        # Lower rails are interrupted at actual framed apertures.
        if side!='front':
            for a,b,l,h in panels:
                if l<=.06 and h>.53 and b-a>.18:
                    surface(a,b,.28,.328,bright)
    if not inside:
        ridge=e+max(.60,hw*.38)
        za,zb=-hd-.43,hd+.39
        xa,xb=-hw-.30,hw+.30
        for x in (xa,xb):
            arch([(x,e-.07,za),(0,ridge,za),(0,ridge,zb),(x,e-.07,zb)],roof if x<0 else tint(roof,trim,.26))
            for j in range(1,9):
                f=j/9.; u=x*f;v=ridge-(ridge-(e-.07))*f
                arch([(u-.010,v+.004,za),(u+.010,v+.004,za),(u+.010,v+.004,zb),(u-.010,v+.004,zb)],tint(roof,trim,.48))
        for z in (-hd,hd):
            arch([(-hw,e,z),(hw,e,z),(0,ridge-.035,z)],tint(timber,trim,.29))
        for z in (za,zb):
            for x in (xa,xb):
                arch([(x,e-.107,z),(0,ridge-.04,z),(0,ridge+.018,z),(x,e-.04,z)],bright)
        if is_wood and deck.porch>=.53:
            a,b=-hw-.11,hw+.11
            roof_mode=True
            ze=z0-.135
            top=e-.085;low=top-min(.34,deck.porch*.24)
            arch([(a,top,-hd-.025),(b,top,-hd-.025),(b,low,ze),(a,low,ze)],tint(roof,bright,.16))
            arch([(a,top-.092,-hd-.025),(b,top-.092,-hd-.025),(b,low-.074,ze),(a,low-.074,ze)],trim)
            arch([(a,low-.074,ze),(b,low-.074,ze),(b,low+.017,ze),(a,low+.017,ze)],bright)
            roof_mode=False
            zh=z0+.112
            block(a+.095,b-.095,zh-.058,zh+.057,low-.163,low-.038,bright,timber)
            for x in (-hw+.146,hw-.146):
                block(x-.063,x+.063,zh-.064,zh+.057,y-.034,low-.067,bright,timber)
                k=-1 if x>0 else 1
                z=zh-.064
                arch([(x,low-.58,z),(x+k*.065,low-.58,z),
                      (x+k*.49,low-.12,z),(x+k*.35,low-.12,z)],timber)
        w=deck.sw*.5; step=deck.run/deck.steps; rise=y/deck.steps
        # Paired sloped stringers connect the ground bearing to the upper
        # foundation; each tread has wood physically underneath its sides.
        for x in (-w+.092,w-.092):
            a,b=x-.052,x+.052; begin,end=deck.base-.018,deck.edge+.073
            lo0,hi0=.012,rise-.025
            lo1,hi1=y-.275,y-.056
            arch([(a,lo0,begin),(a,hi0,begin),(a,hi1,end),(a,lo1,end)],trim)
            arch([(b,lo0,begin),(b,hi0,begin),(b,hi1,end),(b,lo1,end)],timber)
            arch([(a,hi0,begin),(b,hi0,begin),(b,hi1,end),(a,hi1,end)],bright)
            block(a-.033,b+.033,begin-.071,begin+.112,0.,.081,wood_end,trim)
        for j in range(deck.steps):
            a=deck.base+j*step;b=a+step;h=(j+1)*rise
            block(-w,w,a,b,h-.05,h,wood_end,timber)
        for sig in (-1.,1.):
            x=w*sig
            for j in (0,deck.steps-1):
                z=deck.base+(j+.5)*step;h=(j+1)*rise
                block(x-.026,x+.026,z-.027,z+.027,h,h+.53,bright,timber)
            arch([(x,deck.floor+.50,z0),(x,rise+.49,deck.base),(x,rise+.55,deck.base),(x,deck.floor+.56,z0)],bright)
    # Each timber floor section is rendered at its own depth, so a long
    # porch cannot paint over the far wall's foot from an oblique angle.
    for _,xy,fill,detail in sorted(items,key=lambda q:q[0],reverse=True)+sorted(porch_roof,key=lambda q:q[0],reverse=True):
        if detail is None:d.polygon(xy,fill=fill)
        elif detail[0]=='wood_floor':
            timber_art.floorboards(img,d,c,p,deck,detail[1],detail[2],xy,fill,trim,bright,
                                   mounts,walkers,door_angle)
        else:
            s,rect,internal=detail
            if is_wood:
                def emit(box,col):
                    qp=c.polygon(bilik.rectangle(deck,s,*box))
                    if len(qp)>=3:d.polygon(qp,fill=col)
                timber_art.board_faces(deck,s,rect,fill,emit)
                timber_art.warm_wall(img,c,deck,s,xy,mounts,internal)
                if flashlight:
                    from .pov_art import illuminate
                    illuminate(img,c,deck,s,xy,flashlight)
                continue
            weave_panel(img,d,c,deck,s,rect,xy,fill,internal,p)
            paint_lamp_through(img,c,deck,s,xy,room_lights,internal)
            if flashlight:
                from .pov_art import illuminate
                illuminate(img,c,deck,s,xy,flashlight)
