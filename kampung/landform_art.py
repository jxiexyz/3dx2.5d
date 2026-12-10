"""Painter passes for opt-in terrain, bounded water and a grounded timber deck."""
from math import ceil, dist, hypot, sin
from random import Random
from PIL import Image, ImageDraw
from .style import colour, tint
from . import place


def polygon(d,c,pts,color):
    xy=c.polygon(pts)
    if len(xy)>2:
        d.polygon(xy,fill=color)


def terrain(d,c,p,form):
    mesh=form.terrain
    base=colour(mesh.colour or p['soil'])
    faces=[]
    for face,dx,dz in mesh.faces:
        depth=sum(c.depth(q) for q in face)/3.
        if depth < c.near and all(c.depth(q)<c.near for q in face):
            continue
        mid=sum(q[1] for q in face)/3.
        shade=max(0.,min(.28,.06+dx*.19+dz*.13))
        tone=tint(tint(base,p['seed'],min(.33,max(0.,mid*.042))),p['ink'],shade)
        color=tint(tone,p['haze'],min(.72,max(0.,(depth-10.)/72.)))
        faces.append((depth,face,color))
    for _,face,col in sorted(faces,reverse=True):
        polygon(d,c,face,col)


def path_panels(form,r):
    half=r['width']*.5; rise=r.get('rise',.04)
    pts=r['points']; grid=[]
    for j,a in enumerate(pts):
        b=pts[max(0,j-1)]; z=pts[min(len(pts)-1,j+1)]
        dx,dz=z[0]-b[0],z[1]-b[1]; n=hypot(dx,dz) or 1.
        grid.append([(a[0]+sign*half*dz/n,a[1]-sign*half*dx/n) for sign in (-1,1)])
    for a,b in zip(grid,grid[1:]):
        longest=max(dist(x,y) for x,y in zip(a,b)); steps=max(1,ceil(longest/.45))
        def width(f):
            return [(x+(z-x)*f,y+(w-y)*f) for (x,y),(z,w) in zip(a,b)]
        for i in range(steps):
            left,right=width(i/steps); nxt_l,nxt_r=width((i+1)/steps)
            yield [(x,form.base((x,z))+rise+.007,z) for x,z in (left,right,nxt_r,nxt_l)]


def path(d,c,p,form,r):
    patches=[]
    for q in path_panels(form,r):
        depth=sum(c.depth(u) for u in q)*.25
        if depth<-1 and all(c.depth(u)<c.near for u in q):continue
        patches.append((depth,q))
    top=colour(r.get('color',p['bund']))
    for dep,q in sorted(patches,reverse=True):
        color=tint(top,p['haze'],max(0.,min(.42,(dep-13)/72.)))
        polygon(d,c,q,color)


def banks(d,c,p,form,emit=None):
    """A dry verge shaded into the shore, on the same metric footprint."""
    w=form.water
    orientation=1 if sum(a[0]*b[1]-a[1]*b[0] for a,b in place.edges(w.outline))>0 else -1
    for i,(a,b) in enumerate(place.edges(w.outline)):
        length=dist(a,b)
        nx=orientation*(b[1]-a[1])/length
        nz=-orientation*(b[0]-a[0])/length
        n=max(1,ceil(length/1.15))
        for j in range(n):
            def q(t,k):
                x=a[0]+(b[0]-a[0])*t+nx*k
                z=a[1]+(b[1]-a[1])*t+nz*k
                return x,form.base((x,z))+.009,z
            width=.29+.17*sin(i*1.74+j*.39)**2
            inner=q(j/n,.015),q((j+1)/n,.015)
            outer=q(j/n,width),q((j+1)/n,width)
            tone=tint(p['soil'],p['bund_edge'],.20+.06*sin(i+j))
            points=[*inner,outer[1],outer[0]]
            if emit is None:polygon(d,c,points,tone)
            else:emit(points,tone)


def wet_mask(size,c,w):
    mask=Image.new('L',size)
    d=ImageDraw.Draw(mask)
    for patch in w.patches:
        polygon(d,c,[(x,w.level,z) for x,z in patch],255)
    return mask


