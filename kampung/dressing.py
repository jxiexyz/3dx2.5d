"""Opt-in sparse, physical set dressing, compiled once per world, never per shot."""
from dataclasses import dataclass
from functools import lru_cache
import math
from .style import ROOT,json_read
from .composition import source_points,rotate
from .stilt_stage import Deck

# Half extents, local bottom/top relative to the mount, and human-readable design cue.
ITEMS={
    'woven_mat':(.675,.354,.0,.016,'woven floor mat kept clear of the route'),
    'bound_mat':(.675,.354,.0,.016,'bound fiber mat with stitched edges, not a fully decorative floor'),
    'reed_basket':(.28,.28,0,.47,'everyday storage basket at the room edge'),
    'low_shelf':(.48,.225,0,.60,'low wooden shelf for frequently used items'),
    'paneled_chest':(.48,.225,0,.60,'wooden chest with refined joinery and panels'),
    'cloth_peg':(.35,.208,-.25,.27,'cloth hanger showing that the room is in use'),
    'vessel_shelf':(.47,.191,-.18,.34,'space-saving shelf for household vessels'),
    'glazed_shelf':(.47,.191,-.18,.34,'shallow shelf with a few glazed vessels'),
    'picture_rail':(.34,.090,-.08,.28,'one small display area with a simple frame'),
    'water_jar':(.245,.245,0,.63,'water jar near the threshold for porch use'),
    'reed_tray':(.289,.289,0,.09,'shallow woven tray set at the side of the porch'),
    'porch_plant':(.34,.34,0,.61,'plant in a clay pot at the porch corner'),
    'glazed_planter':(.34,.34,0,.61,'glazed planter used as a single accent'),
    'slat_screen':(.397,.031,0,1.00,'low wooden privacy screen beside the opening'),
    'fern':(.52,.45,0,.29,'low fern for a shaded foreground layer'),
    'bamboo_litter':(.72,.30,0,.022,'fallen bamboo leaves away from foot traffic'),
    'leaf_litter':(.72,.32,0,.022,'scattered dry litter on the forest floor'),
    'fallen_log':(.65,.32,0,.57,'rotting log fragment, kept off the active path'),
    'lichen_stone':(.48,.32,0,.26,'mossy stone at the edge of a damp trail'),
    'dry_stones':(.48,.32,0,.26,'cluster of dry stones without prominent moss'),
}
ROOM={'woven_mat','bound_mat','reed_basket','low_shelf','paneled_chest','cloth_peg','vessel_shelf','glazed_shelf','picture_rail'}
PORCH={'water_jar','reed_tray','porch_plant','glazed_planter','slat_screen'}
FOREST={
    'bamboo':{'fern','bamboo_litter','lichen_stone','fallen_log'},
    'humid':{'fern','fallen_log','lichen_stone','leaf_litter'},
    'dry':{'leaf_litter','fallen_log','dry_stones'},
}
SURFACES={'woven_mat','bound_mat','bamboo_litter','leaf_litter'}
WALL={'cloth_peg','vessel_shelf','glazed_shelf','picture_rail'}

@lru_cache(maxsize=1)
def presets():
    return json_read(ROOT/'configs'/'dressing-presets.json')

@dataclass(frozen=True)
class Prop:
    id:str
    kind:str
    context:str
    group:str
    reason:str
    position:tuple
    yaw:float
    building:Deck|None

    @property
    def extents(self):return ITEMS[self.kind][:4]
    @property
    def surface(self):return self.kind in SURFACES
    def point(self,x,y,z):
        a,b,c=rotate(x,y,z,self.yaw)
        px,py,pz=self.position
        return px+a,py+b,pz+c
    def local(self,x,y,z):
        a,b,c=self.position
        return rotate(x-a,y-b,z-c,-self.yaw)
    def corners(self):
        hx,hz,_,_=self.extents
        return [(x,z) for x,_,z in (self.point(u,0,v) for u in (-hx,hx) for v in (-hz,hz))]
    def bounds(self,plane):
        hx,hz,lo,hi=self.extents
        return [plane(*self.point(x,y,z)) for x in (-hx,hx) for y in (lo,hi) for z in (-hz,hz)]
    def entry(self):
        return dict(id=self.id,item=self.kind,context=self.context,group=self.group,
                    at=[round(x,3) for x in self.position],yaw=round(self.yaw,3),
                    building=self.building.source['id'] if self.building else None,
                    reason=self.reason,detail=ITEMS[self.kind][4])

