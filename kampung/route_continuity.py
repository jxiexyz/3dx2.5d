"""Explicit in-world continuations and butt junctions for native metric paths."""
from math import dist

from . import bilik,place


def opted(scene):
    return any(p.get('endings') for p in scene.get('paths',()))


def expand(data):
    """Copy only authored extensions; the authored source is never mutated."""
    if not opted(data):return data
    paths=[]
    for r in data['paths']:
        ends=r.get('endings',{})
        if not ends:
            paths.append(r)
            continue
        if not (r.get('worn') or 'paving' in r):
            raise ValueError(f"{data['id']}/{r['id']}: path endings require native worn or paving geometry")
        def via(side):
            m=ends.get(side,{})
            return [*m.get('via',())] if m.get('kind')=='continue' else []
        paths.append({**r,'points':[*reversed(via('start')),*r['points'],*via('end')]})
    return {**data,'paths':paths}


def edge(route,side):
    area=route.cells[0] if side=='start' else route.cells[-1]
    return tuple(area[:2] if side=='start' else area[-2:])


def _closest(p,a,b):
    dx,dz=b[0]-a[0],b[1]-a[1];size=dx*dx+dz*dz
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/size)) if size else 0.
    return a[0]+t*dx,a[1]+t*dz


def joins(world):
    layout=world.paving
    for r in layout.values():
        for side,e in r.spec.get('endings',{}).items():
            if e['kind']!='join':continue
            target=layout.get(e['route'])
            ctx=f"{world.data['id']}/{r.spec['id']}.endings.{side}"
            if target is None or target is r:
                raise ValueError(f'{ctx}: join must name a different authored native route')
            end=edge(r,side)
            # Connect to the full-width side or end edge of one real target
            # slab. An overlap is not an intersection substitute.
            borders=[edge(target,'start'),edge(target,'end')]
            for cell in target.cells:
                borders.extend(((cell[1],cell[2]),(cell[3],cell[0])))
            m=tuple((q+z)*.5 for q,z in zip(*end))
            probes=[end[0],m,end[1]]
            valid=[(a,b) for a,b in borders if all(dist(q,_closest(q,a,b))<=.020 for q in probes)]
            if not valid:
                raise ValueError(f'{ctx}: meet a real route edge with both corners (within 2 cm); do not leave a gap or make overlapping layers')
            for a,b in valid:
                heights=[(r.support(q),target.support(_closest(q,a,b))) for q in probes]
                if all(u is not None and v is not None and abs(u-v)<.034 for u,v in heights):break
            else:raise ValueError(f'{ctx}: the two joined surfaces have an abrupt step; match dry grade and tread height')


def _blocked(world,eye,mark):
    from .landform import points
    # Bounded samples for solid neighbor volume and triangulated terrain. No
    # guess that a tint, fog or distant tree photo is an occluder.
    for q in points(eye,mark,.27):
        if dist(q,eye)<.14 or dist(q,mark)<.18:continue
        x,y,z=q
        if world.landform and world.landform.terrain and world.landform.base((x,z))>y+.055:
            return True
        for h in world.neighbors.values():
            if h.floor+.025<y<h.floor+h.height-.035 and place.contains(h.occupied,(x,z)):
                return True
        for tree in world.old_trees.values():
            base=tree.base
            if base[1]+.09<y<base[1]+1.20 and dist((x,z),base[::2])<tree.r*.76:
                return True
    for deck in world.decks:
        if deck.source['kind'] not in ('bilik_house','timber_house'):continue
        holes=bilik.openings(deck)
        for side,u,h in bilik.crossings(deck,eye,mark):
            if .035<h<deck.height-.035 and not any(o.side==side and o.open and o.contains(u,h,.028) for o in holes):
                return True
    return False


def visible_cut(world,route,side,c):
    a,b=edge(route,side)
    for f in (.09,.50,.91):
        x,z=(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
        y=world.path_support((x,z))+.025
        q=x,y,z
        xy=c.point(q)
        px=c.pixels(q)
        if xy and px and px*route.width>=9. and 3<=xy[0]<=c.width-3 and 3<=xy[1]<=c.height-3:
            if not _blocked(world,c.eye,q):return True
    return False


def audit(project,cast,worlds,treatment):
    from .world import World
    from .zoom import view
    reports=[];warn=[];world_cache={};elapsed=0.
    for shot in treatment['shots']:
        d=shot['duration'];wid=shot['world']
        if shot['type']!='black' and opted(worlds[wid]):
            if wid not in world_cache:world_cache[wid]=World(worlds[wid])
            w=world_cache[wid]
            for id,route in w.paving.items():
                for side,hint in route.spec.get('endings',{}).items():
                    cuts=[]
                    if hint['kind']=='continue':
                        for f in (.12,.49,.86):
                            t=d*f
                            c=view(450,800,shot,t,w,cast,elapsed+t)
                            if visible_cut(w,route,side,c):cuts.append(round(elapsed+t,3))
                    if cuts:
                        warn.append(dict(shot=shot['id'],code='ROUTE_CONTINUATION_VISIBLE',
                                message=f"{id}/{side}: an intended continuation still ends in view at {cuts[0]:.2f}s. Extend/bend it through the actual location, join a route or frame an intentional ending."))
                    reports.append(dict(shot=shot['id'],route=id,side=side,intent=hint['kind'],
                        why=hint['why'],visible_cuts=cuts,endpoint=list(route.centres[0 if side=='start' else -1])))
        elapsed+=round(d*project['fps'])/project['fps']
    return warn,reports
