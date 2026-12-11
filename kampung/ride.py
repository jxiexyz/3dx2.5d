"""Drive locally authored rideable components and an illustrated rider from one clock."""
from math import dist, sin, cos, pi, tau, degrees
from . import composition, facing, poses
from .motion import sample, distance, ease, clamp

ROLES=('seat','hand_left','hand_right','foot_left','foot_right')
ARM=.018
FOOT=.025


def _heading(keys,t):
    if t<=keys[0]['t']:return keys[0]['heading']
    for a,b in zip(keys,keys[1:]):
        if t<=b['t']:
            q=ease((t-a['t'])/(b['t']-a['t']),b.get('ease','linear'))
            return facing.wrap(a['heading']+facing.wrap(b['heading']-a['heading'])*q)
    return keys[-1]['heading']


def _socket(table,name,label):
    try:return table[name]['at']
    except KeyError as exc:raise ValueError(f'{label}: unknown measured component socket {name}') from exc


class Track:
    def __init__(self,treat,fps,raw,cast):
        from .cut_sound import clock
        self.index,frames=clock(treat['shots'],fps)
        self.total=frames/fps
        self.fps=fps; self.rows={}
        occupied=set();self.cast=cast
        used_props={(r['world'],r['prop']) for r in treat.get('continuity',{}).get('props',())}
        for row in treat.get('rides',()):
            key=row['world'],row['object'];who=row['actor']; label='/'.join(key)
            if (key in self.rows or key in used_props or who in occupied
                    or row['world'] not in raw or cast.get(who,{}).get('rig')!='illustrated'):
                raise ValueError(f'{label}: one separate vehicle and one illustrated rider; no prop-track overlap')
            occupied.add(who)
            obj=next((q for q in raw[key[0]].get('objects',()) if q['id']==key[1]),None)
            if (not obj or obj['kind']!='authored' or '_component' not in obj or obj.get('room_anchor')
                    or obj.get('lift',0.) or any(p.get('turn') or p.get('offset_keys') for p in obj['parts'])):
                raise ValueError(f'{label}: place a rigid, unlifted episode-local component with named sockets')
            table=obj['_component']['sockets']
            names=list(row['mounts'].values())+row['ground']
            if len(names)!=len(set(names)):
                raise ValueError(f'{label}: seat, grips, pegs and ground marks must be distinct sockets')
            mount={role:_socket(table,row['mounts'][role],label) for role in ROLES}
            ground=[_socket(table,k,label) for k in row['ground']]
            if not (mount['hand_left'][0]<mount['hand_right'][0] and mount['foot_left'][0]<mount['foot_right'][0]
                    and all(g[1]*obj.get('scale',1.)<.035 for g in ground)
                    and all(mount[role][1]<mount['seat'][1] for role in ('foot_left','foot_right'))):
                raise ValueError(f'{label}: use local +Z forward, left/right sockets and physical ground marks')
            keys=row['route'];start,end=row['board']
            first=keys[0]
            if (first['t']!=0 or dist(first['at'],obj['at'])>.002
                    or abs(facing.wrap(first['heading']+obj.get('yaw',0.)))>.05
                    or not 0.<=start<end<=self.total or not .60<=end-start<=1.80
                    or keys[-1]['t']>self.total+1.e-6):
                raise ValueError(f'{label}: route starts at the placed origin/yaw; use a 0.6–1.8 s boarding window')
            if any(b['t']-a['t']<.10 or b.get('ease')=='hold' for a,b in zip(keys,keys[1:])):
                raise ValueError(f'{label}: use ordered route keys at least .10 s apart without hard jumps')
            if any((dist(a['at'],b['at'])>.002 or abs(facing.wrap(b['heading']-a['heading']))>.1) and a['t']<end-1.e-6
                   for a,b in zip(keys,keys[1:])):
                raise ValueError(f'{label}: park through the entire boarding window')
            wheel_parts=set();wheels={}
            for roll in row.get('wheels',()):
                if set(roll['parts']) & wheel_parts:
                    raise ValueError(f'{label}: each wheel part has only one axle')
                for part in roll['parts']:
                    if part not in {x['id'] for x in obj['parts']}:
                        raise ValueError(f'{label}: wheel references unknown measured part {part}')
                    wheels[part]=(roll['pivot'],roll['radius_m'])
                wheel_parts.update(roll['parts'])
            self.rows[key]=dict(row,obj=obj,mount=mount,ground_mark=ground,wheel_parts=wheels)

    def _vehicle(self,row,world,e):
        keys=row['route']; x,z=sample(keys,e,'at'); heading=_heading(keys,e)
        ship={**row['obj'],'at':(x,z),'yaw':-heading,
              '_world_origin':(x,world.path_support((x,z),continuous=True),z)}
        if row['wheel_parts']:
            d=distance(keys,e);parts=[]
            for part in ship['parts']:
                what=row['wheel_parts'].get(part['id'])
                if what:
                    pivot,r=what
                    part={**part,'axis':'x','pivot':pivot,'turn':[dict(t=0.,deg=degrees(d/(r*ship.get('scale',1.))))]}
                parts.append(part)
            ship['parts']=parts
        return ship,heading

    def sample(self,world,shot,t,e):
        moved={};actor_data={};handles={}
        for (wid,id),row in self.rows.items():
            if wid!=world.data['id']:continue
            ship,heading=self._vehicle(row,world,e)
            moved[id]=ship
            start,end=row['board']
            who=row['actor']
            actor=next((a for a in shot['actors'] if a['id']==who),None)
            if actor is None:continue
            ground=[composition.transform(world,ship,q) for q in row['ground_mark']]
            actor_data[who]={**actor,'_ride_ground':ground}
            if e<start:continue
            points={k:composition.transform(world,ship,p) for k,p in row['mount'].items()}
            q=clamp((e-start)/(end-start))
            # After seating, the neutral art bind uses the actual vehicle's
            # position (including on a reverse), never the original standing mark.
            effective={**actor_data[who],'_mount':dict(points=points,heading=heading,u=q,
                                             lean=row.get('lean',.10))}
            if q>=1.:
                effective.update(path=[dict(t=0.,at=list(points['seat'][::2]))],heading=heading)
            actor_data[who]=effective
            use=ease((q-.19)/.73,'smooth')
            if use>0.:
                handles[who]={0:(points['hand_left'],use),1:(points['hand_right'],use)}
        if actor_data:
            shot={**shot,'actors':[actor_data.get(a['id'],a) for a in shot['actors']]}
        return moved,shot,handles

    def report(self):
        return [dict(world=w,object=o,actor=q['actor'],board=q['board'],
                     mounts=q['mounts'],moving_parts=sorted(q['wheel_parts']))
                for (w,o),q in self.rows.items()]


