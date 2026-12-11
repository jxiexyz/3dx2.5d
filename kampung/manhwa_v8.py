"""Articulate the exact V8 source family on KitKampung's metric pose tracks."""
from functools import lru_cache
from math import atan2, cos, sin, radians
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import character_v3 as dynamics, facing, motion
from .manhwa_source import bind
from .manhwa_v8_vectors import draw_art, view, coverage, contours, lay

VERSION='manhwa_v8'
# Exact source-coordinate hinge/plane measurements from compared contour
# drawings. A path is not labeled as anatomy by the input files.
KEYS={
 'rana_front':dict(px=66.,floor=438.,face=(65,45),neck=78,shoulder=111,knee=307,side=False,
     torso=(66,67,102,185),arms=((27,15,17),(104,119,116)),limbs=(110,170,224),legs=((47,41,38),(83,89,93)),rise=(197,305,405)),
 'rana_side':dict(px=38.,floor=438.,face=(49,45),neck=78,shoulder=111,knee=308,side=True,
     torso=(34,40,102,183),arms=((27,28,36),(27,28,36)),limbs=(111,174,223),legs=((37,36,34),(37,36,34)),rise=(197,305,405)),
 'rana_back':dict(px=66.,floor=439.,face=(66,43),neck=77,shoulder=112,knee=310,side=False,
     torso=(67,66,102,187),arms=((23,14,16),(108,118,115)),limbs=(110,173,225),legs=((49,44,40),(84,88,92)),rise=(198,308,405)),
 'ika_front':dict(px=61.,floor=416.,face=(61,50),neck=81,shoulder=104,knee=291,side=False,
     torso=(61,59,103,174),arms=((29,22,20),(94,105,104)),limbs=(106,171,217),legs=((44,43,40),(76,82,78)),rise=(188,288,391)),
 'ika_side':dict(px=66.,floor=416.,face=(76,46),neck=82,shoulder=105,knee=292,side=True,
     torso=(73,69,104,175),arms=((62,67,77),(62,67,77)),limbs=(106,170,218),legs=((70,67,61),(70,67,61)),rise=(188,290,391)),
 'ika_back':dict(px=61.,floor=416.,face=(61,50),neck=77,shoulder=104,knee=288,side=False,
     torso=(61,62,101,174),arms=((26,21,20),(97,105,104)),limbs=(104,171,217),legs=((42,42,39),(80,81,77)),rise=(188,287,390)),
}
AGE={'adult':1.,'teen':1.06,'older':.982}
BODY={'slender':.923,'balanced':1.,'broad':1.09,'soft':1.06}


def enabled(c):
    return c.get('illustration',{}).get('version')==VERSION


def family(angle):
    a=abs(facing.wrap(angle))
    return 'front' if a<=57. else 'side' if a<=123. else 'back'


def smooth(x):
    s=np.clip(x,0.,1.)
    return s*s*(3.-2.*s)


def combine(a,b,t):
    return a+(b-a)*t[...,None]


@lru_cache(maxsize=7)
def colors(value):
    return tuple(int(value[i:i+2],16) for i in (1,3,5))


def art_policy(design,layer):
    if layer=='skin':
        return design.get('illustration',{}).get('palette',{}).get('skin_base',design['skin'])
    return design.get('illustration',{}).get('palette',{}).get(layer)


def pixel(c,v):
    p=c.point(v)
    return np.asarray(p if p is not None else (0.,0.),float)