def _rect_hit(a,b,bounds):
    """Conservative continuous segment-box intersection; no gap between time samples."""
    lo,hi=0.,1.
    for x,y,(mn,mx) in zip(a,b,bounds):
        d=y-x
        if abs(d)<1e-8:
            if x<mn or x>mx:return False
        else:
            e,f=sorted(((mn-x)/d,(mx-x)/d))
            lo,hi=max(lo,e),min(hi,f)
            if hi<lo:return False
    return True

def _clearance(prop,a,b,pad=.0,ypads=(0.,0.)):
    hx,hz,lo,hi=prop.extents
    al=prop.local(*a);bl=prop.local(*b)
    return _rect_hit(al,bl,[(-hx-pad,hx+pad),(lo-ypads[0],hi+ypads[1]),(-hz-pad,hz+pad)])

def _floor_overlap(prop,a,b,pad=0.):
    hx,hz,_,_=prop.extents
    al=prop.local(a[0],0,a[1]);bl=prop.local(b[0],0,b[1])
    return _rect_hit((al[0],al[2]),(bl[0],bl[2]),[(-hx-pad,hx+pad),(-hz-pad,hz+pad)])

def _overlap(one,two):
    x,y,z=two.position
    _,_,lo,hi=two.extents
    _,_,l,h=one.extents
    if not(one.position[1]+l<y+hi-.016 and y+lo<one.position[1]+h-.016):return False
    # Separating axis test for the four horizontal axes of the two rotated footprints.
    for frame in (one,two):
        a=[frame.local(x,0,z) for x,z in one.corners()]
        b=[frame.local(x,0,z) for x,z in two.corners()]
        for j in (0,2):
            if max(q[j] for q in a)<=min(q[j] for q in b)+.018:return False
            if max(q[j] for q in b)<=min(q[j] for q in a)+.018:return False
    return True

def _place_house(kind,context,deck):
    hw,hd=deck.hw,deck.hd
    if context=='porch':
        z=deck.edge+deck.porch*.53
        return {
            'water_jar':(-hw+.37,0,z),'reed_tray':(hw-.39,0,z),
            'porch_plant':(-hw+.42,0,z),'glazed_planter':(hw-.42,0,z),
            'slat_screen':(-hw+.51,0,-hd-.115)
        }[kind]
    return {
        'woven_mat':(-hw+1.04,0,hd-.90),'bound_mat':(-hw+1.04,0,hd-.90),
        'reed_basket':(hw-.72,0,hd-.42),
        'low_shelf':(hw-.96,0,hd-.288),'paneled_chest':(hw-.96,0,hd-.288),
        'cloth_peg':(-hw+.89,1.46,hd-.207),
        'vessel_shelf':(hw-1.18,1.10,hd-.19),'glazed_shelf':(hw-1.18,1.10,hd-.19),
        'picture_rail':(hw-.97,1.39,hd-.09),
    }[kind]

FOREST_POS={
    'fern':(-1.58,0,-.91),'bamboo_litter':(1.52,0,.68),'leaf_litter':(-1.55,0,.06),
    'fallen_log':(1.93,0,1.90),'lichen_stone':(-1.63,0,2.69),'dry_stones':(-1.67,0,2.82),
}