def pose(m,design,actor):
    """Retarget seat and foot marks; the shared wrist IK owns the grips."""
    q=actor['_mount']; points=q['points']; start=m['hip']; f=facing.to_vector(q['heading'])
    right=(f[2],0.,-f[0]); h=design['height']; t=q['u']
    u=ease(t,'smooth')
    seat=points['seat']; pelvis=poses.V(seat,poses.up(.028*h))
    rise=sin(pi*u)*.07*h
    hip=poses.V(poses.lerp(start,pelvis,u),poses.up(rise))
    chest=poses.V(hip,poses.V(poses.up(.278*h),f,q['lean']*h))
    head=poses.V(chest,poses.up(.128*h))
    m.update(hip=hip,chest=poses.lerp(m['chest'],chest,u),head=poses.lerp(m['head'],head,u),
             f=poses.unit(poses.lerp(m['f'],f,u),f),r=right,drive=0.,staged_ride=True,
             planted=[False,False],contact='mount')
    # The far leg crosses first; the near foot stays at the same world mark
    # until the loading part of the mount. Passthrough is not a collision sim.
    side=poses.dot(poses.sub(start,seat),right)
    far=1 if side<=0 else 0
    for i,name in enumerate(('foot_left','foot_right')):
        side=(-1.,1.)[i]
        g=(ease((t-.10)/.79,'smooth') if i==far else ease((t-.48)/.52,'smooth'))
        old=tuple(m['feet'][i]); top=points[name]
        foot=poses.V(top,poses.up(.038*h))
        target=poses.V(poses.lerp(old,foot,g),poses.up(sin(pi*g)*h*(.39 if i==far else .10)))
        root=poses.lerp(m['hips'][i],poses.V(hip,right,side*.081*h),u)
        shoulder=poses.lerp(m['shoulders'][i],poses.V(m['chest'],right,side*.092*h),u)
        knee,ankle=poses.chain(root,target,.239*h,.222*h,poses.V(f,right,side*.63))
        m['hips'][i]=root;m['knees'][i]=knee;m['feet'][i]=ankle
        m['heel_y'][i]=ankle[1]-.038*h
        old_hand=m['hands'][i]
        elbow,wr=poses.chain(shoulder,old_hand,.158*h,.147*h,poses.V(poses.up(-1.),f,-.33))
        m['shoulders'][i]=shoulder;m['elbows'][i]=elbow;m['hands'][i]=wr
    return m