class Deformation:
    """Transform vector vertices, not a flat front drawing or color still."""
    def __init__(self,c,design,actor,t,world,live,neutral,clock,wind,contacts):
        self.c=c;self.actor=actor;self.design=design;self.m=live
        self.style=design['illustration'];self.name=self.style['model']
        self.neutral=neutral[0];self.center=np.asarray(neutral[1])
        self.theta=facing.wrap(live['body_angle'])
        self.key=family(self.theta);self.id=self.name+'_'+self.key
        self.a=KEYS[self.id]
        self.scale=neutral[2]*460./self.a['floor']
        self.sign=-1. if self.theta<0. and self.key=='side' else 1.
        self.j={k:pixel(c,live[k])-pixel(c,self.neutral[k]) for k in ('hip','chest','head')}
        self.legs=tuple(sorted((0,1),key=lambda i:pixel(c,self.neutral['feet'][i])[0]))
        self.arms=tuple(sorted((0,1),key=lambda i:pixel(c,self.neutral['shoulders'][i])[0]))
        if self.key=='side':
            neararm=min((0,1),key=lambda i:c.depth(live['shoulders'][i]))
            nearleg=min((0,1),key=lambda i:c.depth(live['knees'][i]))
            self.arms=(neararm,neararm)
            self.legs=(nearleg,nearleg)
        self.parts={}
        for k in ('hips','knees','feet','shoulders','elbows','hands'):
            self.parts[k]=[pixel(c,live[k][i])-pixel(c,self.neutral[k][i]) for i in (0,1)]
        self.down=[pixel(c,(p[0],live['heel_y'][i],p[2]))-
                   pixel(c,(q[0],self.neutral['heel_y'][i],q[2]))
             for i,(p,q) in enumerate(zip(live['feet'],self.neutral['feet']))]
        self.hair=dynamics.hair_response(world,actor,t,clock,live,c,wind,design)
        self.grips=[max((contacts or {}).get(i,(None,0.))[1],
                        float(('left_hand' if i==0 else 'right_hand') in design.get('_hand_mounts',()))) for i in (0,1)]
        # The front/rest art is exactly the supplied adult drawing by default;
        # proportions are editable in stamped, bounded actor design space.
        self.width=BODY[self.style.get('frame','balanced')]*float(design.get('build',1.))
        self.width=max(.72,min(1.27,self.width))
        self.head_size=self.style.get('head_size',1.)*AGE[design.get('portrait_age','adult')]

    def base(self,x,y):
        return self.center+np.column_stack(((x-self.a['px'])*self.sign,y-self.a['floor']))*self.scale

    def segment(self,x,y,low,high,x0,x1,p,q):
        """Controlled projected bent strips preserve the source cross section."""
        u=np.clip((y-low)/(high-low),0.,1.)
        dx=self.sign*(x1-x0)*self.scale;dy=(high-low)*self.scale
        length=max(.001,(dx*dx+dy*dy)**.5)
        twist=atan2(dy+q[1]-p[1],dx+q[0]-p[0])-atan2(dy,dx)
        local=(x-(x0+(x1-x0)*u))*self.scale*self.sign
        return combine(p,q,u)+np.column_stack((local*(cos(twist)-1.),local*sin(twist)))

    def chain(self,x,y,rows,centers,delta):
        c0,c1,c2=centers
        low,middle,high=rows
        p,q,r=delta
        a=self.segment(x,y,low,middle,c0,c1,p,q)
        b=self.segment(x,y,middle,high,c1,c2,q,r)
        return combine(a,b,smooth((y-middle+7.)/14.))

    def arm(self,x,y,part,j=None):
        j=self.arms[part] if j is None else j
        rows=self.a['limbs'];src=self.a['arms'][part]
        q=self.chain(x,y,rows,src,[self.parts[k][j] for k in ('shoulders','elbows','hands')])
        gain=self.grips[j]*smooth((y-rows[-1]+10.)/20.)
        if np.max(gain)>0.:
            wrist=pixel(self.c,self.m['hands'][j]);el=pixel(self.c,self.m['elbows'][j])
            d=wrist-el;d/=max(.001,np.linalg.norm(d))
            off=(x-src[-1])*self.scale*self.sign*.87
            reach=(y-rows[-1])*self.scale*.31
            fit=wrist+np.column_stack((d[1]*off+d[0]*reach,-d[0]*off+d[1]*reach))
            q=combine(q,fit-self.base(x,y),gain)
        return q

    def leg(self,x,y,part,j=None):
        j=self.legs[part] if j is None else j
        rows=self.a['rise'];src=self.a['legs'][part]
        ops=[self.parts[k][j] for k in ('hips','knees','feet')]
        out=self.chain(x,y,rows,src,ops)
        out=combine(self.j['hip'],out,smooth((y-rows[0]+21.)/38.))
        return combine(out,self.down[j],smooth((y-rows[-1]+6.)/13.))

    def angular(self,x,y):
        # Additional 3/4 contours are shaped from the matched source view:
        # e.g. the near cheek gains room while the far cheek/shoulder narrows.
        # This is a nonlinear art cage, not a billboard rotation.
        angle=abs(self.theta)
        factor=(angle if self.key=='front' else 180.-angle if self.key=='back' else abs(angle-90.))/58.
        q=float(smooth(factor));sgn=1. if self.theta>=0. else -1.
        weight=smooth((self.a['neck']+10.-y)/36.)
        off=x-self.a['px']
        if self.key=='side':
            x=x+off*.22*q
            x+=.061*off*q*np.exp(-((y-self.a['shoulder'])/36.)**2)
        else:
            near=smooth((sgn*off+11.)/22.)
            far=1.-near
            x=self.a['px']+off*(1.-q*(.116+.152*far))
            # Track the bridge/the shirt placket relative to the cheek and
            # shoulder planes instead of uniformly compressing the outline.
            inward=1.-smooth((abs(off)-7.)/42.)
            x+=sgn*q*(4.7+8.6*weight)*inward
            x-=sgn*q*.0008*(off**2)*(1.-weight)
            y=y+sgn*q*.034*off*weight
        return x,y

    def transform(self,xy,role,*,far=None,portrait=False):
        x,y=xy[:,0].astype(float),xy[:,1].astype(float)
        art=self.a;head_x,head_y=art['face'];nx=art['neck']
        if portrait:
            # Place the separately supplied detailed bust using a face
            # landmark pair, not approximate generic eyes over a full-body head.
            if self.name=='rana':x=(x-201.)*.221+head_x;y=(y-194.)*.221+45.2
            else:x=(x-205.)*.216+head_x;y=(y-178.)*.216+48.1
        if far is not None:
            q=(self.leg(x,y,0,far[1]) if far[0]=='leg' else self.arm(x,y,0,far[1]))
            return self.base(x,y)+q
        torso=self.segment(x,y,art['torso'][2],art['torso'][3],art['torso'][0],art['torso'][1],self.j['chest'],self.j['hip'])
        start,mid,end=art['limbs']; y_leg=art['rise'][0]
        # The sleeves join the torso as authored. Each knee, ankle and wrist
        # follows its own chain with tapered weights at the switch boundaries.
        half=smooth((x-art['px']+4.)/8.)
        legs=combine(self.leg(x,y,0),self.leg(x,y,1),half)
        v=combine(torso,legs,smooth((y-y_leg+20.)/41.))
        arms=combine(self.arm(x,y,0),self.arm(x,y,1),half)
        if art['side']:
            midline=art['arms'][0][1]
            limit=14. if self.name=='rana' else 12.5
            arm=np.clip((limit+4.-abs(x-midline)) / 8.,0.,1.)
            arm*=smooth((y-start+17.)/30.)
        else:
            sleeve=np.interp(y,[start-16.,mid-20.,mid+9.,end],[31.,38.,35.,36.])
            arm=smooth((abs(x-art['px'])-sleeve+7.)/13.)
            arm*=smooth((y-start+12.)/25.)
        arm*=1.-smooth((y-end-15.)/24.)
        v=combine(v,arms,arm)
        cap=1.-smooth((y-nx+5.)/19.)
        v=combine(v,self.j['head'],cap)
        # Three independently damped strands: only the outer/body-long locks
        # move appreciably. The eye/neck/skin contours keep their anchors.
        if self.name=='ika' and self.design.get('hair')=='long':
            side=(1.-smooth((18.-abs(x-head_x))/9.))
            bottom=smooth((y-52.)/100.)*(1.-smooth((y-158.)/33.))
            if role in ('ink','gray','paper'):
                y+=(self.style.get('loose_length',1.)-1.)*(y-52.)*bottom*side
            if self.key=='back':side=np.maximum(side,.83)
            if self.key=='side':side*=1.-smooth((x-head_x+7.)/16.)
            if role in ('skin-color','shirt-color','sclera') or 'eye_' in role or 'brow' in role or 'mouth' in role:
                bottom*=0.
            shift=np.array(self.hair[0]),np.array(self.hair[1])
            f=combine(shift[0],shift[1],smooth((x-head_x+20.)/40.))
            if self.key=='back':f=combine(f,np.asarray(self.hair[2]),np.full(len(x),.67))
            v[:,0]+=f[:,0]*self.scale*bottom*side*.78
            v[:,1]-=f[:,1]*self.scale*bottom*side*.66
        # Small width and face identity changes are authored once in the
        # profile. Exact reference profiles keep these at neutral 1.0.
        face_width={'oval':1.,'round':1.048,'tapered':.958,'square':1.022}[self.design.get('face_shape','oval')]
        k=1.+(self.width-1.)*(1.-cap)
        sleeve=self.style.get('sleeve_volume',1.)
        x+=np.sign(x-art['px'])*(sleeve-1.)*10.*arm*(1.-smooth((y-mid+3.)/26.))
        hem=self.style.get('trouser_width',1.)
        if abs(hem-1.)>1.e-6:
            center_left=np.interp(y,art['rise'],art['legs'][0])
            center_right=np.interp(y,art['rise'],art['legs'][1])
            center=center_left+(center_right-center_left)*half
            x+=(hem-1.)*(x-center)*smooth((y-y_leg+7.)/28.)*(1.-smooth((y-art['rise'][-1]+4.)/9.))*(1.-arm)
        x=art['px']+(x-art['px'])*k
        x+=(x-head_x)*cap*(self.head_size*face_width-1.)
        y+=(y-head_y)*cap*(self.head_size-1.)
        x,y=self.angular(x,y)
        x+=cap*facing.wrap(self.m['head_angle']-self.m['body_angle'])*.088*self.sign
        # Bounded cloth follow-through on the torso cloth, not on hand/heel anchors.
        if role in ('shirt-color','ink','gray'):
            t=self.m.get('art_time',0.)
            drive=self.m.get('liveness',0.)
            fold=smooth((y-132.)/37.)*(1.-smooth((y-y_leg+3.)/16.))*(1.-arm)
            x+=.96*drive*np.sin(7.*t+(.057*y))*fold
        return self.base(x,y)+v


