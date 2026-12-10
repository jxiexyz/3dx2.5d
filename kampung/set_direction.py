"""Optional physical room layout, opening light and perspective coverage notes."""
import math
from . import bilik, composition, motion, timber
from .style import colour


def _bounds(points):
    xx,yy,zz=zip(*points)
    return min(xx),max(xx),min(yy),max(yy),min(zz),max(zz)


def fixed_props(world):
    hosts={d.source['id']:d for d in world.decks if d.source['kind'] in timber.ENCLOSURES}
    for key,raw in tuple(world.objects.items()):
        stage=raw.get('room_anchor')
        if not stage:continue
        deck=hosts.get(stage['building'])
        name=f"{world.data['id']}/{key}.room_anchor"
        if raw['kind']!='authored' or not deck:
            raise ValueError(f'{name}: select an existing enclosed timber or bilik house and an authored prop')
        if raw.get('lift',0.)<0:
            raise ValueError(f'{name}: height on a raised floor must not be negative')
        u,v=raw['at']
        if not (-deck.hw<u<deck.hw and -deck.hd<v<deck.hd):
            raise ValueError(f'{name}: at must be a room-local mark inside the solid walls')
        origin=deck.point(u,deck.floor+raw.get('lift',0.),v)
        obj={**raw,'at':origin[::2],'yaw':raw.get('yaw',0.)+math.degrees(deck.yaw),'_world_origin':origin}
        # The static shell bounds and short entry landing are physically
        # meaningful. Protect each piece rather than guessing a prop's scale.
        for part in obj['parts']:
            times={0.,*(q['t'] for q in part.get('offset_keys',())),*(q['t'] for q in part.get('turn',()))}
            seq=sorted(times)
            times.update((a+b)*.5 for a,b in zip(seq,seq[1:]))
            for t in times:
                pts=[composition.transform(world,obj,q,part,t) for q in composition.source_points(part)]
                room=[(u,y-deck.floor,v) for x,y,z in pts for u,v in (deck.inverse(x,z),)]
                a,b,f,h,c,d=_bounds(room)
                if min(a+deck.hw,deck.hw-b,c+deck.hd,deck.hd-d)<.018 or f<-.013 or h>deck.height-.035:
                    raise ValueError(f'{name}/{part["id"]}: the set piece intersects a wall, floor or ceiling')
                # Do not block the immediate physical exit. Deeper circulation
                # and temporary carried props remain matters for blocking.
                if f<1.84 and b>-.39 and a<.39 and c< -deck.hd+.84 and d> -deck.hd:
                    raise ValueError(f'{name}/{part["id"]}: keep the first .84 m inside the real doorway clear')
        world.objects[key]=obj


def window_lights(world):
    requests=world.data.get('window_lights',())
    hosts={d.source['id']:d for d in world.decks if d.source['kind'] in timber.ENCLOSURES}
    output=[]
    seen=set();ids=set()
    for cfg in requests:
        ctx=f"{world.data['id']}.window_lights/{cfg['id']}"
        if cfg['id'] in ids:raise ValueError(f'{ctx}: window light IDs must be unique')
        ids.add(cfg['id'])
        d=hosts.get(cfg['building'])
        if not d:raise ValueError(f'{ctx}: select an enclosed bilik or timber building')
        hole=next((o for o in bilik.openings(d) if not o.door and o.side==cfg['side']
                   and abs(o.u-cfg['center'])<.001),None)
        if not hole or not hole.open:raise ValueError(f'{ctx}: light requires that exact existing open window (side and center)')
        tag=d.source['id'],hole.side,hole.u
        if tag in seen:raise ValueError(f'{ctx}: only one directional source per opening')
        seen.add(tag)
        centre=bilik.p(d,hole.side,hole.u,(hole.bottom+hole.top)*.5)
        q=bilik.p(d,hole.side,hole.u+.3,(hole.bottom+hole.top)*.5)
        axis=((q[0]-centre[0])/.3,(q[2]-centre[2])/.3)
        local={'front':(0.,1.),'back':(0.,-1.),'left':(1.,0.),'right':(-1.,0.)}[hole.side]
        end=d.point(local[0],0,local[1]); inward=(end[0]-d.x,end[2]-d.z)
        yaw=math.radians(cfg.get('skew',0.)); pitch=math.radians(cfg.get('elevation',42.))
        ray=(math.cos(pitch)*(inward[0]*math.cos(yaw)+axis[0]*math.sin(yaw)),
             -math.sin(pitch),
             math.cos(pitch)*(inward[1]*math.cos(yaw)+axis[1]*math.sin(yaw)))
        output.append(dict(id=cfg['id'],host=d.source['id'],center=centre,ray=ray,inward=inward,
            axis=axis,half=(hole.width*.5,(hole.top-hole.bottom)*.5),origin=(d.x,d.floor,d.z),
            extents=(d.hw,d.height,d.hd),right=(math.cos(d.yaw),math.sin(d.yaw)),
            power=cfg.get('intensity',.5),softness=cfg.get('softness',.14),
            color=colour(cfg.get('color','#dadacf'))))
    return output


