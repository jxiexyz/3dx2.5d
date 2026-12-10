"""World-anchored, low-frequency packed-earth shading for metric ground and yards."""
import math
import numpy as np
from PIL import Image
from .style import colour,tint

def tone(spec,p,track=False):
    night=p.get('night',False) or p['sky_top'][0]<47
    raw=colour(spec.get('color','#a17b54'))
    wet=spec.get('damp',.15)
    base=tint(raw,(38,33,31),.56 if night else .20)
    base=tint(base,(49,39,33),.31*wet if night else .34*wet)
    if track:base=tint(base,(165,121,81),(.14 if night else .19)*(1-.62*wet))
    return base

def field(x,z,spec):
    """Broad sub-metre to multi-metre colour variation, no random grain or frame time."""
    k=spec.get('scale',1.)
    x=x/k;z=z/k
    seed=spec.get('seed',1)*.7823
    broad=np.sin(x*.92+z*1.31+seed)*.34+np.cos(x*1.17-z*.77-seed)*.26
    medium=np.sin(x*2.93+np.cos(z*2.64-seed)*.74+seed)*np.cos(z*2.45-x*.64)*.25
    compact=np.sin(x*6.08-z*2.17+seed)*np.cos(z*5.05+seed*.31)*.10
    return (broad+medium+compact)*spec.get('contrast',.48)

def paint(img,c,p,world):
    cfg=world.data['earth_material']
    if cfg.get('contrast',.48)<1e-7:return
    h,w=img.height,img.width
    # Evaluate on a reduced lattice, then interpolate. The maximum authored field
    # frequency is large in metres, with distance and screen-size suppression.
    a,b=max(24,math.ceil(w/4)),max(42,math.ceil(h/4))
    yy,xx=np.ogrid[:b,:a];xx=(xx+.5)*w/a-.5;yy=(yy+.5)*h/b-.5
    ux=(xx-w*c.center_x)/(h*c.lens)
    uy=(c.horizon-yy)/(h*c.lens)
    fx,fz,_=c.basis
    dx=fx+ux*fz;dz=fz-ux*fx
    eye=np.array(c.eye)
    old=np.asarray(img,np.uint8)
    # At large distance the effect smoothly loses contrast; sky, plants, rivers
    # and other user materials do not receive an earth texture by coincidence.
    with np.errstate(divide='ignore',invalid='ignore'):
        depth=-eye[1]/uy+np.zeros((1,a))
    dd=np.clip(depth,0,90)
    opacity=np.clip((36-dd)/27,0,1)*((depth>c.near)&(depth<40.))
    f=field(eye[0]+dd*dx,eye[2]+dd*dz,cfg)*opacity
    f=np.nan_to_num(f)
    distant=np.clip((dd-7.)/34.,0.,1.)
    flat_mask=np.all(old==p['soil'],axis=2)
    yard=world.yard
    if yard:
        # Reproject every ground triangle over its own plane. Use the same terrain
        # vertex set as the actor support function rather than a camera-space smear.
        use=np.full((b,a),False);dep=np.full((b,a),np.inf,np.float32)
        for strip in yard.strips:
            for tri,_ in strip:
                A,B,C=map(np.asarray,map(yard.point,tri))
                norm=np.cross(B-A,C-A);length=np.linalg.norm(norm)
                if length<1e-8:continue
                nx,ny,nz=norm; safe=nx*dx+ny*uy+nz*dz
                with np.errstate(divide='ignore',invalid='ignore'):
                    zz=np.dot(norm,A-eye)/safe
                ok=(zz>c.near)&(zz<dep)&(zz<90)
                if not np.any(ok):continue
                zzclip=np.clip(zz,0,90); X=eye[0]+zzclip*dx;Z=eye[2]+zzclip*dz
                def cross(Q,R):return (R[0]-Q[0])*(Z-Q[2])-(R[2]-Q[2])*(X-Q[0])
                locations=(cross(A,B),cross(B,C),cross(C,A))
                valid=(np.minimum.reduce(locations)>=-1e-5)|(np.maximum.reduce(locations)<=1e-5)
                ok=ok&valid
                if not np.any(ok):continue
                dep[ok]=zz[ok];use[ok]=True
                f[ok]=field(X[ok],Z[ok],cfg)*np.clip((36-zz[ok])/27,0,1)
        mask=np.asarray(Image.fromarray(use.astype('uint8')*255).resize((w,h),Image.Resampling.BILINEAR),np.float32)/255
        mask=np.maximum(mask,flat_mask.astype('float32'))
        distant=np.where(use,np.clip((dep-9.)/38.,0.,1.),distant)
    else:mask=flat_mask.astype('float32')
    shaped=np.asarray(Image.fromarray(f.astype('float32')).resize((w,h),Image.Resampling.BILINEAR))
    gain=(1.85 if p.get('night',False) else 1.95)
    channel=np.array([14.,11.,8.],np.float32)
    far=np.asarray(Image.fromarray(distant.astype('float32')).resize((w,h),Image.Resampling.BILINEAR))*mask
    pixels=old.astype('float32')+(shaped*mask*gain)[:,:,None]*channel
    p0=tint(p['soil'],p['haze'],.34 if p.get('night') else .70)
    a=far[:,:,None]*(.58 if p.get('night') else .37)
    result=np.clip(pixels*(1-a)+np.asarray(p0,dtype='float32')[None,None,:]*a,0,255).astype('uint8')
    img.paste(Image.fromarray(result),(0,0))