def tile_coords(tile, xy):
    return (xy-np.array((tile.left,tile.top)))*tile.upscale


def palette(design,name):
    source=view(name+'_front')[0]['gradients']
    markers=design['illustration'].get('palette',{})
    result=dict(markers)
    # Frame-authorable V8 palette is independent from the scene preset.
    for key,field in (('skin','skin'),('shirt','shirt')):
        light,shadow=source[key][-2:]
        result.setdefault(key+'_base',light)
        if (anchor:=result[key+'_base'])!=light and key+'_shadow' not in result:
            q,r,z=map(np.asarray,map(colors,(anchor,light,shadow)))
            rgb=np.clip(q+(z-r)*np.minimum(1.,q/np.maximum(1.,r))*.85,0,255).astype(int)
            result[key+'_shadow']='#'+''.join(f'{v:02x}' for v in rgb)
    return result


def normalized_portrait(c, design, amount, render_time, expression=None):
    """Independent speech/eye fittings; original eye and lip ink are moved."""
    lx,rx,ey=(156.,247.,189.) if c=='rana' else (162.,252.,176.)
    mx,my=(209.,256.) if c=='rana' else (206.,236.)
    lid,brow,val,gaze=expression or (0.,0.,0.,0.)
    blinkphase=(render_time+.073*design.get('blink_offset',0))%4.17
    blink=1.-float(smooth(1.-abs(blinkphase-.15)/.096))
    openness=max(.045,min(1.34,blink*(1.+.43*lid)))
    opening,wide,roundness,jaw=amount or (0.,0.,0.,0.)
    def f(xy,role):
        x,y=xy[:,0].astype(float),xy[:,1].astype(float)
        if role=='sclera' or 'eye_' in role:
            eye=np.where(x<(lx+rx)/2,lx,rx)
            width=.99+.08*abs(lid)
            y=ey+(y-ey)*openness
            change=0. if role=='sclera' or not role.endswith('-ink') else gaze*4.1*np.exp(-((x-eye)/6.4)**2)
            x=eye+(x-eye)*width+change
        elif 'brow' in role:
            y-=brow*4.0
        elif role.startswith('mouth-'):
            x=mx+(x-mx)*(1.+.22*wide-.33*roundness)
            y+=(np.clip((y-my+3.)/7.,0.,1.)*opening*(10.+6.*jaw)
                +val*3.7*np.clip(abs(x-mx)/23.,0.,1.))
        return np.column_stack((x,y))
    return f,(lx,rx,ey,mx,my),openness,opening


