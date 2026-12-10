"""Deterministic episode-time climate on metric worlds; no frame or camera RNG."""
from dataclasses import dataclass
import math
import random

import numpy as np
from PIL import Image,ImageDraw
from .style import tint
from .motion import clamp, sample

# (cloud amount, rain volume, directional wind)
PROFILES={
    'overcast':(.92,0.,0.),
    'rain':(.74,.78,.23),
    'wind':(.13,0.,1.),
    'lightning':(.65,0.,.24),
    'storm':(.98,1.,.93),
}

@dataclass(frozen=True)
class Conditions:
    cloud:float
    rain:float
    wind:float
    flash:float
    strike:object

def validate(w):
    s=w.get('weather')
    if not s:return
    title=w['id']+'.weather'
    k=s['profile']; events=s.get('lightning',())
    if bool(events)!=(k in ('lightning','storm')):
        raise ValueError(f'{title}: only lightning or storm needs a nonempty lightning schedule')
    if PROFILES[k][1] and 'bounds' not in s:
        raise ValueError(f'{title}: rain and storm require bounded x/z emitter space')
    if 'bounds' in s:
        (a,b),(x,z)=s['bounds']
        if not (2<=x-a<=72 and 2<=z-b<=72):
            raise ValueError(f'{title}: order bounds as lower/upper x/z with each side 2–72 m')
        if max(abs(a),abs(x),abs(b),abs(z))>w.get('extent',75.):
            raise ValueError(f'{title}: keep the rain volume within the world extent')
    times=[x['t'] for x in s.get('keys',())]
    if times and (times[0]!=0 or any(y<=x for x,y in zip(times,times[1:]))):
        raise ValueError(f'{title}: strength keys start at 0 and must increase')
    for a,b in zip(events,events[1:]):
        if b['t']-a['t']<4:
            raise ValueError(f'{title}: keep lightning strikes at least 4 s apart; no strobe')

