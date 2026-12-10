"""Painted Rimba light and foliage; no raster source or remote inference."""
from functools import lru_cache
import math
import numpy as np
from PIL import Image,ImageDraw
from .style import tint,sky

def enabled(p):
    return p.get('family')=='rimba'

def actor(p,rgb):
    if not enabled(p):return rgb
    if p['night']:
        r,g,b=rgb
        # Cool shaded fabric; brown skin remains distinct from wood and silhouette.
        return round(r*.73+16),round(g*.75+18),round(b*.78+24)
    return tint(rgb,(174,168,133),.13)

def sky_plate(c,p,world):
    w,h=c.width,c.height
    pic=sky(w,h,p,c.horizon,c.basis[0])
    if not p['night']:return pic
    at=world.get('atmosphere',{})
    m=at.get('moon_strength',.83)
    yaw=math.radians(at.get('moon_yaw',12));elev=math.radians(at.get('moon_elevation',17))
    look=(math.sin(yaw),math.cos(yaw))
    q=(c.eye[0]+140*look[0],c.eye[1]+140*math.tan(elev),c.eye[2]+140*look[1])
    xy=c.point(q)
    if not xy or m<=0:return pic
    # Optical glow is part of the sky, behind the authored trees and buildings.
    x,y=xy; ss=w*.056
    if not -ss*4<x<w+ss*4 or not -ss*4<y<h+ss*4:return pic
    a=np.asarray(pic,dtype=np.float32).copy()
    yy,xx=np.ogrid[:h,:w]
    rr=((xx-x)**2+(yy-y)**2)/(ss*ss)
    gl=np.exp(-rr*.54)*m*67+np.exp(-rr*6.4)*m*95
    gl+=np.clip((.139-rr)*18,0,1)*m*54
    a+=gl[:,:,None]*np.array([.76,.90,1.00],dtype=np.float32)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))

@lru_cache(maxsize=32)
def leaf_points(seed,n=11):
    # Closely spaced, non-cut-out lobes, not triangles or repeated circles.
    return tuple((math.cos(i*math.tau/n)*(.87+.13*math.sin(i*12.343+seed*1.7)),
                  math.sin(i*math.tau/n)*(.88+.12*math.sin(i*8.81+seed*1.35))) for i in range(n))

def canopy_cluster(d,p,xx,yy,ss,base,var,shadow,t):
    clip=leaf_points(var)
    w=ss*.86;h=ss*(.37+.05*var)
    d.polygon([(xx+x*w,yy+y*h) for x,y in clip],fill=base)
    for i in range(4):
        ph=var*1.47+i*1.79;u=math.cos(ph)*ss*.54;v=math.sin(ph)*ss*.32
        radius=ss*(.15+.034*(i%3))
        mottle=p.get('leaf_mottle',1.)
        sub=tint(base,p['bamboo_lit'],((.14+.07*i) if not p['night'] else .11+.044*i)*mottle)
        ox,oy=xx+u,yy+v
        d.polygon([(ox+a*radius,oy+b*radius*.65) for a,b in leaf_points(i+var*5+8)],fill=sub)
    if shadow:
        d.polygon([(xx+ss*.12,yy+h*.60),(xx+ss*.66,yy+h*.38),(xx+ss*.51,yy+h*.71),
                   (xx+ss*.08,yy+h*.96)],fill=tint(base,p['ink'],.13))

def mist(img,c,p,world):
    strength=world.get('atmosphere',{}).get('mist',.42)
    if not strength:return img
    # Restrained distant band. Grading below retains the clear foreground silhouette.
    w,h=img.size
    a=np.asarray(img,np.float32)
    y=np.arange(h,dtype=np.float32)[:,None]
    g=np.exp(-((y-(c.horizon+.049*h))/(.075*h))**2)*strength*p.get('mist_strength',.082 if p['night'] else .095)
    haze=np.array(p['haze'],np.float32)[None,None,:]
    return Image.fromarray(np.clip(a*(1-g[:,:,None])+haze*g[:,:,None],0,255).astype('uint8'))