def detail_matte(base,size,tf):
    # The attached close drawings are transparent artwork on white paper.
    # Reconstruct the opaque character fill from the closed outer contour.
    # Highlights stay white, not see-through against dark scenery.
    q=np.zeros((size[1],size[0]),np.uint8)
    for role,fill,a,xy,sizes in view(base)[1]:
        if role not in ('shirt-color','skin-color','ink'):continue
        q=np.maximum(q,np.asarray(coverage(tf(xy,role),sizes,size)))
    data=view(base)[0]
    if data.get('paper_matte'):
        pts,split=contours(data['paper_matte'])
        mask=coverage(tf(pts,'paper'),split,size)
        q=np.maximum(q,np.asarray(mask))
    mask=Image.fromarray(q)
    dilate=mask.filter(ImageFilter.MaxFilter(3))
    crop=dilate.getbbox()
    if crop is None:return mask
    a,b,c,d=crop
    rich=Image.new('L',(c-a+4,d-b+4),0)
    rich.paste(dilate.crop(crop),(2,2))
    ImageDraw.floodfill(rich,(0,0),127)
    out=Image.new('L',size,0)
    out.paste(rich.crop((2,2,c-a+2,d-b+2)).point(lambda n:0 if n==127 else 255),(a,b))
    return out


def face_detail(tile,w,rest_art,pose,design,mouth,skin_clip=None):
    angle=abs(facing.wrap(pose['head_angle']))
    pixel_height=w.scale*83.
    if skin_clip is None or w.key!='front' or angle>20. or pixel_height<144.:
        return
    id=w.name+'_detail'
    field,marks,eye,opening=normalized_portrait(w.name,design,mouth,pose.get('art_time',0.),pose.get('perception'))
    def tf(xy,role):
        return tile_coords(tile,w.transform(field(xy,role),role,portrait=True))
    out=Image.new('RGBA',tile.layer.size)
    matte=detail_matte(id,out.size,tf)
    lay(out,matte,'#fff8f3',np.zeros((1,2)))
    # The actual lip feature paths follow the phoneme. A compact cubic inner
    # aperture is added only when the authored speech opens the visible lips.
    def features(role,mask,fill):
        if 'eye_' in role and colors(fill)==(16,16,17) and 'eyes' in rest_art:
            return mask,[(mask,rest_art['eyes'])]
        if role=='sclera' and eye<.10:return mask.point(lambda _:0),[]
        return mask,[]
    draw_art(out,id,tf,rest_art,special=features)
    if opening>.06:
        _,_,_,mx,my=marks
        k=min(1.,opening)
        verts=np.array(((mx-12*k,my+.2),(mx-7*k,my+1.2),(mx+7*k,my+1.1),(mx+11*k,my),
                        (mx+5*k,my+1.+9*k),(mx-5*k,my+1.+8.9*k)))
        poly=[tuple(q) for q in tf(verts,'mouth-aperture')]
        ImageDraw.Draw(out).polygon(poly,fill='#39292d')
    # Limit the source close crop to head/neck; the animation remains
    # anchored to the source body and the same three-dimensional rig.
    t0=w.base(np.array([w.a['px']]),np.array([w.a['neck']+1.]))[0]+w.j['head']
    cut=(t0[1]-tile.top)*tile.upscale
    # Replace coverage, not just skin pixels. Copying a second eye or jaw
    # atop the former head leaves a double outline and stray ink.
    sw=max(9.,w.scale*tile.upscale*9.)
    band=(1.-smooth((np.arange(out.height)-cut+sw*.53)/sw))[:,None]
    amp=float(smooth((pixel_height-144.)/18.))*float(smooth((20.-angle)/6.))
    if amp<.01:return
    transformed=np.asarray(out,dtype=np.float32)/255.
    body=np.asarray(tile.layer,dtype=np.float32)/255.
    gate=band*amp
    qa=transformed[:,:,3]*gate
    qb=body[:,:,3]*(1.-gate)
    A=qa+qb
    rgb=(transformed[:,:,:3]*qa[:,:,None]+body[:,:,:3]*qb[:,:,None])/np.maximum(.00001,A[:,:,None])
    light=np.uint8(np.clip(np.dstack((rgb,A)),0.,1.)*255+.5)
    tile.layer=Image.fromarray(light,'RGBA')
    tile.draw=ImageDraw.Draw(tile.layer)