class Climate:
    def __init__(self,world):
        validate(world.data)
        self.cfg=world.data['weather']
        self.bounds=self.cfg.get('bounds')
        self.src=PROFILES[self.cfg['profile']]
        self.key=self.cfg.get('keys',[])
        angle=math.radians(self.cfg.get('direction',90.))
        self.dir=math.sin(angle),math.cos(angle)
        self.seed=self.cfg.get('seed',161)
        rng=random.Random(self.seed)
        self.phase=rng.uniform(0,math.tau)
        self.shelters=[]
        for d in world.decks:
            self.shelters.append((d.x,d.z,math.cos(d.yaw),math.sin(d.yaw),
                                  d.hw+.18,d.edge-.16,d.hd+.16,d.floor+d.height+.42))
        for o in world.data.get('objects',()):
            if o['kind']!='house':continue
            x,z=o['at']; a,b,h=o.get('dimensions',[3.5,2.6,2.45])
            self.shelters.append((x,z,1.,0.,a*.50+.1,-b*.50-.10,b*.50+.10,h+o.get('rise',.15)))
        self.rain_sources=()
        if self.src[1]>0:
            (a,b),(x,z)=self.bounds
            n=min(1650,max(260,round((x-a)*(z-b)*3.6)))
            self.rain_sources=tuple((rng.random(),rng.random(),rng.random(),rng.uniform(6.9,10.2),
                                     rng.uniform(.04,.079),rng.random()) for _ in range(n))
        self.events=[]
        for e in self.cfg.get('lightning',()):
            q=dict(e)
            # Event seed and anchor create the same distant zigzag in reverse views.
            r=random.Random(self.seed+round(e['t']*10000))
            x,z=e['at'];h=e.get('height',17.)
            q['chain']=tuple((x+r.uniform(-1.7,1.7)*(.82 if i%2 else 1.),h*(.31+.69*i/9),z+r.uniform(-.8,.8))
                             for i in range(10))
            self.events.append(q)

    def conditions(self,t):
        v=self.cfg.get('strength',.77) if not self.key else sample(self.key,t,'strength')
        cloud,rain,wind=(x*v for x in self.src)
        flash=0.;focus=None
        for e in self.events:
            age=t-e['t']
            if 0<=age<.62:
                # One eased rise and decay, no micro-flicker or full white exposure.
                if age<.095:
                    a=age/.095; f=a*a*(3-2*a)
                else:
                    a=(age-.095)/(.62-.095); f=(1-a)**2.3
                flash=f*e.get('energy',.83)*v
                focus=(age,e)
                break
        return Conditions(cloud,rain,wind,flash,focus)

    def wind_field(self,t,at,strength=None):
        """Shared deterministic field. Returned x/z ratios bend above a fixed root."""
        force=self.conditions(t).wind if strength is None else strength
        x,z=at
        front=(t*.94-(x*self.dir[0]+z*self.dir[1])*.145)+self.phase
        gust=.26+.56*(.5+.5*math.sin(front))+.17*(.5+.5*math.sin(front*2.23+1.4))
        wobble=.18*math.sin(1.8*t+x*.28+z*.16+self.phase)
        return force*gust*(self.dir[0]+wobble*self.dir[1]),force*gust*(self.dir[1]-wobble*self.dir[0])

    def sheltered(self,q):
        x,y,z=q
        for cx,cz,cos,sin,rx,z0,z1,roof in self.shelters:
            if y>=roof:continue
            dx=x-cx;dz=z-cz
            if abs(dx*cos+dz*sin)<rx and z0<-dx*sin+dz*cos<z1:return True
        return False

    def rain_segments(self,world,t,state):
        """The world-space volume beneath the shared legacy and WebGL views."""
        if not state.rain or not self.rain_sources:return
        (a,b),(x,z)=self.bounds;rx=x-a;rz=z-b
        # Rain is distributed in the scene, not the projected frame. A wrap
        # occurs above/below the play volume, or fades in from the side boundary.
        dx,dz=self.dir
        drift=(state.wind*3.55+.28)
        for u,v,h,rate,tau,rank in self.rain_sources:
            if rank>state.rain:continue
            # Per-drop fall speed remains stable when the exposure/intensity changes.
            phase=h*10. + t*rate
            age=(phase%10.)/rate
            px=a+(u*rx+dx*drift*(t*.16+age))%rx
            pz=b+(v*rz+dz*drift*(t*.16+age))%rz
            y=9.65-(phase%10.)
            if y<.12:continue
            head=(px,y,pz)
            tail=(px-dx*drift*tau,y+rate*tau,pz-dz*drift*tau)
            if world.yard and y<max(.12,(world.yard.support((px,pz)) or 0.)+.07):continue
            if self.sheltered(head) or self.sheltered(tail):continue
            edge=clamp(min(px-a,x-px,pz-b,z-pz)/.75)
            yield head,tail,edge

    def streaks(self,world,c,t,state):
        groups={}
        for head,tail,edge in self.rain_segments(world,t,state):
            dep=c.depth(head)
            if not 1.1<dep<38.:continue
            p=c.point(head);q=c.point(tail)
            if p is None or q is None:continue
            if max(p[0],q[0])<-6 or min(p[0],q[0])>c.width+6:continue
            if max(p[1],q[1])<-6 or min(p[1],q[1])>c.height+6:continue
            if math.dist(p,q)<2.7:continue
            opacity=round(92*edge*clamp((dep-1.1)/2.)*max(.13,1.-dep/42.))
            if opacity<=2:continue
            width=min(3,max(1,round((c.pixels(head) or 0)*.008)))
            groups.setdefault(math.floor(dep/1.7),[]).append((p,q,width,opacity))
        return tuple(((k+.5)*1.7,rows) for k,rows in groups.items())

    def sky(self,img,c,p,t,state):
        if not (state.cloud or state.flash):return img
        # A deliberately low-frequency sky mask; never frame-grain or flicker.
        w,h=img.size
        yy,xx=np.mgrid[0:1:54j,0:1:49j]
        wx=c.basis[0]*.18;phase=self.phase+t*.037
        a=.54+.18*np.sin(7.7*xx+2.9*yy+wx+phase)+.17*np.sin(5.2*xx-10.5*yy+phase*1.13)+.066*np.sin(17*xx+7.6*yy-phase)
        a=np.clip(a,.03,.98)
        low=np.asarray(p['sky_mid'],dtype=np.float32)
        high=np.asarray(p['sky_horizon'],dtype=np.float32)
        body=low+(high-low)*np.clip(yy*1.82,0.,1.)[:,:,None]
        if p.get('night'):cast=np.array([19,24,33],dtype=np.float32)
        else:cast=np.array([11,12,14],dtype=np.float32)
        gray=body[:,:,0]*.2126+body[:,:,1]*.7152+body[:,:,2]*.0722
        body=body*.43+gray[:,:,None]*.57 - cast[None,None,:]*a[:,:,None]
        sky=Image.fromarray(np.clip(body,0,255).astype('uint8')).resize((w,h),Image.Resampling.BILINEAR)
        if state.cloud:img=Image.blend(img,sky,state.cloud*.84)
        if state.flash:
            table=[min(244,i+round(state.flash*gain)) if i<244 else i for gain in (20,24,31) for i in range(256)]
            img=img.point(table)
        if state.strike:
            age,e=state.strike
            if e.get('bolt') and .041<=age<=.145 and state.flash>.08:
                points=[c.point(p) for p in e['chain']]
                if all(x is not None for x in points):
                    d=ImageDraw.Draw(img,'RGBA')
                    a=round(184*state.flash)
                    d.line(points,fill=(186,202,233,a),width=max(1,round(c.width*.0045)),joint='curve')
                    d.line(points,fill=(213,220,242,min(215,a+32)),width=max(1,round(c.width*.0015)),joint='curve')
        return img