def _near_existing(prop,world,host):
    y=prop.position[1];_,_,lo,hi=prop.extents
    for o in world.objects.values():
        if host and o['id']==host.source['id']:continue
        x,z=o['at']; k=o['kind']; yaw=o.get('yaw',0.)
        y0=world.path_support(o['at'])
        if k in ('tree','bamboo'):
            w=h=.31 if k=='tree' else .24
            if prop.context!='forest':continue
            mn,mx=y0,y0+o['height']
        elif k in ('stilt_house','bilik_house','timber_house','house'):
            details=o.get('dimensions',[3.5,2.6,2.45])
            deck=Deck.from_obj(o) if k in ('stilt_house','bilik_house','timber_house') else None
            w,h=details[0]/2,details[1]/2
            mn,mx=0.,o.get('elevation',o.get('rise',.15))+details[2]
            if deck:
                for xx,zz in prop.corners():
                    u,v=deck.inverse(xx,zz)
                    if abs(u)<deck.hw+.07 and deck.edge-.07<=v<=deck.hd+.07:
                        return o['id']
                    if abs(u)<deck.sw/2+.09 and deck.base-.07<=v<deck.edge:
                        return o['id']
        elif k=='authored':
            vertices=[v for part in o['parts'] for v in source_points(part)]
            sc=o.get('scale',1.)
            if any('turn' in part for part in o['parts']):
                # Use a stable full swept envelope, not a single frame of the prop.
                from math import dist
                turn=max((dist(q,p['pivot'])+math.hypot(*p['pivot'][::2])
                          for p in o['parts'] if 'turn' in p for q in source_points(p)),default=0.)
                w=max(turn,max(abs(q[0]) for q in vertices))*sc
                h=max(turn,max(abs(q[2]) for q in vertices))*sc
                mn,mx=y0+o.get('lift',0.)-turn*sc,y0+o.get('lift',0.)+max(turn,max(q[1] for q in vertices))*sc
            else:
                w=max(abs(q[0]) for q in vertices)*sc
                h=max(abs(q[2]) for q in vertices)*sc
                mn=min(q[1] for q in vertices)*sc+y0+o.get('lift',0.)
                mx=max(q[1] for q in vertices)*sc+y0+o.get('lift',0.)
        else:
            w,h,m=o.get('dimensions',[.32,.32,o.get('height',1.)])
            w,h=w/2,h/2;mn,mx=y0,y0+m
        if y+hi<mn+.004 or y+lo>mx-.004:continue
        # Test intersecting rectangles, not just center points.
        proxy=Prop(o['id'],'reed_basket','fixture','','',(x,mn,z),yaw,None)
        a=prop.corners(); b=[rotate(u,0,v,yaw) for u in (-w,w) for v in (-h,h)]
        b=[(x+u,z+v) for u,_,v in b]
        sep=False
        for frame in (prop,proxy):
            al=[frame.local(u,0,v) for u,v in a];bl=[frame.local(u,0,v) for u,v in b]
            for axis in (0,2):
                if max(q[axis] for q in al)<min(q[axis] for q in bl)-.024 or max(q[axis] for q in bl)<min(q[axis] for q in al)-.024:sep=True
        if not sep:return o['id']
    return None

