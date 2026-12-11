"""A shared metric timber leaf: hinge, painted hardware, edit-time travel, and IK."""
from dataclasses import dataclass
from math import cos,dist,hypot,radians,sin
from collections import defaultdict
from . import bilik
from .cut_sound import clock
from .motion import ease,sample
from .hand_continuity import SIDES,assign,CONTACT_TOLERANCE

HALF_T=.025
BLEND=.28
JAMB_REVEAL=.005

@dataclass(frozen=True)
class Leaf:
    stage:object
    data:dict

    @property
    def width(self):return 2*self.stage.doorway-2*JAMB_REVEAL
    @property
    def height(self):return next(o.top for o in bilik.openings(self.stage) if o.door)-.016
    @property
    def grip_r(self):return self.width-.113
    @property
    def handle_h(self):return self.data.get('handle_height',1.035)
    @property
    def side(self):return 1 if self.data['side']=='left' else -1
    @property
    def swing(self):return 1 if self.data.get('swing','inward')=='inward' else -1
    @property
    def initial(self):return self.data.get('initial',0.)

    def point(self,angle,r,h,n=0.):
        a=radians(angle)
        z0=-self.stage.hd
        ux=-self.side*(self.stage.doorway-JAMB_REVEAL)
        # r is along the panel; n is normal, positive on the room face at shut.
        return self.stage.point(ux+self.side*(r*cos(a)-self.swing*n*sin(a)),
                self.stage.floor+h,z0+self.swing*r*sin(a)+n*cos(a))

    def plan(self,angle):
        return tuple((x,z) for x,_,z in (self.point(angle,0,0),self.point(angle,self.width,0)))

    def handle(self,angle,face,press=0.):
        direction=-1. if face=='outside' else 1.
        # Lever pivots on the plate; the operator holds the tip, not the plate.
        return self.point(angle,self.grip_r-.104*cos(.36*press),self.handle_h-.104*sin(.36*press),direction*.098)

    def distance(self,angle,xz):
        from .place import distance_to_segment
        a,b=self.plan(angle)
        return distance_to_segment(xz,a,b)

    def blocks(self,angle,a,b):
        # Exact horizontal segment/leaf intersection, followed by the real vertical span.
        (x,y,z),(X,Y,Z)=a,b
        (u,v),(U,V)=self.plan(angle)
        dx,dz=X-x,Z-z; ex,ez=U-u,V-v
        det=dx*ez-dz*ex
        if abs(det)<1e-9:return False
        t=((u-x)*ez-(v-z)*ex)/det
        k=((u-x)*dz-(v-z)*dx)/det
        if not 1e-5<t<1-1e-5 or not -.012<=k<=1.012:return False
        h=y+(Y-y)*t-self.stage.floor
        return .008<h<self.height+.02

    def traverse(self,a,b,angles,radius):
        # A crossing can happen between native samples. Bound spacing in metres,
        # not in edit time; catch a cut/fast stride from one side to the other.
        (ax,az),(bx,bz)=a,b
        n=max(1,int(hypot(bx-ax,bz-az)/.045)+1)
        for i in range(n+1):
            t=i/n;x=ax+(bx-ax)*t;z=az+(bz-az)*t
            if self.distance(angles[0]+(angles[1]-angles[0])*t,(x,z))<radius+HALF_T:
                return True
        return False

def from_stage(stage):
    q=stage.source.get('timber',{}).get('hinge')
    return Leaf(stage,q) if q else None

def compile_world(world):
    return {q.source['id']:leaf for q in world.decks if (leaf:=from_stage(q)) is not None}