def reflection(img,c,p,w,world,t,wind,body):
    from dataclasses import replace
    # Use the actual optical geometry for landscape reflections. With the
    # mirror camera's horizon inverted, flipping the small plate reproduces
    # the projected vertical reflection across the authored water height.
    y=w.level
    mirror=replace(c,width=max(64,c.width//2),height=max(112,c.height//2),
                   eye=(c.eye[0],2*y-c.eye[1],c.eye[2]),
                   look=(c.look[0],2*y-c.look[1],c.look[2]),anchor=1.-c.anchor)
    plate=Image.new('RGB',(mirror.width,mirror.height),body)
    d=ImageDraw.Draw(plate)
    for ridge in world.data.get('setting',{}).get('ridges',[]):
        tone=tint(colour(ridge.get('color',p['hill_far'])),p['haze'],.38)
        for face in place.ridge_mesh(ridge,y):
            polygon(d,mirror,face,tone)
    plants=sorted((o for o in world.objects.values() if o['kind'] in place.PLANTS
                   and w.shore(o['at'])<=10.),key=lambda o:c.depth((o['at'][0],0.,o['at'][1])),reverse=True)
    for ob in plants:
        world.plant(d,mirror,p,ob,t,wind)
    if p.get('night'):
        for ob in world.objects.values():
            if ob['kind']!='practical' or ob.get('_mount') or w.shore(ob['at'])>4.:continue
            x,z=ob['at']
            point=(x,world.path_support((x,z))+ob.get('height',1.),z)
            q=mirror.point(point);scale=mirror.pixels(point)
            if q is None:continue
            a,b=q;s=min(mirror.width*.02,max(1.0,scale*.07))
            d.ellipse((a-s,b-1.7*s,a+s,b+1.7*s),fill=(182,145,99))
    smaller=plate.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    full=smaller.resize(img.size,Image.Resampling.BICUBIC)
    img.paste(Image.blend(img,full,w.reflection*.74))


def water(img,c,p,w,world,t,wind):
    mask=wet_mask(img.size,c,w)
    bound=mask.getbbox()
    if not bound:return
    body=colour(w.color or tint(p['paddy'],p['sky_mid'],.27))
    if w.color and p.get('night'):
        body=tint(body,p['paddy'],.56)
    sheet=Image.new('RGB',img.size,body)
    d=ImageDraw.Draw(sheet)
    x0,y0,x1,y1=bound
    # Restrained value shift, tied to the real projected horizon, then clipped.
    # Do not bring in grit, a fullscreen duplicate plate, or bloom on the banks.
    h=img.height
    def tone(yy):
        return tint(body,p['sky_mid'],max(.02,min(.22,.23-((yy-c.horizon)/h)*.50)))
    strip=Image.new('RGB',(1,y1-y0));strip.putdata([tone(y) for y in range(y0,y1)])
    sheet.paste(strip.resize((x1-x0,y1-y0)),(x0,y0))
    if w.reflection:
        reflection(sheet,c,p,w,world,t,wind,body)
        d=ImageDraw.Draw(sheet)
    rng=Random(w.seed)
    def mark(a,b,weight,thal=.017):
        x,z=a;u,v=b
        if not w.contains(a) or not w.contains(b):return
        pts=[(x,w.level+.002,z),(u,w.level+.002,v),
             (u,w.level+.002,v+thal),(x,w.level+.002,z+thal*.53)]
        col=tint(tone(c.point((x,w.level,z))[1] if c.point((x,w.level,z)) else y1),
                 p['paddy_shine'],weight)
        polygon(d,c,pts,col)
    if w.ripple:
        if w.mode=='river':
            length=w.stations[-1]-w.stations[0]
            for j in range(min(220,max(39,round(length*4)))):
                v=rng.uniform(.08,.92); drift=rng.uniform(.85,1.15)
                s=w.stations[0]+(rng.random()*length+t*w.flow*drift)%length
                extent=rng.uniform(.25,1.50)
                end=min(s+extent,w.stations[-1]-.06)
                peak=w.ripple*rng.uniform(.17,.46)
                bank=min(1.,max(0.,(s-w.stations[0])/.75),max(0.,(w.stations[-1]-end)/.75))
                if end>s and bank>0:
                    mark(w.point(s,v),w.point(end,v+.013*sin(j)), peak*bank,.024+.014*sin(j*3.1))
        else:
            xx,zz=zip(*w.outline)
            for j in range(143):
                x=rng.uniform(min(xx),max(xx));z=rng.uniform(min(zz),max(zz))
                phase=.17*t+j*1.713
                start=x+sin(phase)*.16
                length=rng.uniform(.14,1.75)
                blink=.76+.24*sin(phase*.67)
                mark((start,z),(start+length,z+.011*sin(j)),
                     w.ripple*blink*rng.uniform(.24,.66),.026)
    for j,(a,b) in enumerate(place.edges(w.outline)):
        # Subdued, low shoreline segments: nearer broad contour, soft far bank.
        n=max(1,ceil(dist(a,b)/1.2))
        for k in range(n):
            if sin((j+3)*2.17+k*.78)<-.58:continue
            q=[]
            for u in ((k+.06)/n,(k+.81)/n):
                x=a[0]+(b[0]-a[0])*u;z=a[1]+(b[1]-a[1])*u
                q.append(c.point((x,w.level+.002,z)))
            if all(q):
                d.line(q,fill=tint(body,p['bund_edge'],.36),width=max(1,round(img.height*.0017)))
    img.paste(sheet,(0,0),mask)


def bridge_items(c,p,bridge,water,emit=None):
    b=bridge
    wood=colour(b.spec.get('color',p['trim']))
    upper=tint(wood,p['bund'],.37);edge=tint(wood,p['ink'],.34)
    top=tint(wood,p['dry'],.26)
    result=[]
    def face(pts,col,offset=0.):
        if emit is not None:
            emit(pts,col)
            return
        dep=sum(c.depth(q) for q in pts)/len(pts)+offset
        if all(c.depth(q)<c.near for q in pts):return
        result.append((dep,8,(pts,col)))
    def stick(a,z,thick,col):
        x,y,k=a;u,h,w=z
        if emit is not None:
            # Opposite camera angles see the same squared support, not a
            # camera-facing billboard. Keep the authored top and foot anchors.
            axes=[b.axis,b.cross]
            def ring(p):
                return [(p[0]+thick*(aa*axes[0][0]+bb*axes[1][0]),p[1],
                         p[2]+thick*(aa*axes[0][1]+bb*axes[1][1]))
                        for aa,bb in ((-1,-1),(1,-1),(1,1),(-1,1))]
            floor,cap=ring(a),ring(z)
            face(cap,tint(col,top,.20))
            for j in range(4):
                k=(j+1)%4
                face((floor[j],floor[k],cap[k],cap[j]), tint(col,edge,.22+.10*(j%2)))
            return
        dx,dz,_=c.basis
        face([(x-thick*dz,y,k+thick*dx),(x+thick*dz,y,k-thick*dx),
              (u+thick*dz,h,w-thick*dx),(u-thick*dz,h,w+thick*dx)],col)
    n=max(10,round(b.span/.26));wide=b.half
    for j in range(n):
        a,jend=j/n,(j+1)/n
        end=a+(jend-a)*.984
        # The deck is backed by a continuous dark floor. Tiny board joins are
        # a value change and never transparent walking gaps.
        surface=[b.point(a,-wide),b.point(a,wide),b.point(jend,wide),b.point(jend,-wide)]
        # Deck top is beneath the already-grounded actor. Only rails have true
        # view-dependent near/far sorting against the actor's center.
        face(surface,edge,.31)
        face([b.point(a,-wide,.003),b.point(a,wide,.003),b.point(end,wide,.003),
              b.point(end,-wide,.003)],tint(upper,top,.18+.09*sin(j*1.71)),.30)
        for s in (-wide,wide):
            face([b.point(a,s),b.point(jend,s),b.point(jend,s,-.105),b.point(a,s,-.105)],edge,.25)
    count=max(3,round(b.span/1.7))
    for s in (-wide+.035,wide-.035):
        for j in range(count+1 if b.spec.get('rails',True) else 0):
            i=j/count
            stick(b.point(i,s,-.07),b.point(i,s,.82),.045,wood)
            if j<count and b.spec.get('rails',True):
                q=(j+1)/count
                side=-1. if s<0 else 1.
                face([b.point(i,s,.82),b.point(q,s,.82),b.point(q,s,.89),b.point(i,s,.89)],upper)
                face([b.point(i,s,.89),b.point(q,s,.89),b.point(q,s+side*.075,.89),b.point(i,s+side*.075,.89)],top)
                if emit is not None:
                    v=s+side*.075
                    face([b.point(i,v,.82),b.point(q,v,.82),b.point(q,v,.89),b.point(i,v,.89)],upper)
                    face([b.point(i,s,.82),b.point(q,s,.82),b.point(q,v,.82),b.point(i,v,.82)],edge)
        if b.spec.get('posts',True):
            for i in (.29,.71):
                x,z=b.xz(i,s)
                if water.contains((x,z)):
                    stick((x,water.level-.015,z),b.point(i,s,-.08),.093,edge)
    return result
