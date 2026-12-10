"""Opt-in shared timber shell, attached lamp and graded yard. All measurements in metres."""
from bisect import bisect_right
from dataclasses import dataclass
from math import hypot
from . import bilik
from .stilt_stage import Deck
from .motion import sample

KIND='timber_house'
ENCLOSURES=(bilik.KIND,KIND)
HOUSES=(*ENCLOSURES,'stilt_house')

def mounted(data, decks):
    hosts={d.source['id']:d for d in decks if d.source['kind']==KIND}
    objects=[]
    for source in data.get('objects',()):
        if 'mount' not in source:
            objects.append(source);continue
        m=source['mount']; host=hosts.get(m['building'])
        if not host:
            raise ValueError(f"{source['id']}: mount.building must identify a timber house")
        wall,u,h,face=m['side'],m['center'],m['height'],m['face']
        # The backplate and its bolts need a full patch of wall, not a sill or aperture.
        if abs(u)+.16>=bilik.width(host,wall)*.5 or h<.45 or h+.26>=host.height:
            raise ValueError(f"{source['id']}: lamp plate too close to timber corner, roof or floor")
        for hole in bilik.openings(host):
            a,b=hole.spans
            if hole.side==wall and a-.15<u<b+.15 and hole.bottom-.25<h<hole.top+.15:
                raise ValueError(f"{source['id']}: lamp backplate overlaps a real wall opening")
        pos=lamp_point(host,m,0,0,.235)
        objects.append({**source,'at':(pos[0],pos[2]),'height':h,'_mount':m,'_host':host,'_world_origin':pos})
    return objects

def lamp_point(deck,m,du,dh,out):
    x,y,z=bilik.p(deck,m['side'],m['center']+du,m['height']+dh)
    side=m['side']
    ground=lambda u,v:deck.point(u,y,v)
    a,b=deck.inverse(x,z)
    outward=out if m['face']=='outside' else -out
    if side=='front':b-=outward
    elif side=='back':b+=outward
    elif side=='right':a+=outward
    else:a-=outward
    return ground(a,b)

def lamp_facing(deck,m,camera):
    u,v=deck.inverse(camera.eye[0],camera.eye[2])
    outside={'front':v<-deck.hd,'back':v>deck.hd,'right':u>deck.hw,'left':u<-deck.hw}[m['side']]
    return outside==(m['face']=='outside')

def _tri(x,z,a,b,c):
    den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-10:return None
    s=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(z-c[1]))/den
    t=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(z-c[1]))/den
    if min(s,t,1-s-t)<-1e-8:return None
    return s*a[2]+t*b[2]+(1-s-t)*c[2]

@dataclass(frozen=True)
class Yard:
    host:Deck
    data:dict
    rows:tuple
    starts:tuple
    strips:tuple

    def support(self,at):
        u,v=self.host.inverse(*at)
        walk=self.host.base-v
        if not self.starts[0]<=walk<=self.starts[-1]:return None
        k=min(len(self.strips)-1,max(0,bisect_right(self.starts,walk)-1))
        for tri,_ in self.strips[k]:
            y=_tri(u,walk,*tri)
            if y is not None:return y
        return None

    def point(self,pt):
        u,walk,y=pt
        return self.host.point(u,y,self.host.base-walk)

