"""Projected plank silhouettes, framed lamps and broad earth faces: no random noise."""
import math
import numpy as np
from PIL import Image,ImageDraw
from . import bilik,timber
from .style import tint,colour

def _quad(d,c,pts,col):
    poly=c.polygon(pts)
    if len(poly)>=3:d.polygon(poly,fill=col)

def paint_yard(d,c,p,yard,soil=None):
    yard_faces(p,yard,soil,lambda pts,col:_quad(d,c,pts,col),camera=c)

def yard_faces(p,yard,soil,emit,camera=None):
    trail=colour(yard.data.get('trail',p['bund']))
    earth=colour(yard.data.get('earth',p['soil']))
    trail=tint(trail,p['bund'],.56)
    earth=tint(earth,p['soil'],.63)
    grass=tint(earth,p['leaf'],.51)
    if soil:
        from . import earth as material
        earth=tint(p['soil'],earth,.19)
        trail=tint(material.tone(soil,p,track=True),trail,.22)
        grass=tint(earth,p['leaf'],.31)
    def surface(u,v,w,z,x,t):
        b,c=(x-t,t) if t<=x else (t-x,x)
        mid=v if t<=x else w
        return tuple(a+(d-a)*b+(e-a)*c for a,d,e in zip(u,mid,z))
    for A,B in zip(yard.rows,yard.rows[1:]):
        for i in range(5):
            u,v=A[i:i+2];w,z=B[i:i+2]
            pts=[yard.point(q) for q in (u,v,z,w)]
            depth=sum(camera.depth(q) for q in pts)*.25 if camera is not None else 0.
            fade=min(.26,max(0.,depth-7)*.014)
            grade=(max(q[2] for q in (u,v,w,z))-min(q[2] for q in (u,v,w,z)))*.29
            inks=(p['soil'],tint(grass,p['ink'],.06+grade),tint(trail,earth,.27),
                  tint(trail,earth,.27),tint(grass,trail,.15),p['soil'])
            laps=1 if i==2 else 6
            for k in range(laps):
                l,r=k/laps,(k+1)/laps
                top=((l,0),(r,0),(r,r),(l,l));bottom=((l,l),(r,r),(r,1),(l,1))
                col=tint(inks[i],inks[i+1],(l+r)*.5)
                # At the feathered edge, exact ambient ground avoids a cutout edge.
                ink=tint(col,p['haze'],fade*(0. if (i==0 or i==4) else .62))
                for part in (top,bottom):
                    emit([yard.point(surface(u,v,w,z,x,t)) for x,t in part],ink)
    # Marks are grouped as sparse wear along the walking surface, not full-screen noise.
    for n in range(1,len(yard.rows)-1):
        a,b=yard.rows[n-1:n+1]
        for sig in (-1.,1.):
            aa,bb=a[2 if sig<0 else 3], b[2 if sig<0 else 3]
            dx,dy,dh=[v-u for u,v in zip(aa,bb)]
            if n%2 and sig<0:continue
            def pos(r,u):return yard.point((aa[0]+r*dx-sig*u,aa[1]+r*dy,aa[2]+r*dh+.002))
            emit([pos(.17,.035),pos(.76,.019),pos(.86,.13),pos(.38,.18)],
                  tint(trail,p['ink'],.145 if sig<0 else .19))
    # Measured, sparse verge growth. Every blade group is pinned to the same
    # mesh as the route, none on the path, no random field of surface marks.
    for n,(side,offset,span) in enumerate(((-1.,.60,.24),(1.,.48,.24),(-1.,.27,.19),
                                           (1.,.73,.16),(-1.,.76,.30))):
        k=n%max(1,len(yard.rows)-1)
        U,V=yard.rows[k:k+2];q=.29+.11*n
        # A near tuft at each shoulder, not a new row or blade grid.
        rail=1 if side<0 else 4
        left,right=U[rail],V[rail]
        a,b,h=[x+(y-x)*q for x,y in zip(left,right)]
        a+=side*offset*.37
        loc=yard.point((a,b,0))
        support=yard.support((loc[0],loc[2]))
        if support is None:continue
        for j in (-1.,-.46,.14,.68,1.):
            def mark(u,v,h):return yard.point((a+u,b+v,h))
            emit([mark(j*.074-.024,0,support),mark(j*.074+.017,.024,support),
                        mark(j*span*.92,.055+abs(j)*.044,support+span*(.98-abs(j)*.43))],
                  tint(grass,p['bamboo_lit'],.31+.09*(j>0)))
    # Two low stone bases pin the stairs into earth. Kept clear of the walking lane.
    a=yard.host; edge=a.sw*.5
    for u in (-edge-.12,edge+.12):
        v=a.base-.015
        stuff=[(u-.11,.007,v-.17),(u+.13,.007,v-.13),(u+.10,.015,v+.11),
               (u-.10,.031,v+.085)]
        emit([a.point(*xy) for xy in stuff],tint(p['soil'],p['ink'],.30))

