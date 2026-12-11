"""Kampung Riso Simple v2: original path groups, live metric rig and contact."""
from math import atan2,cos,sin
from dataclasses import replace
from functools import lru_cache

import numpy as np
from PIL import ImageDraw

from . import character_v3 as dynamics, facing
from .manhwa_source import bind
from .manhwa_v8 import combine, pixel, smooth, tile_coords
from .kampung_riso_vectors import draw_piece, side_piece, view

VERSION='kampung_riso'
INK='#111112'
FLOOR=550.0
# Source chart joints. These are local ink geometry values, not world lengths.
MARKS={
    'arms': (124.,209.,296.),
    'legs': (283.,403.,506.),
}
SOURCE_COLORS={
    'rana':dict(skin_base='#FBE6DC',skin_shadow='#EBC6B8',shirt_base='#C9A07C',shirt_shadow='#A97F60'),
    'ika':dict(skin_base='#FDEDE6',skin_shadow='#EFCFC5',shirt_base='#86AEBB',shirt_shadow='#628B9A'),
}
FIXED={'paper':'#ffffff','accent':'#D2382C','accent_shadow':'#8E1F17'}


def enabled(design):
    return design.get('illustration',{}).get('version')==VERSION


def family(angle):
    a=abs(facing.wrap(angle))
    return 'front' if a<62. else 'side' if a<118. else 'back'


def center_of(facing_family):
    return 105. if facing_family=='side' else 100.


@lru_cache(maxsize=24)
def pieces(name,key):
    groups=view(name+'_'+key)
    result=[]
    for id,paths in groups:
        if id in ('feet','legs') and key!='side':
            result.extend((id+('-a' if i==0 else '-b'),side_piece(paths,i)) for i in (0,1))
        else:result.append((id,paths))
    return tuple(result)


