"""Bounded vector painter for the audited V8 art ledger (no SVG execution)."""
from functools import lru_cache
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

TOKEN = re.compile(r'[MLQZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)')
SOURCE = Path(__file__).with_name('character_assets')/'manhwa_v8.json'


@lru_cache(maxsize=1)
def ledger():
    return json.loads(SOURCE.read_text(encoding='utf-8'))


def contours(path):
    tokens=TOKEN.findall(path)
    if ''.join(tokens)!=re.sub('[,\\s]','',path):raise ValueError('unknown V8 vector command')
    runs=[];p=[];i=0
    while i<len(tokens):
        k=tokens[i];i+=1
        if k=='Z':
            if len(p)>=3:runs.append(p)
            p=[]
        elif k in ('M','L','Q'):
            a,b=float(tokens[i]),float(tokens[i+1]);i+=2
            if k=='Q':
                x,y=p[-1];q=float(tokens[i]);r=float(tokens[i+1]);i+=2
                for t in np.arange(1,17)/16:
                    p.append(((1-t)**2*x+2*t*(1-t)*a+t*t*q,(1-t)**2*y+2*t*(1-t)*b+t*t*r))
            else:p.append((a,b))
        else:raise ValueError('malformed V8 vector')
    if p:raise ValueError('V8 contour is not closed')
    cloud=np.asarray([v for row in runs for v in row],np.float32)
    sizes=np.cumsum([len(row) for row in runs[:-1]])
    cloud.setflags(write=False)
    return cloud,sizes


@lru_cache(maxsize=8)
def view(id):
    s=ledger()['views'][id]
    return s,tuple((role,fill,alpha,*contours(path)) for role,fill,alpha,path in s['paints'])


def coverage(points, split, size):
    """SVG even-odd compounds preserve holes and ink highlights at any pose."""
    mask=Image.new('1',size)
    w,h=size
    for pg in np.split(points,split):
        a=np.floor(pg.min(axis=0)).astype(int)
        b=np.ceil(pg.max(axis=0)).astype(int)+1
        x,y=max(0,int(a[0])),max(0,int(a[1]))
        r,s=min(w,int(b[0])),min(h,int(b[1]))
        if r<=x or s<=y:continue
        local=Image.new('1',(r-x,s-y))
        ImageDraw.Draw(local).polygon(tuple(map(tuple,pg-(x,y))),1)
        mask.paste(ImageChops.logical_xor(mask.crop((x,y,r,s)),local),(x,y))
    return mask.convert('L')


def rgba_color(paint):
    return [int(paint[j:j+2],16) for j in (1,3,5)]


def gradient(paint,box,points,opts=None):
    a,b,c,d=box
    x1,y1,x2,y2,*colors=paint
    if opts:colors=opts
    lo=points.min(axis=0);hi=points.max(axis=0)
    span=np.maximum(1.e-6,hi-lo)
    # SVG objectBoundingBox gradients solve t in the normalized unit box.
    v=np.asarray((x2-x1,y2-y1))
    x,y=(np.arange(a,c,dtype=np.float32)+.5-lo[0])/span[0],(np.arange(b,d,dtype=np.float32)+.5-lo[1])/span[1]
    t=np.clip(((x[None,:]-x1)*v[0]+(y[:,None]-y1)*v[1])/np.dot(v,v),0.,1.)[...,None]
    q,r=map(np.array,map(rgba_color,colors))
    return Image.fromarray(np.uint8(q+(r-q)*t+.5)).convert('RGBA')


def lay(tile,mask,fill,points,alpha=1.,gradient_options=None):
    box=mask.getbbox()
    if box is None:return
    a,b,c,d=box
    sub=mask.crop(box)
    if alpha<1.:sub=sub.point(lambda z:round(z*alpha))
    patch=Image.new('RGBA',sub.size,fill) if isinstance(fill,str) else gradient(fill,box,points,gradient_options)
    patch.putalpha(sub)
    tile.alpha_composite(patch,(a,b))


def draw_art(surface,id,transform,palette=None,*,region=None,special=None,bounds=None,material_edge=0):
    art,paths=piece(id,bounds) if bounds else view(id)
    options=palette or {}
    sets={}
    measured={}
    if material_edge:
        # The flat front/side source overlaps a hand with pants and loose
        # strands with a sleeve. For a separated sleeve keep only ink in
        # reach of the original painted skin/shirt planes, not those unrelated
        # paths that happen to lie in the cropped box.
        cut=Image.new('L',surface.size)
        for role,fill,alpha,xy,splits in paths:
            if role not in ('skin-color','shirt-color'):continue
            z=transform(xy,role)
            mask=coverage(z,splits,surface.size)
            measured[role]=(z,mask)
            cut=ImageChops.lighter(cut,mask)
        region=cut.filter(ImageFilter.MaxFilter(material_edge))
    for role,fill,alpha,xy,splits in paths:
        if role in measured:z,paths_mask=measured[role]
        else:
            z=transform(xy,role)
            paths_mask=coverage(z,splits,surface.size)
        sets[role]=paths_mask
        if region is not None:paths_mask=ImageChops.multiply(paths_mask,region)
        if special is not None and fill.startswith('#'):
            keep,extra=special(role,paths_mask,fill)
            for selected,value in extra:lay(surface,selected,value,z,alpha)
            paths_mask=keep
        if fill in art['gradients']:
            opt=[options.get(fill+'_base',art['gradients'][fill][4]),
                 options.get(fill+'_shadow',art['gradients'][fill][5])]
            lay(surface,paths_mask,art['gradients'][fill],z,alpha,opt)
        else:lay(surface,paths_mask,fill,z,alpha)
    return sets


def crop_contour(poly,rect):
    # Sutherland-Hodgman on a rectangle. Clip before deformation so when a
    # thigh crosses a torso neither implicitly cuts holes in the other.
    for axis,edge,sign in ((0,rect[0],1),(0,rect[2],-1),(1,rect[1],1),(1,rect[3],-1)):
        if len(poly)<3:return []
        dst=[]
        a=poly[-1];A=sign*(a[axis]-edge)
        for b in poly:
            B=sign*(b[axis]-edge)
            if (A>=0.)!=(B>=0.):
                dst.append(a+(b-a)*(A/(A-B)))
            if B>=0.:dst.append(b)
            a,A=b,B
        poly=dst
    return poly


@lru_cache(maxsize=52)
def piece(id,rect):
    art,paths=view(id);out=[]
    for role,fill,alpha,xy,splits in paths:
        rings=[]
        for pg in np.split(xy,splits):
            if (pg[:,0].max()<rect[0] or pg[:,0].min()>rect[2] or
                    pg[:,1].max()<rect[1] or pg[:,1].min()>rect[3]):continue
            contour=crop_contour(pg,rect)
            if len(contour)>=3:
                # Subdivide new clipping edges so bend depends on the continuous
                # arm/knee weight rather than endpoints forming one long chord.
                q=[]
                for a,b in zip(contour,contour[1:]+contour[:1]):
                    n=max(1,int(np.linalg.norm(b-a)/8)+1)
                    q.extend(a+(b-a)*j/n for j in range(n))
                rings.append(q)
        if rings:
            p=np.asarray([z for r in rings for z in r],np.float32)
            p.setflags(write=False)
            out.append((role,fill,alpha,p,np.cumsum([len(q) for q in rings[:-1]])))
    return art,tuple(out)
