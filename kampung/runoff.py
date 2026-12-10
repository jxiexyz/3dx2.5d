"""A shallow anchored wet trace spreading along a tabletop, not a rotating decal."""
from math import hypot
from PIL import ImageDraw


def front(keys, t):
    path = []
    for a,b in zip(keys,keys[1:]):
        if t < a['t']:
            break
        path.append((a['at'],a['width']))
        if t < b['t']:
            u=(t-a['t'])/(b['t']-a['t'])
            pt=tuple(x+(y-x)*u for x,y in zip(a['at'],b['at']))
            width=a['width']+(b['width']-a['width'])*u
            if u > 1e-6:
                path.append((pt,width))
            return path
    if t >= keys[-1]['t']:
        path.append((keys[-1]['at'],keys[-1]['width']))
    return path


def surface(image,c,world,obj,clock):
    from .composition import transform
    track=obj["runoff"]
    wet=front(track,clock)
    if len(wet)<2:
        return
    left=[];right=[];mid=[]
    for i,(pt,thickness) in enumerate(wet):
        prev=wet[max(i-1,0)][0];following=wet[min(i+1,len(wet)-1)][0]
        dx=following[0]-prev[0];dz=following[2]-prev[2]
        le=hypot(dx,dz)
        if le<1e-6:
            return
        x,y,z=pt
        # Narrow tapered front and asymmetric margins to avoid a uniform ribbon.
        r=thickness*.5*(.22 if i in (0,len(wet)-1) else 1.)
        nx,nz=-dz/le,dx/le
        left.append((x+nx*r,y,z+nz*r))
        right.append((x-nx*.79*r,y,z-nz*.79*r))
        if i>0:
            g=.41 if i%2 else -.13
            mid.append((x+nx*r*g,y+.0006,z+nz*r*g))
    path=lambda p: [transform(world,obj,q) for q in p]
    footprint=c.polygon(path(left+right[::-1]))
    inner=c.polygon(path([(pt[0]*.31+wet[i][0][0]*.69,pt[1],pt[2]*.31+wet[i][0][2]*.69) for i,pt in enumerate(left)]
                        +[(pt[0]*.31+wet[len(wet)-1-i][0][0]*.69,pt[1],pt[2]*.31+wet[len(wet)-1-i][0][2]*.69) for i,pt in enumerate(right[::-1])]))
    if len(footprint)<3:
        return
    ink=ImageDraw.Draw(image,"RGBA")
    ink.polygon(footprint,fill=(42,36,30,86))
    if len(inner)>2:
        ink.polygon(inner,fill=(63,73,68,55))
    if len(mid)>1:
        craft=lambda seq: [c.point(p) for p in path(seq)]
        for i in range(0,len(mid)-1,2):
            a,b=mid[i:i+2]
            short=tuple(x+.50*(y-x) for x,y in zip(a,b))
            pts=craft([a,short])
            if all(q is not None for q in pts):
                ink.line(pts,fill=(213,208,181,118),width=max(1,int(image.height/900)))