class Rig:
    def __init__(self,world,design,actor,t,c,pose,clock,wind,contacts):
        self.c=c;self.pose=pose;self.illustration=design['illustration'];self.name=self.illustration['model']
        self.neutral,center,unit,_=bind(world,design,actor,t,c,pose)
        self.center=np.asarray(center);self.unit=unit*460./FLOOR
        self.body_angle=facing.wrap(pose['body_angle'])
        self.head_angle=facing.wrap(pose['head_angle'])
        self.key=family(self.body_angle)
        self.head_key=family(self.head_angle)
        self.x0=center_of(self.key)
        self.sign=-1. if self.body_angle<0. and self.key=='side' else 1.
        self.hs=-1. if self.head_angle<0. and self.head_key=='side' else 1.
        self.brow_shape=design.get('brow_shape','arched')
        self.j={k:pixel(c,pose[k])-pixel(c,self.neutral[k]) for k in ('hip','chest','head')}
        self.by_joint={k:[pixel(c,pose[k][i])-pixel(c,self.neutral[k][i]) for i in (0,1)]
                       for k in ('hips','knees','feet','shoulders','elbows','hands')}
        self.heel=[pixel(c,(p[0],pose['heel_y'][i],p[2]))-pixel(c,(q[0],self.neutral['heel_y'][i],q[2]))
                   for i,(p,q) in enumerate(zip(pose['feet'],self.neutral['feet']))]
        self.arms=tuple(sorted((0,1),key=lambda i:(-c.depth(self.neutral['elbows'][i]),i)))
        self.legs=tuple(sorted((0,1),key=lambda i:(-c.depth(self.neutral['knees'][i]),i)))
        self.t=t;self.mod=max(.72,min(1.27,float(design.get('build',1.0)) *
                        {'balanced':1.,'broad':1.07,'slender':.944,'soft':1.03}[self.illustration.get('frame','balanced')]))
        self.face_width={'oval':1.,'round':1.052,'tapered':.954,'square':1.035}[design.get('face_shape','oval')]
        self.head_width=self.illustration.get('head_size',1.)*{'teen':1.05,'adult':1.,'older':.988}[design.get('portrait_age','adult')]
        self.grips=[max((contacts or {}).get(i,(None,0.))[1],
                        float(('left_hand' if i==0 else 'right_hand') in design.get('_hand_mounts',()))) for i in (0,1)]
        self.hair=dynamics.hair_response(world,actor,t,clock,pose,c,wind,design) if self.name=='ika' else ((0.,0.),)*3
        self.palette=dict(self.illustration.get('palette',{}))
        for part,light,shadow in ((k,SOURCE_COLORS[self.name][k+'_base'],SOURCE_COLORS[self.name][k+'_shadow'])
                                  for k in ('skin','shirt')):
            custom=self.palette.get(part+'_base')
            if custom and part+'_shadow' not in self.palette:
                v=[max(0,min(255,int(custom[i:i+2],16)+int(shadow[i:i+2],16)-int(light[i:i+2],16))) for i in (1,3,5)]
                self.palette[part+'_shadow']='#'+''.join(f'{q:02x}' for q in v)
        self.far_limb_gain=.92

    def planar(self,values,angle,key,head=False):
        x,y=values.T
        q=abs(angle)
        az=q if key=='front' else 180.-q if key=='back' else abs(90.-q)
        u=az/62.
        p=center_of(key);s=-1. if angle<0. and key=='side' else 1.
        dx=(x-p)*s
        if key=='side':
            dx=dx*(1.+.22*float(smooth(u)))
        else:
            # Shape a bounded slanted plane at in-between angles, not a flipped
            # front in place. The opposite *profile* is explicitly mirrored.
            gaze=1. if angle>=0 else -1.
            far=smooth((-gaze*dx+3.)/17.)
            dx=dx*(1.-float(smooth(u))*(.16+.17*far))
            dx+=gaze*float(smooth(u))*(5.2 if head else 3.8)*(1.-smooth((abs(dx)-3.)/44.))
        return np.column_stack((dx,y-FLOOR))

    def base(self,src,head=False):
        angle,key=(self.head_angle,self.head_key) if head else (self.body_angle,self.key)
        xy=self.planar(src,angle,key,head)
        xy[:,0]*=(self.head_width*self.face_width if head else self.mod)
        if head:
            xy[:,1]+=(src[:,1]-79.)*(self.head_width-1.)
        return self.center+xy*self.unit

    def strip(self,x,y,rows,centres,delta):
        def span(i):
            lo,hi=rows[i:i+2]
            x0,x1=centres[i:i+2]
            u=np.clip((y-lo)/(hi-lo),-.20,1.28)
            a,b=delta[i:i+2]
            dx=(x1-x0)*self.unit*self.sign;dy=(hi-lo)*self.unit
            turn=atan2(dy+b[1]-a[1],dx+b[0]-a[0])-atan2(dy,dx)
            # Limit extreme compression around the physical hinges for
            # crossed arms or folded legs; the rig still owns the endpoints.
            gain=(x-(x0+(x1-x0)*u))*self.unit*self.sign*self.mod
            return combine(a,b,u)+np.column_stack((gain*(cos(turn)-1.),gain*sin(turn)))
        # Start/end are the authored rest joints; continuous around each seam.
        return combine(span(0),span(1),smooth((y-rows[1]+12.)/24.))

    def sole(self,g,k):
        """In a loaded/moving pose align the source sole to the real heel."""
        m=self.pose
        active=max(np.linalg.norm(self.j['hip']),np.linalg.norm(self.by_joint['knees'][k]),
                   np.linalg.norm(self.heel[k]))/(self.unit*51.)
        u=float(smooth((active-.065)/.73))
        point=m['feet'][k]
        heel=pixel(self.c,(point[0],m['heel_y'][k],point[2]))
        sx=99.5 if self.key=='side' else 100.+(-1. if g.endswith('-a') else 1.)*(17. if self.name=='rana' else 15.)
        neutral=self.base(np.array([[sx,551.25]]))[0]
        return (heel-neutral-self.heel[k])*u

    def point(self,g,src,idx=None,face_feature='',mouth=None):
        x=src[:,0];y=src[:,1]
        if g in ('head','hair-front','hair-back'):
            source=src.copy()
            if g=='head' and self.head_key!='back' and face_feature:
                opened,width,rounded,jaw=mouth or (0.,0.,0.,0.)
                lid,brow,expression,gaze=self.pose.get('perception',(0.,0.,0.,0.))
                if face_feature=='pupil':
                    cyc=(self.pose.get('art_time',0.)+.73)%4.41
                    blink=1.-.95*float(smooth(1.-abs(cyc-.16)/.095))
                    centre=70.8 if self.head_key=='side' else 70.6
                    source[:,0]+=gaze*.95
                    source[:,1]=centre+(y-centre)*np.clip(blink*(1+.30*lid),.08,1.28)
                elif face_feature=='lid':source[:,1]-=.85*lid
                elif face_feature=='brow':
                    source[:,1]-=3.1*brow
                    if self.brow_shape=='straight':
                        source[:,1]+=np.maximum(0.,58.-y)*.48
                elif face_feature=='mouth':
                    mx=121.5 if self.head_key=='side' else 100.
                    source[:,0]=mx+(x-mx)*(1+.42*width-.33*rounded)
                    source[:,1]+=np.clip(abs(x-mx)/4.,0.,1.)*expression*1.3+opened*.8
            p=self.base(source,True)+self.j['head']
            if g.startswith('hair-') or (g=='head' and self.head_key=='back'):
                if self.name=='ika':
                    weight=smooth((y-55.)/139.)
                    pull=combine(np.asarray(self.hair[0]),np.asarray(self.hair[1]),smooth((x-70.)/60.))
                    if self.head_key=='back':
                        pull=combine(pull,np.asarray(self.hair[2]),np.full(len(source),.55))
                    weight*=min(1.,self.illustration.get('loose_length',1.))
                    p+=weight[:,None]*np.clip(pull,-13.,13.)*np.array([.54,-.3])*self.unit
                    p[:,1]+=(self.illustration.get('loose_length',1.)-1.)*weight*74.*self.unit
                    # The long locks end on/behind shoulders rather than
                    # turning into a cape that stays rigid with the face.
                    v=smooth((y-96.)/128.)
                    p+=v[:,None]*(self.j['chest']-self.j['head'])
            return p
        p=self.base(src)
        if g.startswith('feet'):
            k=idx
            # Place the complete thong and sole together at heel/contact.
            # For an airborne foot use a small tilt derived from the ankle,
            # not a rotating or translating ground-locked sandal.
            q=self.by_joint['feet'][k];r=self.heel[k]
            return p+combine(q,r,smooth((y-505.)/38.))+self.sole(g,k)
        if g.startswith('legs'):
            m=(105.,103.,104.) if self.key=='side' else tuple(100. + (-1. if g.endswith('-a') else 1.)*v for v in (14.,14.,14.))
            z=self.strip(x,y,MARKS['legs'],m,[self.by_joint[k][idx] for k in ('hips','knees','feet')])
            xw=(self.illustration.get('trouser_width',1.)-1.)*(x-m[1])*self.unit
            p[:,0]+=xw
            return p+combine(self.j['hip'],z,smooth((y-272.)/33.))+smooth((y-464.)/42.)[:,None]*self.sole(g,idx)
        if g.startswith('arm'):
            if self.key=='side':m=(104.,108.,109.)
            else:
                s=-1. if (g=='arm-l')==(self.key=='back') else 1.
                sh=36. if self.name=='rana' else 30.
                m=tuple(100.+s*(sh+y) for y in (0.,8.,8.))
            z=self.strip(x,y,MARKS['arms'],m,[self.by_joint[k][idx] for k in ('shoulders','elbows','hands')])
            z=combine(self.j['chest'],z,smooth((y-116.)/38.))
            sleeve=self.illustration.get('sleeve_volume',1.)-1.
            p[:,0]+=(x-m[0])*self.unit*sleeve*(1.-smooth((y-178.)/80.))
            gain=self.grips[idx]*smooth((y-278.)/35.)
            if np.any(gain>.001):
                wrist=pixel(self.c,self.pose['hands'][idx]);el=pixel(self.c,self.pose['elbows'][idx])
                d=wrist-el;d/=max(.01,np.linalg.norm(d))
                r=np.column_stack((np.full(len(src),d[1]),np.full(len(src),-d[0])))
                fit=wrist+(x-m[-1])[:,None]*r*self.unit*self.sign*.78+(y-302.)[:,None]*d*self.unit*.49
                return combine(p+z,fit,gain)
            return p+z
        if g=='neck':
            w=1.-smooth((y-98.)/34.)
            return p+combine(self.j['chest'],self.j['head'],w)
        # Collar, belt, buttons and plaid stay on their authored plane and
        # share the same live transform. They are not fixed screen decals.
        return p+combine(self.j['chest'],self.j['hip'],smooth((y-137.)/144.))

    def style(self,group,shade=1.,flip_right=False):
        colors=SOURCE_COLORS[self.name]
        def color(op,entry):
            if entry=='none' or (flip_right and op.feature=='plaster'):return 'none'
            choice=next((k for k,v in colors.items() if v==entry),None)
            if entry==INK and op.fill==INK:
                if op.feature=='pupil':choice='eyes'
                elif group.startswith('hair') or (group=='head' and self.head_key=='back'):choice='hair'
                elif group.startswith('legs'):choice='pants'
            elif entry==FIXED['accent'] and group.startswith('feet'):choice='shoe'
            v=self.palette.get(choice,entry)
            if shade==1. or v=='none':return v
            q=(round(int(v[i:i+2],16)*shade) for i in (1,3,5))
            return '#'+''.join(f'{a:02x}' for a in q)
        return color


