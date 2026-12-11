"""Shared 2-D painted joints projected to 3-D per fragment, never a flat overlay."""
import base64
from io import BytesIO
from itertools import product
import math

import numpy as np
from PIL import Image

from . import character_art, character_v3, facing, motion


def png(image):
    buf=BytesIO()
    image.save(buf,format="PNG",compress_level=1)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def view_mix(theta):
    """Deterministic interpolation of existing angle drawings, not a new 3/4 rig."""
    theta=facing.wrap(theta)
    k=abs(theta)
    side='right' if theta>=0 else 'left'
    for a,b,threshold in [('front',side,49.),(side,'rear',136.)]:
        if threshold-8.<k<threshold+8.:
            u=(k-(threshold-8.))/16.
            ease=u*u*(3.-2.*u)
            return ((a,1.-ease),(b,ease))
    return ((facing.face_label(theta),1.),)


def layer_depth(camera,nodes,shape,box,front):
    x0,y0,*_=box
    vy,vx=np.ogrid[y0+.5:y0+shape[0],x0+.5:x0+shape[1]]
    values=[(*camera.point(p),camera.depth(p)) for p in nodes]
    result=np.full(shape,values[0][2]-front,dtype=np.float32)
    if len(values)==1:return result
    nearest=np.full(shape,np.inf,dtype=np.float32)
    for (x,y,z),(a,b,c) in zip(values,values[1:]):
        dx,dy=a-x,b-y
        u=np.clip(((vx-x)*dx+(vy-y)*dy)/max(1.e-7,dx*dx+dy*dy),0.,1.)
        d=(vx-x-u*dx)**2+(vy-y-u*dy)**2
        closer=d<nearest
        nearest[closer]=d[closer]
        # View depth follows the same projected segment as the drawing.
        # Interpolating inverse depth keeps anchor depth perspective-correct.
        dep=1/(1/z*(1-u)+u/c)-front
        result[closer]=dep[closer]
    return result


def v8_depth(camera,pose,shape,box):
    """Assign the V8 artwork to real projected depth for physical occlusion."""
    y,x=np.ogrid[box[1]+.5:box[1]+shape[0]+.5,box[0]+.5:box[0]+shape[1]+.5]
    nearest=np.full(shape,np.inf,np.float32)
    zmap=np.full(shape,camera.depth(pose['hip']),np.float32)
    h=pose['height']
    chain=[([pose['head']],.092,.033),([pose['head'],pose['chest']],.065,.021),
           ([pose['chest'],pose['hip']],.105,.024)]
    for i in range(2):
        chain+= [([pose[k][i] for k in ('shoulders','elbows','hands')],.048,.012),
                 ([pose[k][i] for k in ('hips','knees','feet')],.061,.013)]
    for nodes, width, front in chain:
        for a,b in (zip(nodes,nodes[1:]) if len(nodes)>1 else [(nodes[0],nodes[0])]):
            ax,ay=camera.point(a);bx,by=camera.point(b)
            dep,back=camera.depth(a),camera.depth(b)
            dx,dy=bx-ax,by-ay
            t=np.clip(((x-ax)*dx+(y-ay)*dy)/max(1.e-5,dx*dx+dy*dy),0.,1.)
            w=max(1.,camera.pixels(a)*h*width)
            d=((x-ax-t*dx)**2+(y-ay-t*dy)**2)/w**2
            sel=d<nearest
            nearest[sel]=d[sel]
            zmap[sel]=1./((1-t[sel])/dep+t[sel]/back)-front*h
    return zmap


def build_layers(camera, rendered):
    box,layers,pose=rendered
    w,h=box[2]-box[0],box[3]-box[1]
    rgba=Image.new('RGBA',(w,h))
    depth=np.full((h,w),camera.depth(pose['hip']),dtype=np.float32)
    for stamp,nodes,front in layers:
        alpha=stamp.getchannel('A')
        if not alpha.getbbox():continue
        probe=(v8_depth(camera,pose,(h,w),box) if pose.get("_v8") and front==0. else
               layer_depth(camera,nodes,(h,w),box,front))
        visible=np.asarray(alpha)>25
        depth[visible]=probe[visible]
        rgba=Image.alpha_composite(rgba,stamp)
    return np.asarray(rgba).astype(np.float32)/255.,depth


def shadows(world,pose,stage,t,design):
    # Static local contact only. Follow each real stair/deck/terrain support;
    # airborne feet contribute less and a held/walking foot stays in place.
    rows=[]
    for i,(x,_,z) in enumerate(pose['feet']):
        y=world.path_support((x,z))
        lift=max(0.,pose['heel_y'][i]-y)
        weight=.15*max(0.,1.-lift/.22)
        if weight<.009:continue
        h=design['height']
        rx,rz=.082*h,.112*h
        steps=[]
        for j in range(16):
            a=math.tau*j/16
            u,v=x+math.cos(a)*rx,z+math.sin(a)*rz
            h0=world.path_support((u,v))
            if abs(h0-y)>.065:h0=y-.001
            steps.append((u,h0+.008,v))
        rows.append(dict(center=(x,y+.008,z),rim=steps,alpha=weight))
    if stage.get('_ride_ground'):
        from .ride import contact_shadows
        rows.extend(contact_shadows(world,stage['_ride_ground']))
    return rows