def compile_world(world):
    groups=world.data.get('dressing',[])
    if not groups:return ()
    seen=set(); output=[]
    occupied={o['id'] for o in world.objects.values()}
    occupied.update(i['id'] for key in ('ground','fields','paths') for i in world.data.get(key,[]))
    for group in groups:
        tag=group['id'];context=group['context'];host=None
        if tag in occupied:raise ValueError(f"{world.data['id']}: repeated dressing or scenery ID {tag}")
        occupied.add(tag)
        if not group['reason'].strip():raise ValueError(f"{tag}: add why these items fit this location")
        if context=='forest':
            site=tuple(group['at'])
            if not any(o['kind'] in ('bamboo','tree') and math.dist(site,o['at'])<=11.
                       for o in world.objects.values()):
                raise ValueError(f"{tag}: put a forest dressing anchor near real trees/bamboo")
            use=group['habitat'];allowed=FOREST[use];defaults=presets()['forest'][use]
            yaw=group.get('yaw',0.)
        else:
            host=next((d for d in world.decks if d.source['id']==group['building']),None)
            if host is None:raise ValueError(f"{tag}: {context} dressing needs a stilt_house or bilik_house building ID, not a flat 'house' facade")
            key=(context,group['building'])
            if key in seen:raise ValueError(f"{tag}: only one {context} group per building")
            seen.add(key)
            supported=presets()[context]
            use=group['use']
            if use not in supported:raise ValueError(f"{tag}: {use} does not fit {context}")
            defaults=supported[use][group['finish']]
            allowed=ROOM if context=='room' else PORCH
            yaw=math.degrees(host.yaw)
        entries=group.get('items',[{'kind':k} for k in defaults])
        if len({v['kind'] for v in entries})!=len(entries):
            raise ValueError(f"{tag}: repeat neither kind nor decor slot; keep only useful details")
        for row in entries:
            kind=row['kind']; id=f'{tag}:{kind}'
            if kind not in allowed:raise ValueError(f"{id}: detail does not fit this {context}/{use}")
            x,y,z=_place_house(kind,context,host) if host else FOREST_POS[kind]
            dx,dz=row.get('offset',[0.,0.])
            x+=dx;z+=dz
            if host:
                # Wall fixtures can slide horizontally, not float away from their real wall.
                if kind in WALL and abs(dz)>1e-7:
                    raise ValueError(f"{id}: a wall-mounted item can only move along its wall")
                pos=host.point(x,host.floor+y,z)
            else:
                wx,_,wz=rotate(x,0,z,yaw)
                pos=(site[0]+wx,0.,site[1]+wz)
                if world.path_support((pos[0],pos[2]))>.008:
                    raise ValueError(f"{id}: forest item is on a raised path/deck, not forest floor")
            prop=Prop(id,kind,context,tag,group['reason'],pos,yaw,host)
            _,_,bottom,top=prop.extents
            if host:
                minz=-host.hd if context=='room' else host.edge
                maxz=host.hd if context=='room' else -host.hd
                for u,v in (host.inverse(*q) for q in prop.corners()):
                    # Allow wall items to meet the wall plane within a few millimetres.
                    if abs(u)>host.hw-.012 or not minz+.01-1e-7<=v<=maxz+(.004 if kind in WALL else -.01):
                        raise ValueError(f"{id}: footprint does not fit the {context}; move it or use smaller details")
                if context=='porch' and _floor_overlap(prop,(host.x,host.z),host.point(0,0,host.base)[::2],
                      max(host.sw/2,host.doorway)+.115):
                    raise ValueError(f"{id}: keep the stair/door approach free")
                if pos[1]+bottom<host.floor-.001 or pos[1]+top>host.floor+host.height-.035:
                    raise ValueError(f"{id}: decoration floats or exceeds the cabin")
            if host and context=='room' and not prop.surface and _floor_overlap(
                 prop,host.point(0,0,-host.hd)[::2],host.point(0,0,-host.hd+.96)[::2],host.doorway+.13):
                raise ValueError(f"{id}: blocks the interior door approach")
            if prop.context=='forest':
                for field in world.data.get('fields',[]):
                    (x0,z0),(x1,z1)=field['bounds']
                    cs=prop.corners()
                    if max(q[0] for q in cs)>x0 and min(q[0] for q in cs)<x1 and max(q[1] for q in cs)>z0 and min(q[1] for q in cs)<z1:
                        raise ValueError(f"{id}: cannot place a forest floor detail in standing water/crop field {field['id']}")
            if not prop.surface:
                for path in world.data.get('paths',[]):
                    if abs(pos[1]-path.get('rise',.04))>.37:continue
                    if any(_floor_overlap(prop,a,b,path['width']/2+.10) for a,b in zip(path['points'],path['points'][1:])):
                        raise ValueError(f"{id}: blocks the marked path {path['id']}")
            if any(_overlap(prop,other) for other in output):
                raise ValueError(f"{id}: overlaps another dressing item")
            blocking=_near_existing(prop,world,host)
            if blocking:raise ValueError(f"{id}: overlaps existing scenery {blocking}")
            output.append(prop)
    return tuple(output)

def check_shot(world,shot,cast):
    for prop in world.dressing:
        if prop.surface:continue
        for a in shot['actors']:
            height=cast[a['id']]['height']
            keys=[tuple(q['at']) for q in a['path']]
            terrain=[keys[0]]
            for u,v in zip(keys,keys[1:]):
                n=max(1,math.ceil(math.dist(u,v)/.20))
                terrain.extend(tuple(x+(y-x)*j/n for x,y in zip(u,v)) for j in range(1,n+1))
            pts=[(x,world.path_support((x,z)),z) for x,z in terrain]
            for lo,hi in zip(pts,pts[1:] or pts):
                if _clearance(prop,lo,hi,.26,(height+.04,.17)):
                    raise ValueError(f"{shot['id']}/{a['id']}: acting path crosses dressing {prop.id}; move item or use an authored interactive prop")
        eyes=[tuple(k['eye']) for k in shot['camera']]
        if any(_clearance(prop,a,b,.16,(.14,.14)) for a,b in zip(eyes,eyes[1:] or eyes)):
            raise ValueError(f"{shot['id']}: camera path enters dressing {prop.id}")