def draw_reference(tile,world,design,actor,t,c,pose,mouth,keep,*,elapsed=None,wind=None,contacts=None,rig_type=Rig):
    warp=rig_type(world,design,actor,t,c,pose,t if elapsed is None else elapsed,
             world.data.get('wind',0.) if wind is None else wind,contacts)
    source=dict(pieces(warp.name,warp.key));head=dict(pieces(warp.name,warp.head_key))
    h=pose['height'];limb=lambda kind,i:[pose[k][i] for k in kind]
    def support(k):
        x,_,z=pose['feet'][k]
        return [(x,pose['heel_y'][k],z)]
    detail=float(smooth((warp.unit*104.-140.)/66.)) if warp.head_key=='front' else 0.
    close=dict(pieces(warp.name,'detail')) if detail else {}
    def use(g,ops=None,index=None,nodes=None,shade=1.,right=True):
        if ops is None:ops=source.get(g,())
        if not ops:return
        if g in ('head','hair-front','hair-back') and g in close:
            # The supplied detail bust uses the same splines with lighter
            # ink and a smaller colour displacement. Interpolate finish only.
            if len(ops)==len(close[g]):
                ops=tuple(replace(a,width=a.width+(b.width-a.width)*detail,
                                  offset=tuple(q+(r-q)*detail for q,r in zip(a.offset,b.offset)))
                          for a,b in zip(ops,close[g]))
        fit=lambda op,xy:tile_coords(tile,warp.point(g,xy,index,op.feature,mouth))
        draw_piece(tile.layer,ops,fit,warp.style(g,shade,not right),warp.unit*tile.upscale)
        if g=='head' and warp.head_key!='back' and mouth and mouth[0]>.065:
            mx=121.5 if warp.head_key=='side' else 100.
            my=89.4 if warp.head_key=='side' else 90.0
            opening,width,roundness,jaw=mouth
            rx=(2.5+width*1.9-roundness*.8)*min(1.,.52+opening)
            ry=(2.35+jaw*.95)*opening
            xy=np.array([(mx+rx*cos(a),my+.46+ry*sin(a)+ry*.65) for a in np.linspace(0,6.2831853,18,endpoint=False)])
            ImageDraw.Draw(tile.layer).polygon(list(map(tuple,tile_coords(tile,warp.point(g,xy)))),fill=INK)
        if nodes is not None:keep(nodes,.012*h)
    use('hair-back',head.get('hair-back',()),nodes=[pose['head'],pose['chest']])
    if warp.key=='side':
        # Side art depicts the camera-facing right limb at rest. Reuse its
        # contours as the left limb while in motion, without mirroring the X
        # plaster onto that hand. A hidden rest limb does not double the ink.
        for k in warp.legs:
            if k==warp.legs[0] and max(np.linalg.norm(warp.heel[k]-warp.heel[warp.legs[1]]),
                    np.linalg.norm(warp.by_joint['knees'][k]-warp.by_joint['knees'][warp.legs[1]]))<.67:continue
            shade=warp.far_limb_gain if k==warp.legs[0] else 1.
            use('legs',index=k,nodes=limb(('hips','knees','feet'),k),shade=shade)
            use('feet',index=k,nodes=support(k),shade=shade)
        k=warp.arms[0]
        if np.linalg.norm(warp.by_joint['hands'][k]-warp.by_joint['hands'][warp.arms[1]])>.67:
            use('arm',index=k,nodes=limb(('shoulders','elbows','hands'),k),shade=.86,right=k==1)
    else:
        for g in ('legs-a','legs-b','feet-a','feet-b'):
            select=(g.endswith('-a'))==(warp.key=='back')
            k=0 if select else 1
            use(g,index=k,nodes=limb(('hips','knees','feet'),k) if g.startswith('legs') else support(k))
    for g in ('sarung-back','neck','torso','belt','sarung'):
        nodes={'neck':[pose['head'],pose['chest']],'belt':[pose['hip']]}.get(g,[pose['chest'],pose['hip']])
        use(g,nodes=nodes)
    if warp.key=='side':
        k=warp.arms[1]
        use('arm',index=k,nodes=limb(('shoulders','elbows','hands'),k),right=k==1)
    else:
        for g in source:
            if not g.startswith('arm'):continue
            k=0 if g=='arm-l' else 1
            use(g,index=k,nodes=limb(('shoulders','elbows','hands'),k))
    use('head',head.get('head',()),nodes=[pose['head']])
    use('hair-front',head.get('hair-front',()),nodes=[pose['head'],pose['chest']])
    from . import wardrobe
    from .character_art import add,delta,normalized,perp
    from .composition import paint_actor_parts
    from .style import colour
    scale=warp.unit*FLOOR
    if design.get('_carry_mounts'):
        hip,chest=c.point(pose['hip']),c.point(pose['chest'])
        axis=normalized(delta(chest,hip));rx=perp(axis)
        def along(q,b,y):return add(add(q,rx,b*scale),axis,y*scale)
        wardrobe.straps(tile,design['_carry_mounts'],colour,(17,17,18),along,hip,chest,pose['view'],scale,max(.4,scale*.0032))
        keep([pose['head'],pose['chest'],pose['hip']],.036*h)
    if design.get('parts'):
        g={'head':pose['head'],'torso':pose['chest'],'hip':pose['hip']}
        near,far=sorted((0,1),key=lambda q:c.depth(pose['hands'][q]))
        g.update(near_hand=pose['hands'][near],far_hand=pose['hands'][far])
        anchors={k:tile.xy(c.point(q)) for k,q in g.items() if c.point(q) is not None}
        for part in design['parts']:
            paint_actor_parts(tile.draw,{'parts':[part]},pose['view'],anchors,scale*tile.upscale,colour)
            keep([g[part['anchor']]],.056*h)
    pose['_riso']=True
