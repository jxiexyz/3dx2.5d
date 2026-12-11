"""Functional scene evidence on real authored geometry, separate from dress generation."""
from math import floor

from . import composition, set_life
from .three_ground import area, cross, intersect
from .three_settlement import road_panels
from .stilt_stage import Deck

BUILDINGS={'house','neighbor_house','stilt_house','bilik_house','timber_house'}
FURNITURE={'bench','chair','bed'}


def check(world):
    cfg=world.get('set_activity')
    if not cfg:return
    label=f"{world['id']}.set_activity"
    authored={x['id']:x for x in world.get('objects',())}
    ids=set();marks=set()
    if not cfg['use'].strip():raise ValueError(f'{label}: describe how the place is used')
    for group in cfg['groups']:
        gid=group['id']
        if gid in ids or not group['function'].strip():
            raise ValueError(f'{label}: use unique group IDs and describe each real function')
        ids.add(gid)
        for row in group['evidence']:
            target=authored.get(row['object'])
            part=row.get('part')
            if not target or target['kind'] not in {'authored',*BUILDINGS,*FURNITURE}:
                raise ValueError(f'{label}/{gid}: reference actual place geometry or a component placement')
            if part and (target['kind']!='authored' or part not in {p['id'] for p in target['parts']}):
                raise ValueError(f'{label}/{gid}: unknown named part {part!r} of {row["object"]}')
            ref=(row['object'],part)
            if ref in marks or (part is None and any(o==ref[0] for o,p in marks)) or (ref[0],None) in marks:
                raise ValueError(f'{label}/{gid}: a geometry piece cannot be counted as two separate functions; use distinct parts')
            marks.add(ref)
    paths={q['id'] for q in world.get('paths',())}
    if set(cfg.get('keep_clear',()))-paths:
        raise ValueError(f'{label}: keep_clear requires actual path IDs in this world')


def check_view(shot,world,fps):
    row=shot.get('activity_view')
    if not row:return
    groups={g['id'] for g in world.get('set_activity',{}).get('groups',())}
    if shot['type']=='black' or set(row['expects'])-groups or not row['why'].strip():
        raise ValueError(f"{shot['id']}.activity_view: select real set_activity groups in this picture’s world")

    times=[moment_frame(m['t'],fps) for m in row.get('moments',())]
    if (any(b<=a for a,b in zip(times,times[1:])) or
            any(i>=round(shot['duration']*fps) for i in times) or
            any(not m['why'].strip() for m in row.get('moments',()))):
        raise ValueError(f"{shot['id']}.activity_view.moments: use distinct ordered on-shot frame times and a reason for each")


def _block(to_world, w, h, d, y=0.):
    return [to_world(x,v,z) for x in (-w*.5,w*.5) for z in (-d*.5,d*.5) for v in (y,y+h)]


def moment_frame(t,fps):
    return floor(t*fps+.5)


def geometry(world,row,elapsed):
    """Measured sampled parts or conservative bounds of existing standard builders."""
    obj=world.objects[row['object']]
    name=obj['id'];kind=obj['kind'];part=row.get('part')
    if kind=='authored':
        for p in obj['parts']:
            if not part or p['id']==part:
                yield [composition.transform(world,obj,pt,p,elapsed) for pt in composition.source_points(p)]
    elif kind=='neighbor_house':
        n=world.neighbors[name]
        yield _block(n.point,n.hw*2,n.height+n.rise,n.hd*2)
    elif kind in {'timber_house','bilik_house','stilt_house'}:
        d=next(q for q in world.decks if q.source['id']==name)
        yield _block(d.point,d.hw*2,d.height+.65,d.hd*2,d.floor)
    else:
        x,z=obj['at'];y=world.path_support((x,z))
        w,d,h=obj.get('dimensions',(3.5,2.6,2.45) if kind=='house' else (.6,.6,.6))
        def origin(a,b,c):
            u,v,s=composition.rotate(a,b,c,obj.get('yaw',0.))
            return x+u,y+v,z+s
        yield _block(origin,w,h+(w*.27 if kind=='house' else 0.),d,obj.get('rise',0.) if kind=='house' else 0.)


def _hull(xs):
    def half(points):
        out=[]
        for pt in points:
            while len(out)>1 and cross(*out[-2:],pt)<=1e-9:out.pop()
            out.append(pt)
        return out
    p=sorted(set(xs))
    return (*half(p)[:-1],*half(reversed(p))[:-1]) if len(p)>2 else ()


