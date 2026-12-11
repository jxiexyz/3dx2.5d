"""World-space authored prop tracks with one owner and physically shared grip points."""
from bisect import bisect_right
from collections import defaultdict
from math import dist
from . import composition, poses
from .motion import ease

BLEND=.22
CONTACT_TOLERANCE=.018
MAX_TRAVEL=2.2
FOLLOW_BLEND=.36
SIDES={'left':0,'right':1}


def assign(m,h,contacts):
    """Final wrist used by the rendered sleeve/hand; lengths are never stretched."""
    for i,(target,weight) in contacts.items():
        shoulder=m['shoulders'][i]
        desired=poses.lerp(m['hands'][i],target,weight)
        baseline=poses.sub(m['elbows'][i],shoulder)
        ray=poses.unit(poses.sub(desired,shoulder))
        if poses.norm(poses.V(baseline,ray,-poses.dot(baseline,ray)))<.03:
            baseline=poses.V((0.,-1.,0.),m['f'],-.45)
        m['elbows'][i],m['hands'][i]=poses.chain(shoulder,desired,h*.158,h*.147,baseline)
    return m


def _z(o):
    return min(q[1]*o.get('scale',1.) for p in o['parts'] for q in composition.source_points(p))


def _pairs(track):
    return zip(track['keys'],track['keys'][1:])