def contact_shadows(world,marks):
    """Grounded soft contact, independent of altered actor foot height."""
    for x,_,z in marks:
        y=world.path_support((x,z),continuous=True)
        loop=[]
        for i in range(16):
            phase=tau*i/16
            a,b=x+cos(phase)*.14,z+sin(phase)*.22
            Y=world.path_support((a,b),continuous=True)
            loop.append((a,min(y+.049,Y)+.009,b))
        yield dict(center=(x,y+.009,z),rim=loop,alpha=.39)


def verify(project,cast,worlds,treat):
    if not treat.get('rides'):return None
    if project.get('renderer')!='threejs':raise ValueError('rides need the native Three.js world')
    from .world import World
    from .camera import Camera
    from .character_art import joints
    from .hand_continuity import assign
    track=Track(treat,project['fps'],worlds,cast)
    spaces={k:World(worlds[k]) for k,_ in track.rows}
    all_used=set()
    for shot_id,(begin,count,shot) in track.index.items():
        wid=shot['world']
        if wid not in spaces:continue
        w=spaces[wid];fps=track.fps
        subset={oid:q for (k,oid),q in track.rows.items() if k==wid}
        for oid,row in subset.items():
            who=row['actor'];start,end=row['board']
            a=next((x for x in shot['actors'] if x['id']==who),None)
            if (begin+count-1)/fps>=start and (a is None or
                    a and ('heading' not in a or a.get('contact')!='terrain' or '_performance' in a or 'performance' in a
                           or any(ev['act'] not in ('idle','look','hold') for ev in a['acting']))
                    or any(k in shot for k in ('zoom','direction','take','pov','focus_depth'))):
                raise ValueError(f'{shot_id}/{oid}: stage the illustrated rider in keyed camera shots, with idle/look/hold and no other full-body pose')
            if any(g.get('socket',{}).get('object')==oid for by in shot['actors']
                   for g in by.get('gestures',())):
                raise ValueError(f'{shot_id}/{oid}: use the rider grips; external gestures on a moving vehicle are unsupported')
            if a and a.get('gestures'):
                raise ValueError(f'{shot_id}/{who}: ride owns both wrists; no concurrent wrist gesture')
            if any(q['owner']==who and q['mount'].endswith('_hand') for q in treat.get('carry_items',())) or (
                    any(any(k.get('holder',{}).get('actor')==who for k in q['keys'])
                        for q in treat.get('continuity',{}).get('props',()))):
                raise ValueError(f'{shot_id}/{who}: ride and hand carry cannot own the same wrists')
            if any(a0.get('by',{}).get('actor')==who for d in treat.get('doors',())
                    for a0 in d['actions'] if isinstance(a0.get('by'),dict)):
                raise ValueError(f'{shot_id}/{who}: ride conflicts with a door hand')
            if begin/fps<=start<=(begin+count-1)/fps and a:
                ship,heading=track._vehicle(row,w,start)
                seat=composition.transform(w,ship,row['mount']['seat'])
                pos=sample(a['path'],start-begin/fps,'at')
                f=facing.to_vector(heading);r=(f[2],0.,-f[0])
                ofs=poses.sub((pos[0],seat[1],pos[1]),seat)
                if not (.27<=abs(poses.dot(ofs,r))<=.73 and abs(poses.dot(ofs,f))<=.35):
                    raise ValueError(f'{shot_id}/{who}: begin boarding alongside the parked seat')
                if end>(begin+count-1)/fps:
                    raise ValueError(f'{shot_id}/{who}: show boarding before cutting to the next shot')
                if abs(facing.wrap(a['heading']-heading))>25 or any(
                        dist(pos,sample(a['path'],q,'at'))>.015
                        for q in [end-begin/fps,*[k['t'] for k in a['path']
                                                 if start-begin/fps<k['t']<end-begin/fps]]):
                    raise ValueError(f'{shot_id}/{who}: hold a planted boarding mark aligned with the parked vehicle')
                all_used.add((wid,oid))
        for i in range(count):
            t=i/fps;e=(begin+i)/fps
            moved,staged,contacts=track.sample(w,shot,t,e)
            for id,row in subset.items():
                ship=moved[id]; prior,_=track._vehicle(row,w,max(0.,e-1/fps))
                vel=poses.sub(ship['_world_origin'],prior['_world_origin'])
                speed=dist(ship['at'],prior['at'])*fps
                if speed>12. or (speed>.25 and abs(facing.wrap(
                        facing.from_vector(vel[0],vel[2])+ship['yaw']))>46.):
                    raise ValueError(f'{shot_id}/{id}: use continuous forward motion along the authored heading')
                if dist(ship['_world_origin'],prior['_world_origin'])>.04+12./fps or abs(vel[1])>.06:
                    raise ValueError(f'{shot_id}/{id}: route support jumps vertically; avoid stairs, cliffs or ride a continuous road')
                for q in row['ground_mark']:
                    x,y,z=composition.transform(w,ship,q)
                    if (max(abs(x),abs(z))>w.data.get('extent',75.) or
                            w.landform and w.landform.wet((x,z)) and not (
                            w.landform.bridge and w.landform.bridge.support((x,z)) is not None) or
                            abs(y-w.path_support((x,z),continuous=True))>.046 or
                            any(deck.inside((x,y+.65,z)) for deck in w.decks)):
                        raise ValueError(f'{shot_id}/{id}: route ground marks must remain on a clear, supported road')
                a=next((v for v in staged['actors'] if v['id']==row['actor'] and '_mount' in v),None)
                if not a or e<row['board'][1]-1.e-6:continue
                c=Camera.at(1080,1920,shot['camera'],t)
                m,_,_=joints(w,cast[a['id']],a,t,c)
                con=contacts.get(a['id'],{})
                assign(m,m['height'],con)
                if any(dist(m['hands'][j],z)>ARM for j,(z,_) in con.items()):
                    raise ValueError(f'{shot_id}/{id}: mounted handle is out of reachable arm length')
                for j,role in enumerate(('foot_left','foot_right')):
                    ankle=m['feet'][j]; sole=(ankle[0],m['heel_y'][j],ankle[2])
                    if dist(sole,a['_mount']['points'][role])>FOOT:
                        raise ValueError(f'{shot_id}/{id}: mounted footrest is out of reachable leg length')
    if len(all_used)!=len(track.rows):raise ValueError('rides: boarding must begin in visible picture')
    return track