class Track:
    def __init__(self,treatment,fps,worlds):
        self.offsets,self.total=clock(treatment['shots'],fps);self.fps=fps
        self.worlds=worlds;self.keys={}
        def snap(ref,key):
            if ref['shot'] not in self.offsets:raise ValueError(f'door {key}: unknown shot reference')
            off,n,s=self.offsets[ref['shot']]
            x=round(ref['t']*fps)
            if s['world']!=key[0] or abs(x/fps-ref['t'])>1e-5 or not 0<=x<n:
                raise ValueError(f'door {key}: use an exact elapsed frame from a shot in this world')
            return x+off,s
        for track in treatment.get('doors',[]):
            key=(track['world'],track['building'])
            if key in self.keys or key[0] not in worlds or key[1] not in worlds[key[0]].doors:
                raise ValueError(f'door {key}: use one track per real timber hinge')
            leaf=worlds[key[0]].doors[key[1]]
            angle=leaf.initial;prior=None
            actions=[]
            for row in track['actions']:
                a,sa=snap(row['start'],key);b,sb=snap(row['end'],key)
                length=(b-a)/fps;delta=abs(row['angle']-angle)
                if a>=b or prior is not None and a-prior<round(BLEND*fps*2):
                    raise ValueError(f'door {key}: actions must be ordered, non-overlapping and leave reach/release time')
                if length<.60 or delta<.5 or delta/length>88. or row['angle']>98:
                    raise ValueError(f'door {key}: choose a motivated angle change and at least .6s at <=88 degrees/s average')
                if any(a<v[0]<b and v[2]['world']!=key[0] for v in self.offsets.values()):
                    raise ValueError(f'door {key}: an action may cross camera cuts in its own world, not a different location')
                actions.append((a,b,angle,row['angle'],row.get('by')));prior=b;angle=row['angle']
            self.keys[key]=tuple(actions)

    def at(self,world,leaf,frame):
        last=leaf.initial
        by=None;weight=phase=0.
        for a,b,low,hi,op in self.keys.get((world.data['id'],leaf.stage.source['id']),()):
            blend=self.fps*BLEND
            if frame<a-blend:break
            if frame<=b+blend:
                q=max(0.,min(1.,(frame-a)/(b-a)))
                last=low+(hi-low)*ease(q,'smooth')
                w=ease((frame-a+blend)/blend,'smooth')*ease((b+blend-frame)/blend,'smooth')
                # Lever depresses after initial touch, during movement, then resets before the hand leaves.
                press=ease((frame-a+.20*blend)/(.32*blend),'smooth')*ease((b+.72*blend-frame)/(.62*blend),'smooth')
                if op:by=op;weight=w;phase=press
                break
            last=hi
        return last,phase,by,weight

    def sample(self,world,shot,elapsed):
        f=elapsed*self.fps; actors={a['id'] for a in shot['actors']}
        leaves={};hands=defaultdict(dict)
        for id,leaf in world.doors.items():
            angle,press,op,w=self.at(world,leaf,f)
            leaves[id]=(angle,press)
            if op and op['actor'] in actors and w>1e-6:
                a=op['actor'];hand=SIDES[op['hand']]
                if hand in hands[a]:raise ValueError(f'door {shot["id"]}/{a}: one hand cannot operate two leaves')
                hands[a][hand]=(leaf.handle(angle,op['face'],press),w)
        return leaves,hands

def merge(prop,door,shot):
    for who,targets in door.items():
        output=prop.setdefault(who,{})
        if output.keys()&targets.keys():
            raise ValueError(f'door {shot["id"]}/{who}: this hand already holds a tracked prop')
        output.update(targets)
    return prop

def verify(project,cast,treat,worlds,raw_worlds):
    if not treat.get('doors') and not any(w.doors for w in worlds.values()):return
    from .zoom import view
    from .character_art import joints
    from .hand_continuity import Track as Props
    from . import ghost
    fps=project['fps'];track=Track(treat,fps,worlds)
    prop=Props(treat,fps,raw_worlds,cast) if treat.get('continuity',{}).get('props') else None
    previous_world=None;previous={}
    for id,(offset,n,s) in track.offsets.items():
        old={}
        w=worlds.get(s['world'])
        if not w or not w.doors or s['type']=='black':
            previous_world=None;previous={}
            continue
        if previous_world==s['world'] and not s.get('continuity_reason') and s.get('cut','hard')=='hard':
            old=previous.copy()
        last_eye=None
        users={a['id']:a for a in s['actors']}
        for k in range(n):
            t=k/fps;e=(k+offset)/fps
            if s['type']=='black':continue
            cam=view(1080,1920,s,t,w,cast,e)
            leaves,hands=track.sample(w,s,e)
            if prop:merge(prop.sample(w,s,e)[1],hands,s)
            for name,l in w.doors.items():
                angle,_,op,weight=track.at(w,l,k+offset)
                label=f'door {id}/{name} frame {k}'
                if op and weight>=.999 and (op['actor'] not in users or s.get('pov',{}).get('observer')==op['actor']):
                    raise ValueError(f'{label}: stage operator on both sides of a picture cut during the swing')
                if last_eye is not None and l.blocks(angle,last_eye,cam.eye):
                    raise ValueError(f'{label}: camera crosses the solid leaf within the shot')
                if l.stage.floor-.05<cam.eye[1]<l.stage.floor+l.height+.04 and l.distance(angle,(cam.eye[0],cam.eye[2]))<.115:
                    raise ValueError(f'{label}: camera eye intersects the moving wooden leaf')
                for who,a in users.items():
                    if ghost.is_ghost(cast[who]):continue
                    p=tuple(sample(a['path'],t,'at'))
                    was=old.get((name,who),(p,angle))
                    if l.traverse(was[0],p,(was[1],angle),.143):
                        raise ValueError(f'{label}: {who} walks through or crowds the solid door leaf; wait or reblock')
                    old[name,who]=(p,angle)
            last_eye=cam.eye
            for who,targets in hands.items():
                a=users[who];style=cast[who]
                if style.get('rig')!='illustrated' or 'heading' not in a:
                    raise ValueError(f'door {id}/{who}: operator needs illustrated rig with an explicit heading')
                posed,_,_=joints(w,style,a,t,cam)
                assign(posed,posed['height'],targets)
                for hand,(xyz,wgt) in targets.items():
                    if wgt>=.999 and any(l.blocks(leaves[name][0],posed['shoulders'][hand],xyz) for name,l in w.doors.items()):
                        raise ValueError(f'door {id}/{who} frame {k}: the selected arm reaches through a solid leaf')
                    if wgt>=.999 and dist(posed['hands'][hand],xyz)>CONTACT_TOLERANCE:
                        raise ValueError(f'door {id}/{who} frame {k}: handle out of reach for selected hand; adjust feet/heading or swing')
        previous_world=s['world'];previous=old