def board_faces(deck,side,rect,base,emit):
    cfg=deck.source['timber']; a,b,lo,hi=rect
    along=cfg.get('wall_direction','horizontal')=='vertical'
    step=cfg.get('board_width',.235);low,high=(a,b) if along else (lo,hi)
    strength=cfg.get('board_strength',.57)
    start=math.floor(low/step) if along else math.floor((low+1e-8)/step)
    end=math.ceil(high/step)
    for i in range(start,end):
        m,n=max(low,i*step),min(high,(i+1)*step)
        if n-m<1e-7:continue
        k=((i*9+i*i*13)%19)/18
        wood=tint(base,(43,27,20),(.055+k*.125)*strength)
        panel=(m,n,lo,hi) if along else (a,b,m,n)
        emit(panel,wood)
        # Long seams; one narrow highlight and darker lower lip. Do not paint hairline grain.
        if abs(m-i*step)<1e-6 and strength>0 and n-m>.020:
            emit((m,m+.011,lo,hi) if along else (a,b,m,m+.010),tint(wood,(38,27,25),.64*strength))
            if n-m>.08 and k>.39:
                emit((m+.011,m+.025,lo,hi) if along else (a,b,m+.010,m+.025),
                     tint(wood,(208,161,108),.31*strength))

def warm_wall(img,c,deck,side,pts,lights,inside):
    # Project local fall-off into the real surface, constrained by its opaque
    # polygon. Multiple practicals accumulate to a bounded illustrated tint.
    from .bilik_art import _bounds,_uv_grid
    box=_bounds(pts,c)
    if not box:return
    relevant=[o for o in lights if o['_mount']['side']==side and
               (o['_mount']['face']=='inside')==inside and o['intensity']>0]
    if not relevant:return
    x,y,x1,y1=box; uv=_uv_grid(deck,side,c,x,y,x1-x,y1-y)
    if uv is None:return
    u,v=uv; total=np.zeros((y1-y,x1-x),np.float32)
    for o in relevant:
        m=o['_mount'];r=o['radius']*.57
        clamped=np.minimum(1.,((u-m['center'])/r)**2+((v-(m['height']-.14))/(r*1.23))**2)
        total+=np.nan_to_num((1-clamped)**2*o['intensity'])
    _warm(img,box,pts,total,64)

def _warm(img,box,poly,total,gain):
    if not np.any(total>.005):return
    x,y,x1,y1=box
    lay=np.asarray(img.crop(box),np.float32)+np.minimum(1.,total)[:,:,None]*gain*np.array([1.,.59,.24],np.float32)
    mask=Image.new('L',(x1-x,y1-y))
    ImageDraw.Draw(mask).polygon([(a-x,b-y) for a,b in poly],fill=255)
    img.paste(Image.fromarray(np.clip(lay,0,255).astype('uint8')),box[:2],mask)