def uses_layout(data):
    return bool(data.get('window_lights') or any(o.get('room_anchor') for o in data.get('objects',())))


def validate_view(shot,world):
    cfg=shot['set_view']
    objects=world.objects
    cast={a['id'] for a in shot['actors']}
    keys=(cfg['near'],cfg['attention'],cfg['deep'])
    if len(set(keys))!=3 or keys[0] not in objects or keys[2] not in objects or keys[1] not in set(objects)|cast:
        raise ValueError(f"{shot['id']}.set_view: provide distinct existing foreground and background props plus an attention prop or actor")


def audit(project,cast,worlds,treat):
    from .zoom import view
    wlist={};warnings=[]; report=[];elapsed=0.
    def measure(world,row,actors,c,t,now):
        ids=[row[k] for k in ('near','attention','deep')]
        out=[]
        for id in ids:
            o=world.objects.get(id)
            if o and o['kind']=='authored':pt=composition.anchor(world,o,None,now)
            elif o:
                x,z=o['at']
                pt=(x,world.path_support((x,z))+o.get('height',1.5)*.63,z)
            else:
                x,z=motion.sample(actors[id]['path'],t,'at')
                pt=(x,world.path_support((x,z))+cast[id]['height']*.72,z)
            xy=c.point(pt)
            out.append(dict(id=id,depth=round(c.depth(pt),3),
                frame=None if xy is None else [round(xy[0]/c.width,3),round(xy[1]/c.height,3)]))
        return out
    for shot in treat['shots']:
        cfg=shot.get('set_view');d=shot['duration']
        if cfg:
            if shot['world'] not in wlist:
                from .world import World
                wlist[shot['world']]=World(worlds[shot['world']])
            w=wlist[shot['world']];validate_view(shot,w)
            actors={a['id']:a for a in shot['actors']}
            t=d*cfg.get('sample',.50)
            c=view(450,800,shot,t,w,cast,elapsed+t)
            marks=measure(w,cfg,actors,c,t,elapsed+t)
            depth=[m['depth'] for m in marks];frame=marks[1]['frame']
            flags=[]
            if min(depth)<=c.near or not depth[0]+.22<depth[1]<depth[2]-.22:
                flags.append(('SET_DEPTH_ORDER','The chosen anchors are not clearly near → attention → behind at the selected frame.'))
            if frame is None or any(p<.035 or p>.965 for p in frame):
                flags.append(('SET_ATTENTION_FRAME','The attention anchor is outside portrait action-safe framing at the selected frame.'))
            warnings.extend(dict(shot=shot['id'],code=key,message=msg) for key,msg in flags)
            report.append(dict(shot=shot['id'],time=round(elapsed+t,3),intent=cfg['why'],anchors=marks))
        elapsed+=round(d*project['fps'])/project['fps']
    return warnings,report