class Track:
    def __init__(self,treat,fps,worlds,cast=None):
        from .cut_sound import clock
        self.fps=fps;self.cast=cast or {}
        self.index,self.end=clock(treat['shots'],fps)
        self.tracks={}
        for row in treat.get('continuity',{}).get('props',()):
            key=(row['world'],row['prop'])
            m=f"contact {key[0]}/{key[1]}"
            if key in self.tracks or row['world'] not in worlds:
                raise ValueError(f'{m}: duplicate prop track or unknown world')
            world=worlds[row['world']]
            ob=next((o for o in world.get('objects',()) if o['id']==row['prop']),None)
            if ob is None or ob['kind']!='authored':
                raise ValueError(f'{m}: staged prop must be an authored world object')
            if ob.get('room_anchor'):
                raise ValueError(f'{m}: fixed room_anchor dressing cannot also be a carried prop; author a separate world-space movable item')
            if any(p.get('turn') or p.get('offset_keys') for p in ob['parts']):
                raise ValueError(f'{m}: moving parts are not supported by fixed-grip tracks')
            grips={}
            for g in row['grips']:
                if 'socket' in g:
                    keypoint=ob.get('_component',{}).get('sockets',{}).get(g['socket'])
                    if not keypoint:raise ValueError(f'{m}: unknown named grip socket {g["socket"]}')
                    grips[g['id']]=tuple(keypoint['at'])
                else:grips[g['id']]=tuple(g['at'])
            xyz=[q for p in ob['parts'] for q in composition.source_points(p)]
            if len(grips)!=len(row['grips']) or any(
                any(g[j]<min(p[j] for p in xyz)-.025 or g[j]>max(p[j] for p in xyz)+.025 for j in range(3))
                for g in grips.values()):
                raise ValueError(f'{m}: grip must be unique and on the authored object’s bounds')
            keys=[]; prev=-1
            first_shot=next((s for s in treat['shots'] if s['world']==key[0]),None)
            if first_shot is None:raise ValueError(f'{m}: this prop world has no shots')
            origin_index=self.index[first_shot['id']][0]
            for k in row['keys']:
                if k['shot'] not in self.index:
                    raise ValueError(f'{m}: unknown contact key shot {k["shot"]}')
                begin,frames,s=self.index[k['shot']]
                f=round(k['t']*fps)
                if s['world']!=row['world'] or not 0<=f<frames or abs(f/fps-k['t'])>1e-5:
                    raise ValueError(f'{m}: key must name a rendered frame in this world; use t=0 on the next shot, not the previous end')
                absolute=begin+f
                if absolute<=prev or not keys and absolute!=origin_index:
                    raise ValueError(f'{m}: keys must rise in actual edit order and begin on the first frame of this world')
                if ('rest' in k)==('holder' in k):
                    raise ValueError(f'{m}: declare exactly one holder or resting support at every key')
                if 'holder' in k and k['holder']['grip'] not in grips:
                    raise ValueError(f'{m}: holder references an unknown grip')
                keys.append({**k,'frame':absolute,'at':tuple(k['at'])});prev=absolute
            item={**row,'keys':keys,'grips':grips,'object':ob,'frames':[k['frame'] for k in keys]}
            if row.get('driver')!='hand' and {'carry_height','carry_blend'}&row.keys():
                raise ValueError(f'{m}: carry height/blend require hand drive')
            if row.get('driver')=='hand':
                if not (len(keys) in (2,3) and 'rest' in keys[0] and 'holder' in keys[1]
                        and (len(keys)==2 or 'rest' in keys[2])):
                    raise ValueError(f'{m}: hand drive uses rest → one hand → optional rest; use keyed props for handoffs')
                window=row.get('carry_blend',FOLLOW_BLEND)
                if (keys[1]['frame']-keys[0]['frame'])/fps<BLEND or (
                        len(keys)==3 and (keys[2]['frame']-keys[1]['frame'])/fps<window*2.):
                    raise ValueError(f'{m}: leave room for the reach and release blend')
                if dist(keys[0]['at'],keys[1]['at'])>1.e-5:
                    raise ValueError(f'{m}: pickup begins at the same contact on the resting prop')
                if not all('heading' in a for _,_,s in self.index.values() for a in s['actors']
                           if a['id']==keys[1]['holder']['actor']):
                    raise ValueError(f'{m}: hand drive needs explicit heading for the holder')
                for _,(start,_,shown) in self.index.items():
                    final=(keys[2]['frame'] if len(keys)==3 else self.end)
                    if keys[1]['frame']<start<final and shown['world']!=key[0]:
                        raise ValueError(f'{m}: hand-driven ownership cannot cross into another world')
                self.tracks[key]=item
                continue
            for a,b in _pairs(item):
                shift=dist(a['at'],b['at'])
                if a.get('holder')!=b.get('holder') and shift>1.e-5:
                    raise ValueError(f'{m}: pickup/handoff/release changes owner at the same position; add a carry key before changing state')
                if 'rest' in a and (shift>1.e-5 or 'rest' in b and b['rest']!=a['rest']):
                    raise ValueError(f'{m}: a resting prop cannot slide or change support without a hand')
                if shift/((b['frame']-a['frame'])/fps)>MAX_TRAVEL:
                    raise ValueError(f'{m}: prop movement is too fast; use enough frames instead of a teleport')
                if a['shot']!=b['shot'] and shift>1e-5:
                    ids=list(self.index)
                    aa=ids.index(a['shot']);bb=ids.index(b['shot'])
                    if any(self.index[sk][2]['world']!=key[0] for sk in ids[aa:bb+1]):
                        raise ValueError(f'{m}: cross-world transport is unsupported; use a new world prop with a documented story transfer')
            self.tracks[key]=item

    def _state(self,row,n):
        i=max(0,bisect_right(row['frames'],n+1.e-6)-1)
        a=row['keys'][i]
        at=a['at']
        if row.get('driver')!='hand' and i+1<len(row['keys']):
            b=row['keys'][i+1]
            u=(n-a['frame'])/(b['frame']-a['frame'])
            at=poses.lerp(at,b['at'],ease(u,b.get('ease','smooth')))
        return i,a,at

    def _follow(self,row,actor,shot,world,elapsed,i,a):
        # Unconstrained pose -> comfortable carry wrist -> verify IK -> move the
        # actual world component by the inverse contact offset. No camera-space
        # stamp and no second, conflicting pose solve for the prop.
        from .camera import Camera
        from .character_art import joints
        start=self.index[shot['id']][0]/self.fps
        local=elapsed-start
        look=self.cast.get(actor['id'])
        if not look:raise ValueError(f'{shot["id"]}: hand drive needs the holder cast')
        c=Camera.at(1080,1920,shot['camera'],local)
        m,_,_=joints(world,look,actor,local,c)
        h=m['height']; side=SIDES[a['holder']['hand']]
        bias=poses.V(poses.V(poses.V(m['chest'],m['f'],.19*h),m['r'],(-1 if side==0 else 1)*.15*h),poses.up(row.get('carry_height',-.15)*h))
        dest=poses.lerp(m['hands'][side],bias,.98)
        local_grip=row['grips'][a['holder']['grip']]
        delta=composition.rotate(*(x*row['object'].get('scale',1.) for x in local_grip),row['object'].get('yaw',0.))
        at=a['frame']/self.fps
        weight=ease((elapsed-at)/row.get('carry_blend',FOLLOW_BLEND),'smooth')
        dest=poses.lerp(poses.V(a['at'],delta),dest,weight)
        if i+1<len(row['keys']):
            release=row['keys'][i+1]
            weight=1.-ease((release['frame']/self.fps-elapsed)/row.get('carry_blend',FOLLOW_BLEND),'smooth')
            if weight>0.:dest=poses.lerp(dest,poses.V(release['at'],delta),weight)
        assign(m,h,{side:(dest,1.)})
        wrist=m['hands'][side]
        return poses.sub(wrist,delta)

    def sample(self,world,shot,elapsed):
        """Return mutable render copies of tracked props and hand constraints in XYZ."""
        n=elapsed*self.fps; visibility={a['id']:a for a in shot['actors']}
        out={};hands=defaultdict(dict)
        for (w,id),row in self.tracks.items():
            if w!=world.data['id']:continue
            i,a,at=self._state(row,n)
            if row.get('driver')=='hand' and 'holder' in a:
                who=a['holder']['actor']
                if who in visibility:at=self._follow(row,visibility[who],shot,world,elapsed,i,a)
            obj={**row['object'],'_world_origin':at,'at':(at[0],at[2])}
            out[id]=obj
            limits=row['keys']
            requests=[]
            if 'holder' in a:requests.append((a['holder'],1.))
            first=i
            while first and limits[first-1].get('holder')==a.get('holder'):first-=1
            if first:
                until=(n-limits[first]['frame'])/self.fps
                prior=limits[first-1].get('holder')
                if prior and until<BLEND:
                    requests.append((prior,1.-ease(until/BLEND,'smooth')))
            next_i=i+1
            while next_i<len(limits) and limits[next_i].get('holder')==a.get('holder'):next_i+=1
            if next_i<len(limits):
                until=(limits[next_i]['frame']-n)/self.fps
                near=limits[next_i].get('holder')
                if near and 0.<until<BLEND:
                    requests.append((near,1.-ease(until/BLEND,'smooth')))
            for occupant,weight in requests:
                who=occupant['actor']; hand=SIDES[occupant['hand']]
                if who not in visibility or weight<=1e-6:continue
                grip=composition.transform(world,obj,row['grips'][occupant['grip']],elapsed=elapsed)
                prior=hands[who].get(hand)
                if prior and prior[2]!=id:
                    raise ValueError(f'contact {shot["id"]}/{who}: one hand cannot grip two props at once')
                if prior and prior[1]>=weight:continue
                hands[who][hand]=(grip,weight,id)
        return out,{who:{k:(v[0],v[1]) for k,v in row.items()} for who,row in hands.items()}

    def report(self):
        return [dict(world=w,prop=prop,**({'driver':'hand'} if row.get('driver')=='hand' else {}),
          keys=[dict(shot=k['shot'],frame=k['frame'],at=k['at'],holder=k.get('holder'),support=k.get('rest'))
                for k in row['keys']]) for (w,prop),row in self.tracks.items()]