def draw_reference(tile,world,design,actor,t,c,m,mouth,keep,*,elapsed=None,wind=None,contacts=None):
    source=bind(world,design,actor,t,c,m)
    if source is None:return
    paint=Deformation(c,design,actor,t,world,m,source,t if elapsed is None else elapsed,
                      world.data.get('wind',0.) if wind is None else wind,contacts)
    colorset=palette(design,paint.name)
    x=paint.a['px']; ankle_y=paint.a['rise'][-1]
    def tf(xy,role):
        q=paint.transform(xy,role)
        return tile_coords(tile,q)
    def special(role,mask,fill):
        if role!='ink' or not {'hair','pants','shoe'}&colorset.keys():
            return mask,[]
        fn=np.zeros((mask.size[1],mask.size[0]),np.uint8)
        observed=[]
        y1=(paint.center[1]+(paint.a['neck']-paint.a['floor'])*paint.scale+paint.j['head'][1]-tile.top)*tile.upscale
        y2=(pixel(c,m['hip'])[1]-tile.top)*tile.upscale
        y3=(paint.center[1]+(ankle_y-paint.a['floor'])*paint.scale-tile.top)*tile.upscale
        for key,a,b in (('hair',0,y1),('pants',y2,y3),('shoe',y3,mask.height)):
            color=colorset.get(key)
            if not color:continue
            fn[:]=0
            k,l=max(0,round(a)),min(mask.height,round(b))
            if k>=l:continue
            fn[k:l]=255
            touched=ImageChops.multiply(mask,Image.fromarray(fn))
            observed.append((touched,color))
            mask=ImageChops.subtract(mask,touched)
        return mask,observed
    deep = m.get('action') in {'run','crouch_down','crouch_up','crouched','seated','bed_sit',
                                 'sit_down','stand_up','sleep','lie_down','wake','get_up'}
    if deep:
        Pieces(paint,tile,design).draw(keep)
    else:
        masks=draw_art(tile.layer,paint.id,tf,colorset,special=special)
        face_detail(tile,paint,colorset,m,design,mouth,masks.get('skin-color'))
        m['_v8']=True
        keep([m['hip']],0.)
    # Episode-local accessories and true gear attachments remain authored.
    if design.get('_carry_mounts'):
        from . import wardrobe
        from .character_art import add,delta,normalized,perp
        from .style import colour
        hip,chest=c.point(m['hip']),c.point(m['chest'])
        axis=normalized(delta(chest,hip));rx=perp(axis);scale=paint.scale*paint.a['floor']
        def along(q,b,y):return add(add(q,rx,b*scale),axis,y*scale)
        wardrobe.straps(tile,design['_carry_mounts'],colour,caster_ink(),along,hip,chest,m['view'],scale,max(.4,scale*.0032))
    if design.get('parts'):
        from .composition import paint_actor_parts
        from .style import colour
        g={'head':m['head'],'torso':m['chest'],'hip':m['hip']}
        near,far=sorted((0,1),key=lambda q:c.depth(m['hands'][q]))
        g.update(near_hand=m['hands'][near],far_hand=m['hands'][far])
        anchors={k:tile.xy(c.point(q)) for k,q in g.items() if c.point(q) is not None}
        for part in design['parts']:
            paint_actor_parts(tile.draw,{'parts':[part]},m['view'],anchors,paint.scale*paint.a['floor']*tile.upscale,colour)
            keep([g[part['anchor']]],.056*m['height'])
    elif design.get('_carry_mounts'):keep([m['head'],m['chest'],m['hip']],.041*m['height'])