def warm_floor(img,c,deck,poly,lights):
    # Invert perspective over the actual boards. The pool always lands on
    # the same floor, not on people, away-side soil or at the screen centre.
    from .bilik_art import _bounds
    box=_bounds(poly,c)
    if not box:return
    x,y,x1,y1=box; yy,xx=np.ogrid[y:y1,x:x1]
    height=c.eye[1]-deck.floor
    den=yy-c.horizon
    if abs(height)<.05:return
    zz=np.divide(c.height*c.lens*height,den,out=np.full_like(den,np.nan,dtype=np.float32),where=abs(den)>.001)
    off=(xx-c.width*c.center_x)*zz/(c.height*c.lens)
    fx,fz,_=c.basis
    wx=c.eye[0]+fx*zz+fz*off; wz=c.eye[2]+fz*zz-fx*off
    total=np.zeros((y1-y,x1-x),np.float32)
    for lamp in lights:
        a,h,b=lamp['_world_origin'];r=lamp['radius']
        if h-deck.floor>r*1.05:continue
        strength=1.-min(.86,(h-deck.floor)/r*.69)
        s=((wx-a)**2+(wz-b)**2)/(r*.78)**2
        total+=np.nan_to_num(np.maximum(0.,1.-s)**2*lamp['intensity']*strength)
    _warm(img,box,poly,total,51)

def lamp(img,d,c,p,o,emit_surface=None):
    deck,m=o['_host'],o['_mount']
    if not emit_surface and not timber.lamp_facing(deck,m,c):return
    y=o['_world_origin'][1]
    if not emit_surface and p.get('night'):
        from .rimba_look import lamp_halo
        lamp_halo(img,c,p,o,y-o['height'])
    # The bracket starts inside the physical wall face and runs to the lantern.
    # Every face uses the same metric anchor as the emitted light.
    faces=[]
    def block(a,b,lo,hi,near,far,colors):
        cor=[timber.lamp_point(deck,m,u,h,z) for h in (lo,hi) for u,z in ((a,near),(b,near),(b,far),(a,far))]
        for ids,i in (((4,5,6,7),0),((0,1,5,4),1),((1,2,6,5),2),((2,3,7,6),1),((3,0,4,7),2),((0,1,2,3),2)):
            q=[cor[k] for k in ids]
            if emit_surface:emit_surface(q,colors[i])
            else:faces.append((sum(c.depth(pt) for pt in q)*.25,q,colors[i]))
    iron=((108,89,70),(53,46,43),(64,55,48)) if p.get('night') else ((132,112,83),(81,66,54),(99,81,64))
    lit=((228,171,96),(225,157,78),(174,114,59)) if p.get('night') else ((173,144,95),(164,133,87),(124,105,76))
    block(-.061,.061,-.12,.195,-.006,.018,iron)
    block(-.020,.020,.15,.184,.014,.245,iron)
    block(-.013,.013,.095,.167,.220,.249,iron)
    block(-.071,.071,-.066,.097,.168,.307,iron)
    block(-.058,.058,-.051,.075,.162,.314,lit)
    block(-.082,.082,.080,.111,.159,.312,iron)
    block(-.077,.077,-.076,-.052,.158,.318,iron)
    for u in (-.058,.058):block(u-.009,u+.009,-.063,.089,.302,.321,iron)
    for _,q,col in sorted(faces,key=lambda v:v[0],reverse=True):_quad(d,c,q,col)

def floorboards(img,d,c,p,deck,za,zb,poly,base,trim,bright,lights,walkers,door_angle=None):
    y=deck.floor
    d.polygon(poly,fill=base)
    floor_faces(deck,za,zb,base,trim,bright,lambda pts,col:_quad(d,c,pts,col))
    # Threshold splits receivers so light cannot travel under a solid wall to
    # the porch or vice versa; the actual visible plate remains fixed.
    local=[o for o in lights if (o['_mount']['face']=='outside')==(zb<=-deck.hd)]
    if za>=-deck.hd-1e-6:window_light(img,c,p,deck,poly,door_angle)
    if local:warm_floor(img,c,deck,poly,local)
    for (x,z),h in walkers:
        u,v=deck.inverse(x,z)
        if not za<=v<=zb or abs(u)>=deck.hw-.03:continue
        fx,fz=-.28,.13
        if local:
            a,_,b=min((o['_world_origin'] for o in local),key=lambda o:math.hypot(o[0]-x,o[2]-z))
            norm=max(.25,math.hypot(x-a,z-b))
            fx,fz=(x-a)*.28/norm,(z-b)*.28/norm
        shadow=((-h*.105,0.),(h*.08,.07),(.11+fx*h,fz*h),(-.08+fx*h,fz*h-.05))
        pts=[deck.point(min(deck.hw,max(-deck.hw,u+a)),y+.004,min(zb,max(za,v+b))) for a,b in shadow]
        _quad(d,c,pts,tint(base,trim,.48))