def _support_clear(world,row,at,stand):
    """Reject intersection with the two named box tops; not a scene collision sim."""
    rest=stand.get('rest',{})
    if rest.get('kind')!='box':return True
    part_owner=world.objects[rest['id']]
    support=next(q for q in part_owner['parts'] if q['id']==rest['part'])
    lo,hi=support['points'];s=part_owner.get('scale',1.)
    top=composition.transform(world,part_owner,(0.,hi[1],0.))[1]
    base=at[1]+_z(row['object'])
    if base>=top-.008:return True
    item={**row['object'],'_world_origin':at}
    origin=composition.transform(world,part_owner,(0.,0.,0.))
    angle=-part_owner.get('yaw',0.)
    pts=[composition.transform(world,item,q)
         for p in item['parts'] for q in composition.source_points(p)]
    bounds=[composition.rotate(x-origin[0],y-origin[1],z-origin[2],angle) for x,y,z in pts]
    if max(q[1] for q in bounds)<=lo[1]*s+.008:return True
    return any(max(q[i] for q in bounds)<=lo[i]*s+.008 or min(q[i] for q in bounds)>=hi[i]*s-.008
               for i in (0,2))


def verify(project,cast,worlds,treat):
    track=Track(treat,project['fps'],worlds,cast) if treat.get('continuity',{}).get('props') else None
    if track is None:return []
    from .character_art import joints
    from .world import World
    from .zoom import view
    spaces={}
    for (wid,ident),row in track.tracks.items():
        if wid not in spaces:spaces[wid]=World(worlds[wid])
        w=spaces[wid]; title=f'contact {wid}/{ident}'
        for k in row['keys']:
            if 'rest' not in k:continue
            rest=k['rest'];x,y,z=k['at'];offset=_z(row['object'])
            if rest['kind']=='ground':
                if set(rest)!={'kind'}:raise ValueError(f'{title}: ground support does not take object/part IDs')
                top=w.path_support((x,z))
                from .place import contains
                shelf=w.data.get('setting',{}).get('shelf')
                o={**row['object'],'_world_origin':k['at']}
                for part in o['parts']:
                    for q in composition.source_points(part):
                        a,b,d=composition.transform(w,o,q)
                        if b-y-offset>.012:continue
                        if abs(w.path_support((a,d))-top)>.023 or (
                           shelf and not contains(shelf['outline'],(a,d))):
                            raise ValueError(f'{title}: resting footprint leaves the same ground support')
            else:
                thing=w.objects.get(rest.get('id'))
                if (not thing or rest.get('id')==ident or (wid,rest.get('id')) in track.tracks
                    or thing.get('kind')!='authored'):
                    raise ValueError(f'{title}: support must be a different static authored box')
                part=next((p for p in thing['parts'] if p['id']==rest.get('part') and p['kind']=='box' and not p.get('turn')),None)
                if part is None:raise ValueError(f'{title}: name one fixed box part as a surface')
                lx,lz=x-thing['at'][0],z-thing['at'][1]
                xlocal,_,zlocal=composition.rotate(lx,0,lz,-thing.get('yaw',0.))
                sc=thing.get('scale',1.);lo,hi=part['points']
                local=(xlocal/sc,zlocal/sc)
                # All bottom footprint corners must be supported, not just the object center.
                supporting=[]
                for obpart in row['object']['parts']:
                    for px,py,pz in composition.source_points(obpart):
                        if abs(py*row['object'].get('scale',1.)-offset)>.012:continue
                        ox,_,oz=composition.rotate(px*row['object'].get('scale',1.),0,pz*row['object'].get('scale',1.),
                                                 row['object'].get('yaw',0.)-thing.get('yaw',0.))
                        supporting.append((local[0]+ox/sc,local[1]+oz/sc))
                if any(not lo[0]-.008<=a<=hi[0]+.008 or not lo[2]-.008<=b<=hi[2]+.008 for a,b in supporting):
                    raise ValueError(f'{title}: prop base footprint extends outside its declared box surface')
                top=composition.transform(w,thing,(0.,hi[1],0.))[1]
            if abs(y+offset-top)>.023:
                raise ValueError(f'{title}: prop bottom does not contact its declared support surface')
        for a,b in _pairs(row):
            old=a.get('holder');new=b.get('holder')
            if old and new and old!=new:
                at_shot=track.index[b['shot']][2]
                actors={x['id'] for x in at_shot['actors']}
                if {old['actor'],new['actor']}-actors or old['grip']==new['grip']:
                    raise ValueError(f'{title}: handoff needs both hand roles staged on the transfer frame and separate grips')
    continuity={}
    for shot_id,(start,count,s) in track.index.items():
        wid=s['world']
        if wid not in spaces:continue
        timed=[row for (w,_),row in track.tracks.items() if w==wid]
        if not timed:continue
        actors={a['id']:a for a in s['actors']}
        forbidden=[q.get('target',{}) for q in (s.get('zoom',{}),s.get('direction',{}))]
        if any(q.get('kind')=='prop' and (wid,q['id']) in track.tracks for q in forbidden):
            raise ValueError(f'contact {shot_id}: use keyed camera or a performer target for this tracked moving prop')
        w=spaces[wid]
        # Validate every actual occupied frame, with no camera-dependent wrists.
        for i in range(count):
            t=i/track.fps;elapsed=(start+i)/track.fps
            objects,hands=track.sample(w,s,elapsed)
            for row in timed:
                j,key,_=track._state(row,start+i)
                if row.get('driver')=='hand':
                    sample=objects[row['prop']]['_world_origin']; old=continuity.get((wid,row['prop']))
                    if old and old[0]==start+i-1 and dist(old[1],sample)>.10+1.e-6:
                        raise ValueError(f'contact {shot_id}/{row["prop"]}: hand-driven prop jumps; check path and placement')
                    continuity[wid,row['prop']]=(start+i,sample)
                    if 'holder' in key and any(not _support_clear(w,row,sample,k)
                                               for k in row['keys'] if k.get('rest')):
                        raise ValueError(f'contact {shot_id}/{row["prop"]}: carried body passes through a named supporting box; raise the hold or clear its edge')

                    if 'holder' in key and start+i==key['frame'] and dist(sample,key['at'])>CONTACT_TOLERANCE:
                        raise ValueError(f'contact {shot_id}/{row["prop"]}: pickup socket is out of reach')
                    if j+1<len(row['keys']) and start+i+1==row['keys'][j+1]['frame'] and (
                            dist(sample,row['keys'][j+1]['at'])>.045):
                        raise ValueError(f'contact {shot_id}/{row["prop"]}: release socket is out of reach')
                h=key.get('holder')
                if h and (h['actor'] not in actors or s.get('pov',{}).get('observer')==h['actor']):
                    raise ValueError(f'contact {shot_id}/{h["actor"]}: held prop needs its actor present, not a hidden POV owner')
            if not hands:continue
            c=view(1080,1920,s,t,w,cast,elapsed)
            for who, targets in hands.items():
                a=actors[who];look=cast[who]
                if look.get('rig')!='illustrated' or 'heading' not in a:
                    raise ValueError(f'contact {shot_id}/{who}: use illustrated rig with explicit world heading')
                m,_,_=joints(w,look,a,t,c)
                # For the preparation/release blend we still check the final posed IK mark;
                # only a full hold must hit the literal grip to tolerance.
                assign(m,m['height'],targets)
                for hand,(target,weight) in targets.items():
                    if weight>=.999 and dist(m['hands'][hand],target)>CONTACT_TOLERANCE:
                        raise ValueError(f'contact {shot_id}/{who} frame {i}: grip is out of reachable arm length')
    return track.report()