def caster_ink():return (16,16,17)


class Pieces:
    """Overlapping vector cuts. The static reference is never redrawn with primitives."""
    def __init__(self,paint,tile,design):
        self.w=paint;self.tile=tile;self.width=view(paint.id)[0]['width']
        self.colors=palette(design,paint.name)

    def warp_chain(self,xy,rows,centres,positions):
        sx=xy[:,0];sy=xy[:,1];w=self.w
        def part(i):
            (p,q), (lo,hi) = positions[i:i+2], rows[i:i+2]
            (x0,x1)=centres[i:i+2]
            u=(sy-lo)/(hi-lo)
            basis=q-p
            forward=basis/max(1.,np.linalg.norm(basis))
            ref=np.array([w.sign*(x1-x0),hi-lo],float)
            ref/=max(1.,np.linalg.norm(ref))
            width=(sx-(x0+(x1-x0)*u))*w.scale*w.sign
            offset=np.column_stack((width*forward[1],-width*forward[0]))
            return combine(p,q,u)+offset
        a=part(0);b=part(1)
        return combine(a,b,smooth((sy-rows[1]+7.)/14.))

    def pose_limb(self,xy,part,j,leg):
        w=self.w
        rows,cols=(w.a['rise'],w.a['legs'][part]) if leg else (w.a['limbs'],w.a['arms'][part])
        fields=('hips','knees','feet') if leg else ('shoulders','elbows','hands')
        neutral=w.base(np.asarray(cols),np.asarray(rows))
        dest=[q+w.parts[k][j] for k,q in zip(fields,neutral)]
        px=self.warp_chain(xy,rows,cols,dest)
        if not leg and w.grips[j]>.08:
            u=smooth((xy[:,1]-rows[-1]+8.)/16.)*w.grips[j]
            wrist=pixel(w.c,w.m['hands'][j]);el=pixel(w.c,w.m['elbows'][j]);v=wrist-el
            v=v/max(1.,np.linalg.norm(v))
            lateral=(xy[:,0]-cols[-1])*w.scale*w.sign
            along=(xy[:,1]-rows[-1])*w.scale*.43
            goal=wrist+np.column_stack((v[1]*lateral*.82+v[0]*along,-v[0]*lateral*.82+v[1]*along))
            px=combine(px,goal,u)
        return px

    def shoe(self,xy,j,part):
        w=self.w
        x=w.a['legs'][part][-1];cut=w.a['rise'][-1]
        at=w.base(np.array([x]),np.array([cut]))[0]
        pos=at+w.parts['feet'][j]
        fore=xy[:,1]
        # Use the modeled supporting heel and ankle together. Do not rubberize
        # the entire original sole as the calf bends.
        delta=w.down[j]-w.parts['feet'][j]
        u=smooth((fore-cut+5.)/14.)
        shape=w.base(xy[:,0],xy[:,1])-at
        return shape+pos+u[:,None]*delta

    def put(self,bounds,tf,coef=1.,*,sleeve=False):
        w=self.w
        def transform(xy,role):
            return tile_coords(self.tile,tf(xy,role))
        tmp=self.tile.layer if coef==1. else Image.new('RGBA',self.tile.layer.size)
        edge=2*max(1,min(6,round(w.scale*self.tile.upscale*1.24)))+1
        draw_art(tmp,w.id,transform,self.colors,bounds=tuple(map(float,bounds)),
                 material_edge=edge if sleeve else 0)
        if coef!=1.:
            ch=np.asarray(tmp).copy()
            ch[:,:,:3]=np.uint8(ch[:,:,:3]*coef)
            self.tile.layer.alpha_composite(Image.fromarray(ch,'RGBA'))

    def draw(self,keep):
        w=self.w;art=w.a;m=w.m;c=w.c
        width=self.width
        p=art['px'];neck=art['neck'];y0=art['limbs'][0];hip=art['rise'][0];ankle=art['rise'][-1]
        # Move a physical layer, then paint in far-to-near order. Fore-/hind
        # limbs are distinguishable by world depth and use their own wrists.
        ordered=sorted((0,1),key=lambda j:c.depth(m['knees'][j]),reverse=True)
        for j in ordered:
            sx=0 if w.key=='side' or j==w.legs[0] else p-.7
            ex=width if w.key=='side' or j==w.legs[1] else p+.7
            i=0 if j==w.legs[0] else 1
            value=.86 if w.key=='side' and j!=w.legs[0] else 1.
            self.put((sx,hip-10.,ex,ankle+4.),lambda v,r:self.pose_limb(v,i,j,True),value)
            self.put((sx,ankle-5.,ex,art['floor']+1.),lambda v,r:self.shoe(v,j,i),value)
            keep([m[k][j] for k in ('hips','knees','feet')],.024*m['height'])
        def arm_bounds(j):
            i=0 if j==w.arms[0] else 1
            if w.key=='side':
                center=art['arms'][0][1]
                return (center-16,y0-11,center+21,art['limbs'][-1]+26),i
            if i==0:return (0.,y0-9,p-29,art['limbs'][-1]+27),i
            return (p+29,y0-9,width,art['limbs'][-1]+27),i
        arms=sorted((0,1),key=lambda j:c.depth(m['elbows'][j]),reverse=True)
        def arm(j):
            bounds,i=arm_bounds(j)
            if w.name=='ika' and w.key!='side' and m['action'] in ('crouched','crouch_down','crouch_up'):
                # The longitudinal locks already cover the upper shoulder.
                # Do not duplicate those black source curves onto a swinging sleeve.
                bounds=(bounds[0],max(bounds[1],y0+16.),bounds[2],bounds[3])
            self.put(bounds,lambda v,r:self.pose_limb(v,i,j,False),.92 if j==arms[0] else 1.,sleeve=True)
            keep([m[k][j] for k in ('shoulders','elbows','hands')],.027*m['height'])
        arm(arms[0])
        def trunk(v,role):
            u,y=v[:,0],v[:,1]
            # Continue the base source hair into a live head or shoulders,
            # neck over chest, lower coat over belt. No duplicate arms here.
            b=w.segment(u,y,art['torso'][2],art['torso'][3],art['torso'][0],art['torso'][1],w.j['chest'],w.j['hip'])
            a=1.-smooth((y-neck+3.)/18.)
            b=combine(b,w.j['head'],a)
            if w.name=='ika':
                # Same causal world-clock force as the standing source, while
                # the cut follows the actor crown and is clamped while lying.
                f=combine(np.asarray(w.hair[0]),np.asarray(w.hair[1]),smooth((u-p+16.)/32.))
                gain=smooth((y-48.)/113.)*(1.-smooth((y-143.)/22.))
                if w.key=='side':gain*=1.-smooth((u-art['face'][0]+4.)/14.)
                elif w.key=='front':gain*=smooth((abs(u-p)-16.)/28.)
                if role in ('ink','gray','paper'):
                    b[:,0]+=f[:,0]*w.scale*gain
                    b[:,1]-=f[:,1]*w.scale*gain
            u,y=w.angular(u,y)
            return w.base(u,y)+b
        # The chest retains real original sleeve-shoulder overlap in the upper
        # panel; lower panel keeps only true central shirt, pelvis and cuffs.
        self.put((0.,0.,width,min(y0+13.,hip-24.)),trunk)
        if w.key=='side':lo,hi=(art['torso'][1]-17.,width-9.)
        else:lo,hi=(p-36.,p+36.)
        self.put((max(0.,lo),min(y0+9.,hip-24.),min(width,hi),hip+4.),trunk)
        keep([m['head'],m['chest'],m['hip']],.030*m['height'])
        arm(arms[1])