def visibility(prop,c,inside):
    """Return visible paint mode. Only the real door can expose an enclosed room."""
    host=prop.building
    if host is None:return 'plain'
    if prop.context=='room':
        if inside and inside.source['id']==host.source['id']:return 'plain'
        if host.source['kind'] in ('bilik_house','timber_house'):return 'apertures'
        eye=host.inverse(c.eye[0],c.eye[2])
        return 'door' if eye[1]<-host.hd-.02 else None
    # The front porch is hidden by the back wall if the sight line crosses the cabin.
    a=host.inverse(c.eye[0],c.eye[2]); b=host.inverse(prop.position[0],prop.position[2])
    if _rect_hit(a,b,[(-host.hw+.027,host.hw-.027),(-host.hd+.027,host.hd-.027)]):
        if not inside or inside.source['id']!=host.source['id']:return None
        if host.source['kind'] in ('bilik_house','timber_house') and host.source.get('bilik',host.source.get('timber')).get('door','open')!='open':return None
        return 'door'
    return 'plain'

def on_frame(prop,c):
    corners=prop.bounds(lambda *q:c.coordinates(q))
    if max(q[2] for q in corners)<c.near:return False
    if min(q[2] for q in corners)<c.near:return True
    xy=list(map(c.from_camera,corners))
    xs,ys=zip(*xy)
    return min(xs)<c.width and max(xs)>0 and min(ys)<c.height and max(ys)>0

def doorway_mask_points(prop,c):
    d=prop.building; l=-d.hd
    height=min(d.height-.15,1.89)
    return c.polygon([d.point(x,y,l) for x,y in [(-d.doorway,d.floor),(d.doorway,d.floor),
                (d.doorway,d.floor+height),(-d.doorway,d.floor+height)]])

def inventory(worlds):
    """Readable build artifact for an agent; no guessing from story wording."""
    from .world import World
    return {key:[p.entry() for p in World(world).dressing]
            for key,world in worlds.items() if world.get('dressing')}

def concern(world,shot,cast,elapsed=0.):
    """Flag coarse screen overlap only; use actual rendered frames to judge contrast."""
    from .zoom import view as shot_view
    from .motion import sample
    from .captions import font,measure_lines
    tall_lanes={}; caption_lanes={}
    for u in (.18,.38,.59,.78):
        t=shot['duration']*u;c=shot_view(1080,1920,shot,t,world,cast,elapsed+t)
        inside=next((a for a in world.decks if a.inside(c.eye)),None)
        cap=next((b for b in shot.get('captions',[]) if b['start']<=t<b['end']),None)
        cap_area=None
        if cap:
            lines=measure_lines(cap['text'],1080);ft=font(43)
            w=max((ft.getlength(' '.join(s for _,s in ln)) for ln in lines),default=0.)
            y=1920*.769
            cap_area=(540-w*.5,y-29-(len(lines)-1)*33,540+w*.5,y+28+(len(lines)-1)*33)
        actor=next((a for a in shot['actors'] if a['id']==shot.get('focus')),None)
        at=sample(actor['path'],t,'at') if actor else None
        if at:
            xx,zz=at;g=world.path_support(at)
            from .poses import active,MOTIONS,pose
            design=cast[actor['id']]
            if active(actor,t)[0] in MOTIONS:
                head=pose(world,design,actor,t,c)['head']
            else:head=(xx,g+design['height']*.91,zz)
        else:head=None
        for prop in world.dressing:
            if prop.surface or visibility(prop,c,inside)!='plain':continue
            xy=[q for q in prop.bounds(lambda *q:c.point(q)) if q is not None]
            if len(xy)<5:continue
            xs,ys=zip(*xy)
            x0,y0,x1,y1=min(xs),min(ys),max(xs),max(ys)
            if head and c.depth(prop.position)<c.depth(head)-.22:
                pt=c.point(head)
                if pt and 0<pt[0]<1080 and 0<pt[1]<1920 and x0<pt[0]<x1 and y0<pt[1]<y1:
                    tall_lanes[prop.id]=tall_lanes.get(prop.id,0)+1
            if cap_area:
                a,b,d,e=cap_area
                inter=max(0.,min(x1,d)-max(x0,a))*max(0.,min(y1,e)-max(y0,b))
                if inter>max(1.,(d-a)*(e-b))*.25 and y1-y0>130:
                    caption_lanes[prop.id]=caption_lanes.get(prop.id,0)+1
    return ([('DRESSING_FOCUS_OVERLAP',f'{k} projects over the foreground of the focus actor; check the face in the rendered frame.')
              for k,n in tall_lanes.items() if n>=2] +
            [('DRESSING_CAPTION_OVERLAP',f'{k} fills a material part of the caption zone; check readability or offset the item.')
              for k,n in caption_lanes.items() if n>=2])