def yard(data,decks):
    cfg=data.get('yard')
    if not cfg:return None
    host=next((a for a in decks if a.source['id']==cfg['building'] and a.source['kind']==KIND),None)
    label=f"{data['id']}.yard"
    if host is None:raise ValueError(f"{label}: choose a timber_house building")
    if data.get('setting',{}).get('shelf'):
        raise ValueError(f"{label}: a courtyard and a separate cliff shelf cannot occupy the same stage")
    # section: distance towards approach, path half-width, crown height, broad
    # shoulders. The absolute walk surface starts and ends flush at world zero.
    sections=cfg['sections']
    if sections[0]['distance']!=0 or sections[0].get('offset',0.)!=0 or any(sections[k][v]!=0 for k in (0,-1) for v in ('crown','verge')):
        raise ValueError(f"{label}: first section is at the stair toe; first and last heights must be zero")
    if not .04<=sections[0]['half_width']-host.sw*.5<=.28:
        raise ValueError(f"{label}: start trail width must align with the actual stair width (+.04…+.28 m each side)")
    rows=[]; strips=[]
    for r in sections:
        d,w,q,f,bleed=(r[k] for k in ('distance','half_width','crown','verge','wing'))
        center=r.get('offset',0.)
        rows.append(tuple((u+center,d,y) for u,y in ((-w-bleed,0.),(-w-bleed*.47,f),(-w,q), (w,q),
                                               (w+bleed*.47,f*.82),(w+bleed,0.))))
    for l,r in zip(sections,sections[1:]):
        step=r['distance']-l['distance']
        if step<.5:
            raise ValueError(f"{label}: distances must increase by at least .5 m")
        if max(abs(l[k]-r[k])/step for k in ('crown','verge'))>.22:
            raise ValueError(f"{label}: foot route cannot climb more than .22 m per metre")
        if abs(l.get('offset',0.)-r.get('offset',0.))/step>.85:
            raise ValueError(f"{label}: yard centerline bends too abruptly")
        if abs(l['half_width']-r['half_width'])/step>.5:
            raise ValueError(f"{label}: trail widens too abruptly")
    for a,b in zip(rows,rows[1:]):
        faces=[]
        for k in range(5):
            faces.extend([((a[k],a[k+1],b[k+1]),k),((a[k],b[k+1],b[k]),k)])
        strips.append(tuple(faces))
    # Old scene elements are fine off the apron; overlapping layers would paint
    # an independent flat piece into the same new metric ground.
    y=Yard(host,cfg,tuple(rows),tuple(s['distance'] for s in sections),tuple(strips))
    for name in ('paths','ground','fields'):
        for obj in data.get(name,()):
            points=obj.get('points')
            if points is None:
                (a,b),(x,z)=obj['bounds'];points=[(a,b),(a,z),(x,b),(x,z)]
            for a,b in zip(points,[*points[1:],points[0]]):
                steps=min(900,max(1,int(hypot(b[0]-a[0],b[1]-a[1])/.14)))
                if any(y.support((a[0]+(b[0]-a[0])*i/steps,a[1]+(b[1]-a[1])*i/steps)) is not None
                       for i in range(steps+1)):
                    raise ValueError(f"{label}/{obj['id']}: separate flat ground/field/path overlaps the shaped yard")
            if name!='paths':
                from .place import contains
                if any(contains(points,(x,z)) for row in y.rows for x,_,z in map(y.point,row)):
                    raise ValueError(f"{label}/{obj['id']}: separate flat layer covers the shaped yard")
    return y

def shot_checks(world,shot):
    for deck in (q for q in world.decks if q.source['kind']==KIND):
        for person in shot['actors']:
            marks=person['path']
            for a,b in zip(marks,marks[1:]):
                ua,va=deck.inverse(*a['at']);ub,vb=deck.inverse(*b['at'])
                if not any(deck.support(sample(marks,a['t']+(b['t']-a['t'])*i/18,'at')) is not None
                           for i in range(1,19)):continue
                if person.get('contact')!='terrain' and any(abs(j-k)>.04 for j,k in zip(a['at'],b['at'])):
                    raise ValueError(f"{shot['id']}/{person['id']}: use contact: terrain for moving across timber stairs/floor")
                if min(va,vb)<deck.edge<=max(va,vb) and abs(vb-va)>1e-9:
                    u=ua+(ub-ua)*(deck.edge-va)/(vb-va)
                    # Contact also has to fit within the staircase, not up the
                    # face of the porch beside the steps.
                    if deck.sw*.5-.13<abs(u)<deck.hw+.025:
                        raise ValueError(f"{shot['id']}/{person['id']}: crosses raised deck outside clear timber stair width")
                if abs(ua-ub)>1e-7:
                    for u in (-deck.hw,deck.hw):
                        if min(ua,ub)<u<max(ua,ub):
                            v=va+(vb-va)*(u-ua)/(ub-ua)
                            if deck.edge+.04<v<deck.hd-.04:
                                raise ValueError(f"{shot['id']}/{person['id']}: enters a raised side with no stair or ramp")