def window_light(img,c,p,deck,poly,door_angle=None):
    """Restrained local daylight/moon bounce through actual openings only."""
    from .bilik_art import _bounds
    box=_bounds(poly,c)
    holes=[o for o in bilik.openings(deck) if o.open]
    if not holes or not box:return
    x,y,x1,y1=box;yy,xx=np.ogrid[y:y1,x:x1]
    den=yy-c.horizon
    zz=np.divide(c.height*c.lens*(c.eye[1]-deck.floor),den,
                 out=np.full_like(den,np.nan,dtype=np.float32),where=abs(den)>.001)
    off=(xx-c.width*c.center_x)*zz/(c.height*c.lens)
    fx,fz,_=c.basis
    wx=c.eye[0]+fx*zz+fz*off-deck.x;wz=c.eye[2]+fz*zz-fx*off-deck.z
    ax,az=wx*math.cos(deck.yaw)+wz*math.sin(deck.yaw),-wx*math.sin(deck.yaw)+wz*math.cos(deck.yaw)
    q=np.zeros((y1-y,x1-x),np.float32)
    for aperture in holes:
        along,distance={'front':(ax,az+deck.hd),'back':(ax,deck.hd-az),
                        'right':(az,deck.hw-ax),'left':(az,ax+deck.hw)}[aperture.side]
        # Deliberately broad wash, not a literal hard cast/bounce simulation.
        far=2.1 if aperture.door else 1.62
        spread=aperture.width*.54+np.maximum(0,distance)*.24
        measure=(along-aperture.u-distance*.22)/spread
        w=np.maximum(0,1-measure**2)**2
        travel=np.maximum(0,1-np.abs(distance-aperture.bottom*.73)/far)**1.3
        admission=1. if door_angle is None else max(0.,math.sin(math.radians(door_angle)))**1.31
        q+=np.nan_to_num(w*travel)*(admission if aperture.door else .69)
    if not np.any(q>.005):return
    nightly=p.get('night',False) or p['sky_top'][0]<45
    gain=26 if nightly else 43
    col=np.array([.41,.60,.78] if nightly else [.99,.88,.65],np.float32)
    tile=np.asarray(img.crop(box),np.float32)+np.minimum(1.,q)[:,:,None]*gain*col
    m=Image.new('L',(x1-x,y1-y));ImageDraw.Draw(m).polygon([(a-x,b-y) for a,b in poly],fill=255)
    img.paste(Image.fromarray(np.clip(tile,0,255).astype('uint8')),box[:2],m)


def floor_faces(deck,za,zb,base,trim,bright,emit):
    cfg=deck.source['timber']
    along=cfg.get('floor_direction','along')=='along'
    step=cfg.get('board_width',.236)
    strength=cfg.get('board_strength',.57)
    lo,hi=(-deck.hw,deck.hw) if along else (za,zb)
    y=deck.floor
    for i in range(math.floor(lo/step),math.ceil(hi/step)):
        a,b=max(lo,i*step),min(hi,(i+1)*step)
        if b-a<1e-8:continue
        u=((i*17+i*i*11)%31)/30
        def plot(j,k,col):
            if along:pts=[(j,y,za),(k,y,za),(k,y,zb),(j,y,zb)]
            else:pts=[(-deck.hw,y,j),(deck.hw,y,j),(deck.hw,y,k),(-deck.hw,y,k)]
            emit([deck.point(*q) for q in pts],col)
        plot(a,b,tint(base,trim,(.05+.17*u)*strength))
        if abs(a-i*step)<1e-6 and strength>0 and b-a>.022:
            plot(a,a+.012,tint(base,trim,.58*strength))
            if u>.34:plot(a+.012,a+.023,tint(base,bright,.39*strength))