def practical_tint(art, depths, c, box, pose, lamps):
    """Subtle local warmth in world metres, on the same side as the lamp mount."""
    if not lamps:return
    nearby=[l for l in lamps if math.dist(l['pos'],pose['chest'])<l['radius']+1.]
    if not nearby:return
    iy,ix=np.ogrid[box[1]+.5:box[3],box[0]+.5:box[2]]
    fx,fz,_=c.basis
    u=(ix-c.width*c.center_x)/(c.height*c.lens)
    v=(c.horizon-iy)/(c.height*c.lens)
    x=c.eye[0]+depths*(fx+u*fz)
    y=c.eye[1]+depths*v
    z=c.eye[2]+depths*(fz-u*fx)
    total=np.zeros_like(depths)
    for lamp in nearby:
        a,b,d=lamp['pos']
        gain=(np.maximum(0.,1.-np.sqrt((x-a)**2+(y-b)**2+(z-d)**2)/lamp['radius']))**2
        if lamp['wall']:
            a,b,d=lamp['wall'];u,v,w=lamp['normal']
            gain*=((x-a)*u+(y-b)*v+(z-d)*w>=-.001)
        total+=gain*lamp['intensity']
    weight=np.clip(total,0,1)[:,:,None]
    art[:,:,:3]+=weight*(1-art[:,:,:3])*np.array([.21,.115,.04],np.float32)


def draw_hybrid(world,design,actor,c,p,t,mouth=None,contacts=None,lamps=(), *, elapsed=None, wind=None):
    # Legacy-only casts keep their clean design values, via the same modern
    # painted rig (not the old mesh prototype). An explicitly illustrated
    # episode never replaces its body with a 3-D template.
    design={"hair":"crop","garment":"trousers",**design}
    anchored=design.get("rig","legacy")=="illustrated"
    if not anchored:
        event=motion.action_at(actor,t)
        hint=facing.viewer(c,motion.sample(actor['path'],t,'at'))-facing.LABELS[event['face']]
        actor={**actor,"heading":hint}
    q,_,_=character_art.joints(world,design,actor,t,c)
    if character_v3.modern(design):
        labels=(((q['view'],1.),(q['head_view'],1.)),)
    elif anchored:
        labels=product(view_mix(q['body_angle']),view_mix(q['head_angle']))
    else:
        s=motion.action_at(actor,t)['face']
        labels=(((s,1.),(s,1.)),)
    # Only the tile size matters; the native drawing will allocate its own crop.
    class Size:
        size=(c.width,c.height)
    art=None; depths=None; strength=None; total=None; box=None; pose=None
    for (body,u),(head,v) in labels:
        weight=u*v
        if weight<.001:continue
        samples=character_art.draw(Size(),c,p,world,design,actor,t,mouth,contacts,
                                   layers=True,views=(body,head),elapsed=elapsed,wind=wind)
        if samples is None:continue
        rgba,z=build_layers(c,samples); box,_,pose=samples
        alpha=rgba[:,:,3]*weight
        if art is None:
            art=np.zeros_like(rgba)
            depths=z.copy()
            strength=np.zeros_like(z)
            total=np.zeros_like(z)
        frontal=alpha>strength
        depths[frontal]=z[frontal]
        strength[frontal]=alpha[frontal]
        art[:,:,:3]+=rgba[:,:,:3]*alpha[:,:,None]
        total+=alpha
    if art is None or not np.any(total>.01):return None
    art[:,:,:3]/=np.maximum(.0001,total[:,:,None])
    art[:,:,3]=total
    practical_tint(art,depths,c,box,pose,lamps)
    lower=float(depths.min()); upper=float(depths.max())+.00001
    quant=np.minimum(65535,np.maximum(0,np.round((depths-lower)/(upper-lower)*65535))).astype(np.uint16)
    depth_rgb=np.zeros((*quant.shape,3),np.uint8)
    depth_rgb[:,:,0]=(quant>>8).astype(np.uint8)
    depth_rgb[:,:,1]=(quant&255).astype(np.uint8)
    return dict(id=actor['id'],box=box,anchor=pose['hip'],space=(lower,upper),
                ink=png(Image.fromarray(np.uint8(np.clip(art,0,1)*255+.5),'RGBA')),
                depthMap=png(Image.fromarray(depth_rgb,'RGB')),
                shadow=shadows(world,pose,actor,t,design))