def compile(world):
    items=mounted(world.data,world.decks)
    world.objects={o['id']:o for o in items}
    world.yard=yard(world.data,world.decks)
    from .door import compile_world
    world.doors=compile_world(world)

def entrance_checks(treat,worlds,cast,fps):
    """Opt-in production links, not a claim of pixel-perfect audience visibility."""
    from .zoom import view
    edits={s['id']:(i,s) for i,s in enumerate(treat['shots'])}
    for entry in treat.get('entrances',()):
        label=f"entrance {entry['actor']}/{entry['shot']}"
        if entry['shot'] not in edits or entry['next'] not in edits:
            raise ValueError(f"{label}: entrance and continuity shot must both exist")
        i,s=edits[entry['shot']]; j,n=edits[entry['next']]
        world=worlds.get(s['world'])
        if i+1!=j or s['world']!=n['world']:
            raise ValueError(f"{label}: compare adjacent shots in the same set")
        deck=next((q for q in world.decks if q.source['kind']==KIND and q.source['id']==entry['building']),None) if world else None
        if deck is None:raise ValueError(f"{label}: pick a real timber_house in the shot")
        a,b=[next((p for p in z['actors'] if p['id']==entry['actor']),None) for z in (s,n)]
        if a is None or b is None or a.get('contact')!='terrain':
            raise ValueError(f"{label}: stage actor on the same terrain before and after the edit")
        if n.get('cut')=='fade_from_black' or s.get('cut')=='fade_to_black':
            raise ValueError(f"{label}: entrance continuity needs a direct picture cut")
        end=(round(s['duration']*fps)-1)/fps
        final=sample(a['path'],end,'at'); first=sample(b['path'],0,'at')
        if hypot(final[0]-first[0],final[1]-first[1])>.135:
            raise ValueError(f"{label}: actor jumps more than .135 m across the cut")
        if abs(world.path_support(final)-world.path_support(first))>.075:
            raise ValueError(f"{label}: actor changes walking level across the cut")
        ux,z=deck.inverse(*final); passage=-deck.hd if entry['arrival']=='room' else deck.edge
        x0,z0=deck.inverse(*sample(a['path'],0,'at'))
        if z0>deck.base-.34 or z<passage+.065 or abs(ux)>deck.hw-.15:
            raise ValueError(f"{label}: entrance must show approach from ground and reach the authored {entry['arrival']}")
        clock=sum(round(p['duration']*fps)/fps for p in treat['shots'][:i])
        def fits(c,p):
            uv=c.point(p)
            return uv and c.width*.045<uv[0]<c.width*.955 and c.height*.075<uv[1]<c.height*.92
        def sight(c,x,y,z):
            target=(x,y,z)
            for side,u,h in bilik.crossings(deck,c.eye,target):
                if .05<h<deck.height-.02 and not any(o.open and o.side==side and o.contains(u,h,.018)
                                                        for o in bilik.openings(deck)):
                    return False
            return fits(c,target)
        h=cast[a['id']]['height']
        approach=arrival=0
        for k in range(0,round(s['duration']*fps),max(1,fps//12)):
            t=k/fps;x,yz=sample(a['path'],t,'at')
            at=deck.inverse(x,yz);y=world.path_support((x,yz))
            c=view(1080,1920,s,t,world,cast,clock+t)
            if not (sight(c,x,y+h*.50,yz) and fits(c,(x,y+.045,yz))):continue
            if at[1]<deck.base-.07:approach+=1
            if abs(at[0])<deck.sw/2 and deck.base-.02<=at[1]<=passage+.30:arrival+=1
        if min(approach,arrival)<2:
            raise ValueError(f"{label}: camera must show the actor on the ground approach and at the actual entry")
        if 'practical' in entry:
            ob=world.objects.get(entry['practical'])
            if ob is None or ob.get('_host')!=deck:
                raise ValueError(f"{label}: name the practical already mounted to this set")
            c=view(1080,1920,s,0.,world,cast,clock)
            if not lamp_facing(deck,ob['_mount'],c) or not sight(c,*ob['_world_origin']):
                raise ValueError(f"{label}: linked practical should already be visible in the establishing frame")
