"""Runtime shell contract for a bamboo-bilik house. Metres, shared with the Deck."""
from dataclasses import dataclass
import math

KIND='bilik_house'
SIDES=('front','right','back','left')

@dataclass(frozen=True)
class Opening:
    side:str
    u:float
    width:float
    bottom:float
    top:float
    open:bool
    door:bool=False

    @property
    def spans(self):return self.u-self.width/2,self.u+self.width/2

    def contains(self,u,h,pad=.0):
        a,b=self.spans
        return a+pad<=u<=b-pad and self.bottom+pad<=h<=self.top-pad

def width(deck,side):
    return 2*(deck.hw if side in ('front','back') else deck.hd)

def p(deck,side,u,v):
    """Woven face point; v is local height above the continuous deck."""
    if side=='front':return deck.point(u,deck.floor+v,-deck.hd)
    if side=='back':return deck.point(u,deck.floor+v,deck.hd)
    return deck.point(deck.hw if side=='right' else -deck.hw,deck.floor+v,u)

def rectangle(deck,side,a,b,lo,hi):
    return [p(deck,side,a,lo),p(deck,side,b,lo),p(deck,side,b,hi),p(deck,side,a,hi)]

def openings(deck):
    data=deck.source.get('bilik',deck.source.get('timber'))
    result=[Opening('front',0.,deck.doorway*2,0.,min(data.get('door_height',1.89),deck.height-.15),
                    (data.get('door','open')=='open' or 'hinge' in data),True)]
    for w in data.get('windows',[]):
        result.append(Opening(w['side'],w['center'],w['width'],w['sill'],w['sill']+w['height'],
                       w.get('state','open')=='open'))
    return tuple(result)

def glazing(deck,c):
    """Real visible apertures, not a compositing mask for woven material."""
    x,z=deck.inverse(c.eye[0],c.eye[2])
    sides={'front':z< -deck.hd,'back':z>deck.hd,'left':x< -deck.hw,'right':x>deck.hw}
    return [c.polygon(rectangle(deck,o.side,*o.spans,o.bottom,o.top))
            for o in openings(deck) if o.open and sides[o.side]]

def enclosed(deck,x,z):
    u,v=deck.inverse(x,z)
    return -deck.hw+1e-6<u<deck.hw-1e-6 and -deck.hd+1e-6<v<deck.hd-1e-6

def check_building(deck):
    if deck.source['kind'] not in (KIND,'timber_house'):return
    used={}
    for hole in openings(deck):
        a,b=hole.spans; w=width(deck,hole.side)*.5
        if a<-w+.15 or b>w-.15 or hole.top>deck.height-.13 or (hole.door and 'timber' in deck.source and deck.source['timber'].get('door_height',1.89)>deck.height-.15):
            raise ValueError(f"{deck.source['id']}: {hole.side} aperture hits a corner/roof beam")
        for other in used.get(hole.side,[]):
            c,d=other.spans
            if a<d+.13 and c<b+.13 and hole.bottom<other.top+.13 and other.bottom<hole.top+.13:
                raise ValueError(f"{deck.source['id']}: openings overlap or leave no bamboo/wood support")
        used.setdefault(hole.side,[]).append(hole)

def crossings(deck,a,b):
    """Exact local plan intersections, no fixed-time sampling across a short shot."""
    ax,az=deck.inverse(a[0],a[2]);bx,bz=deck.inverse(b[0],b[2])
    for side,n,m,un,um,extent,lim in (
          ('front',az,bz,ax,bx,deck.hw,-deck.hd),('back',az,bz,ax,bx,deck.hw,deck.hd),
          ('left',ax,bx,az,bz,deck.hd,-deck.hw),('right',ax,bx,az,bz,deck.hd,deck.hw)):
        if abs(n-m)<1e-8:continue
        t=(lim-n)/(m-n)
        if not -1e-7<=t<=1+1e-7:continue
        u=un+(um-un)*t
        if -extent-1e-7<=u<=extent+1e-7:
            yield side,u,a[1]+(b[1]-a[1])*t-deck.floor

def _walk_through(a,side,u,height):
    l,r=a.spans
    return a.door and a.open and a.side==side and l+.155<=u<=r-.155 and height+.068<=a.top

def check_shot(world,shot,cast):
    for deck in (q for q in world.decks if q.source['kind'] in (KIND,'timber_house')):
        apertures=openings(deck)
        label=f"{shot['id']}/{deck.source['id']}"
        for actor in shot['actors']:
            mark=[(q['at'][0],deck.floor,q['at'][1]) for q in actor['path']]
            h=cast[actor['id']]['height']
            for a,b in zip(mark,mark[1:]):
                for side,u,_ in crossings(deck,a,b):
                    if not any(_walk_through(o,side,u,h) for o in apertures):
                        raise ValueError(f"{label}: {actor['id']} crosses a solid wall/closed door or has no head clearance")
            for x,_,z in mark:
                u,v=deck.inverse(x,z)
                for side,e,coord,a,b in (
                    ('front',deck.hd,v,-deck.hw,deck.hw),('back',-deck.hd,v,-deck.hw,deck.hw),
                    ('left',deck.hw,u,-deck.hd,deck.hd),('right',-deck.hw,u,-deck.hd,deck.hd)):
                    if abs(coord+e)<.08 and a-.08< (u if side in ('front','back') else v)<b+.08:
                        if not any(_walk_through(o,side,u if side in ('front','back') else v,h) for o in apertures):
                            raise ValueError(f"{label}: actor mark touches a closed wall or jamb")
        eyes=[q['eye'] for q in shot['camera']]
        for a,b in zip(eyes,eyes[1:]):
            for side,u,h in crossings(deck,a,b):
                if -.04<h<deck.height+.04 and not any(o.open and o.side==side and o.contains(u,h,.10) for o in apertures):
                    raise ValueError(f"{label}: camera crosses a wall instead of an actual opening")
        for eye in eyes:
            x,y,z=eye;u,v=deck.inverse(x,z);h=y-deck.floor
            if -deck.hw<u<deck.hw and -deck.hd<v<deck.hd and -.08<h<deck.height+.14:
                if not .105<h<deck.height-.105:
                    raise ValueError(f"{label}: camera eye intersects cabin floor/ceiling")
            if .0<h<deck.height:
                for side,plane,along in [('front',v+deck.hd,u),('back',v-deck.hd,u),('left',u+deck.hw,v),('right',u-deck.hw,v)]:
                    if abs(plane)<.088 and abs(along)<width(deck,side)*.5+.035:
                        if not any(o.open and o.side==side and o.contains(along,h,.087) for o in apertures):
                            raise ValueError(f"{label}: camera eye too close to closed bamboo wall/jamb")

def lights(deck,objects):
    return [o for o in objects if o['kind']=='practical' and enclosed(deck,*o['at']) and o['height']<deck.height]