def bulbs(img,c,p,items):
    if not p['night']:return
    w,h=img.size
    for o in items:
        x,z=o['at'];rad=o['radius'];mag=o['intensity']
        q=c.point((x,0.,z));scale=c.pixels((x,0.,z))
        if q is None or mag<=0:continue
        cx,cy=q;rx=min(w*.48,scale*rad);ry=rx*.31
        a=max(0,math.floor(cx-rx));b=min(w,math.ceil(cx+rx))
        c0=max(0,math.floor(cy-ry));d0=min(h,math.ceil(cy+ry))
        if a>=b or c0>=d0:continue
        yy,xx=np.ogrid[c0:d0,a:b]
        r=((xx-cx)/max(1,rx))**2+((yy-cy)/max(1,ry))**2
        gl=np.maximum(0.,1-r)**2*mag*66
        patch=np.asarray(img.crop((a,c0,b,d0)),np.float32)+gl[:,:,None]*np.array([1,.62,.23])
        img.paste(Image.fromarray(np.clip(patch,0,255).astype('uint8')),(a,c0))

def practical(d,c,p,o,ground):
    x,z=o['at']; y=ground+o['height']
    s=c.pixels((x,y,z));q=c.point((x,y,z))
    if s is None or q is None:return
    sx,sy=q;w=max(3,s*.105);h=w*1.42
    d.line((sx,sy-h*.52,sx,sy-h*.95),fill=p['trim'],width=max(1,round(w*.11)))
    d.rounded_rectangle((sx-w*.5,sy-h*.5,sx+w*.5,sy+h*.47),radius=max(1,w*.08),
                        fill='#d99f61' if p['night'] else '#9e835c',outline=p['ink'],width=max(1,round(w*.13)))
    if p['night']:
        d.ellipse((sx-w*.25,sy-h*.22,sx+w*.22,sy+h*.26),fill='#f2c174')

def cast_shadow(d,c,p,w,at,height,local=1.):
    x,z=at;y=w.path_support(at)+.003
    if p['night']:dx,dz=-.28,.16
    else:dx,dz=.56,.27
    put=[(x-.085*height,y,z-.055*height),(x+.09*height,y,z+.04*height),
         (x+dx*height*local+.10*height,y,z+dz*height*local+.07*height),
         (x+dx*height*local-.12*height,y,z+dz*height*local-.048*height)]
    if w.landform:
        if any(w.landform.wet((u,v)) and not (w.landform.bridge and w.landform.bridge.support((u,v)) is not None)
               for u,_,v in put):
            return
        put=[(u,w.path_support((u,v))+.004,v) for u,_,v in put]
    q=c.polygon(put)
    if len(q)>=3:d.polygon(q,fill=tint(p['soil'],p['ink'],.32 if p['night'] else .26))

def lamp_halo(img,c,p,o,ground):
    if not p['night'] or o['intensity']<=0:return
    x,z=o['at'];q=c.point((x,ground+o['height'],z))
    pp=c.pixels((x,ground+o['height'],z))
    if not q or not pp:return
    w,h=img.size;cx,cy=q
    size=min(w*.24,max(4.,pp*o['radius']*.56))
    i=max(0,math.floor(cx-size));j=min(w,math.ceil(cx+size))
    k=max(0,math.floor(cy-size));l=min(h,math.ceil(cy+size))
    if i>=j or k>=l:return
    yy,xx=np.ogrid[k:l,i:j]
    q=((xx-cx)**2+(yy-cy)**2)/(size*size)
    g=np.exp(-q*7.)*43*o['intensity']
    a=np.asarray(img.crop((i,k,j,l)),np.float32)+g[:,:,None]*np.array([1.,.69,.35])
    img.paste(Image.fromarray(np.clip(a,0,255).astype(np.uint8)),(i,k))