def _screen(world,row,c,elapsed):
    cloud=[pt for part in geometry(world,row,elapsed) for pt in part]
    pts=[xy for p in cloud if (xy:=c.point(p)) is not None]
    name=row['object']+(f".{row['part']}" if 'part' in row else '')
    if not pts:return dict(evidence=name,candidate=False,depth_m=None,frame_px=None)
    x,y=zip(*pts);l,t,r,b=min(x),min(y),max(x),max(y)
    w,h=r-l,b-t
    W=max(0.,min(c.width-8,r)-max(8.,l));H=max(0.,min(c.height-8,b)-max(8.,t))
    coverage=W*H/max(1.,w*h)
    z=sorted(c.depth(q) for q in cloud)
    return dict(evidence=name,candidate=W>=12. and H>=12. and coverage>=.46,
        depth_m=round(z[len(z)//2],2),frame_px=[round(v) for v in (l,t,r,b)],
        inside_fraction=round(coverage,2))


def _blockers(world,groups,elapsed):
    # Evidence can name a small plate, but a protected lane must test the
    # actual assembly around it: legs, stands, front rails and low awnings.
    marks=dict.fromkeys(m['object'] for g in groups for m in g['evidence']
                        if world.objects[m['object']]['kind']=='authored')
    lanes={a['id']:a for a in world.data.get('paths',())}
    out=[]
    for key in world.data['set_activity'].get('keep_clear',()):
        route=lanes[key]
        panels=world.paving[key].cells if key in world.paving else tuple(road_panels(route,0.))
        for name in marks:
            for part in world.objects[name]['parts']:
                pts,=geometry(world,dict(object=name,part=part['id']),elapsed)
                if not (hull:=_hull([(x,z) for x,_,z in pts])):continue
                a,b=min(p[1] for p in pts),max(p[1] for p in pts)
                for cell in panels:
                    hit=intersect(hull,cell)
                    if abs(area(hit))<.014:continue
                    center=tuple(sum(q[i] for q in hit)/len(hit) for i in (0,1))
                    ground=world.path_support(center)
                    if b>ground+.09 and a<ground+2.04:
                        out.append(dict(path=key,object=name,part=part['id'],xz=[round(k,3) for k in center]))
                        break
                else:continue
                break
    return out


def audit(project,cast,worlds,treatment):
    from .world import World
    from .zoom import view
    warns=[];views=[];known={};elapsed=0.;by_world={}
    for s in treatment['shots']:
        d=s['duration'];wid=s['world']
        cfg=worlds[wid].get('set_activity')
        authored=s.get('activity_view')
        if cfg and authored:
            if wid not in known:known[wid]=World(worlds[wid])
            w=known[wid]
            t=min(d-1/project['fps'],d*authored.get('sample',.5));t=max(0.,t)
            now=elapsed+t
            c=view(450,800,s,t,w,cast,now)
            groups=[]
            for g in cfg['groups']:
                if g['id'] not in authored['expects']:continue
                rows=[_screen(w,q,c,now) for q in g['evidence']]
                if not any(r['candidate'] for r in rows):
                    warns.append(dict(shot=s['id'],code='ACTIVITY_EVIDENCE_OUT_OF_FRAME',
                        message=f"{g['id']} ({g['function']}): no marked geometry is large and sufficiently in frame at the cue. Reframe, reposition the evidence, or declare a different shot intent."))
                groups.append(dict(id=g['id'],function=g['function'],evidence=rows))
            report=dict(shot=s['id'],world=wid,t=round(t,3),episode_t=round(now,3),why=authored['why'],groups=groups)
            marks=authored.get('moments',())
            if 'life' in cfg or marks:
                report['moments']=[]
                for mark in marks:
                    q=moment_frame(mark['t'],project['fps'])/project['fps']
                    tc=elapsed+q
                    lens=view(450,800,s,q,w,cast,tc)
                    report['moments'].append(dict(t=q,episode_t=tc,why=mark['why'],
                        evidence=[_screen(w,r,lens,tc) for g in cfg['groups']
                                  if g['id'] in authored['expects'] for r in g['evidence']],
                        residents=set_life.evidence(w,lens,tc,cast)))
                    by_world.setdefault(wid,[]).append(tc)
                if 'life' in cfg:
                    report['life']=dict(condition=cfg['life']['condition'],why=cfg['life']['why'],
                                        residents=set_life.evidence(w,c,now,cast))
            views.append(report)
            by_world.setdefault(wid,[]).append(now)
        elapsed+=round(d*project['fps'])/project['fps']
    circulation=[]
    for id,raw in worlds.items():
        cfg=raw.get('set_activity')
        if not cfg:continue
        if id not in known:known[id]=World(raw)
        stops=set()
        for now in by_world.get(id,[0.]):
            for row in _blockers(known[id],cfg['groups'],now):
                key=(row['path'],row['object'],row['part'])
                if key in stops:continue
                stops.add(key)
                warns.append(dict(shot=id,code='ACTIVITY_ACCESS_BLOCKED',
                    message=f"{row['object']}.{row['part']}: crosses clear path {row['path']!r} near {row['xz']} at episode second {now:.2f}. Reposition the piece or author a valid route."))
                circulation.append(dict(world=id,t=round(now,3),**row))
    return warns,dict(views=views,circulation=circulation) if any(w.get('set_activity') for w in worlds.values()) else None