def paint_rain(img,bands,p,indoor_mask=None):
    color=(169,197,220) if p.get('night') else (220,229,237)
    if indoor_mask is not None:
        from PIL import ImageChops
        layer=Image.new('RGBA',img.size);d=ImageDraw.Draw(layer)
    else:d=ImageDraw.Draw(img,'RGBA')
    for a,b,w,opacity in bands:d.line([a,b],fill=(*color,opacity),width=w)
    if indoor_mask is not None:
        img.paste(layer,(0,0),ImageChops.multiply(layer.getchannel('A'),indoor_mask))

def illuminate(img,state,inside=False):
    # Bounded diffuse ambient exposure and a cool, single transient bounce.
    # Applied before diegetic POV display/captions; no clipping to white.
    if not (state.cloud or state.flash):return img
    shade=state.cloud*(.083 if inside else .16)
    bounce=state.flash*(.31 if inside else 1.)
    coefs=(1-shade*1.08,1-shade*.91,1-shade*.59)
    table=[max(0,min(255,round(i*coef+min(244-i,delta*bounce) if i<244 else i*coef)))
           for coef,delta in zip(coefs,(6.,8.,12.)) for i in range(256)]
    return img.point(table)

def check_timeline(worlds,treatment,fps):
    clock={}
    start=0
    for shot in treatment['shots']:
        end=start+round(shot['duration']*fps)
        if shot['type']!='black':clock.setdefault(shot['world'],[]).append((start/fps,end/fps))
        start=end
    for wid,w in worlds.items():
        spans=clock.get(wid)
        if not spans:continue
        if debris:=w.get('weather',{}).get('debris'):
            lo,hi=debris['window']
            if not any(max(a,lo)<min(b,hi) for a,b in spans):
                raise ValueError(f'{wid}.weather.debris: release window does not overlap picture in this world')
        for e in w.get('weather',{}).get('lightning',()):
            if not any(a<=e['t']<b for a,b in spans):
                raise ValueError(f"{wid}.weather: strike at {e['t']} s must be in a visible shot of this world")
