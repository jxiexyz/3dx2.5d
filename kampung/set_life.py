"""Optional world-clock resident blocking for existing functional sets."""
from math import ceil, dist

from . import bilik, facing, gesture, motion
from .camera import Camera
from .components import socket
from .hand_continuity import CONTACT_TOLERANCE, assign


def residents(world):
    """The same immutable lanes are sampled in each camera, never restarted."""
    return tuple(dict(row, contact='terrain') for row in
                 world.data.get('set_activity', {}).get('life', {}).get('residents', ()))


def frame(world, elapsed, moved=None):
    return [(a, gesture.targets(a, elapsed, world, elapsed, moved)) for a in residents(world)]


def _clock(keys, duration, label):
    ts = [k['t'] for k in keys]
    if ts[0] != 0 or ts[-1] > duration + 1.e-8 or any(b-a < .02 for a,b in zip(ts,ts[1:])):
        raise ValueError(f'{label}: keys start at episode zero, rise (at least .02s), and end within the episode')


def _path(world, a, label):
    keys = a['path']
    extent = world.data.get('extent', 75.)
    def support(xz):
        if max(map(abs, xz)) > extent-.15:
            raise ValueError(f'{label}: leave a supported margin inside the world')
        if world.landform:
            world.landform.travel_check(xz, label)
        if any(f['bounds'][0][0] < xz[0] < f['bounds'][1][0] and
               f['bounds'][0][1] < xz[1] < f['bounds'][1][1] for f in world.data.get('fields', ())):
            raise ValueError(f'{label}: no resident path through flat field water')
    support(keys[0]['at'])
    for first,last in zip(keys,keys[1:]):
        length = dist(first['at'],last['at'])
        if length < 1.e-6:
            continue
        a0,b0 = first['t'],last['t']
        if last.get('ease') == 'hold' or length*(1.5 if last.get('ease')=='smooth' else 1.)/(b0-a0)>2.1:
            raise ValueError(f'{label}: blocking must walk continuously, not teleport or exceed 2.1 m/s')
        cuts = [a0, *(e['t'] for e in a['acting'] if a0 < e['t'] < b0), b0]
        if any(motion.action_at(a,(p+q)/2)['act']!='walk' for p,q in zip(cuts,cuts[1:])):
            raise ValueError(f'{label}: moving path needs walk acting throughout its movement')
        steps = max(1,ceil(length/.10))
        for i in range(1,steps+1):
            support(motion.sample((first,last),a0+(b0-a0)*i/steps,'at'))


def _gestures(world, a, group, label, duration, fps, tracked, camera, design):
    from .character_art import joints
    recent = {}
    for g in sorted(a.get('gestures',()), key=lambda q:q['start']):
        t,m,h,z = g['start'],g['touch'],g.get('hold',g['touch']),g['end']
        if not 0 <= t < m <= h < z <= duration or min(m-t,z-h)<.095 or t<recent.get(g['hand'],0.):
            raise ValueError(f'{label}: allow time to reach and release; no overlapping same-hand gestures')
        recent[g['hand']] = z
        ref = g['socket']
        if (world.data['id'],ref['object']) in tracked:
            raise ValueError(f'{label}: use normal actor continuity for a shared or carried prop')
        socket(world,ref,m)  # Resolved instance and actual moving part.
        part = world.objects[ref['object']]['_component']['sockets'][ref['socket']]['part']
        if not any(r['object']==ref['object'] and r.get('part',part)==part for r in group['evidence']):
            raise ValueError(f'{label}: put the contacted station part in its functional evidence group')
        # Check the full-contact span, including between edit-frame indexes.
        ticks = sorted({m,h,*(i/fps for i in range(ceil(m*fps),int(h*fps)+1))})
        for tt in ticks:
            target = socket(world,ref,tt)
            p,_,_ = joints(world,design,a,tt,camera)
            hand = int(g['hand']=='right')
            assign(p,p['height'],{hand:(target,1.)})
            if dist(target,p['hands'][hand]) > CONTACT_TOLERANCE:
                raise ValueError(f'{label}: station contact out of reach at episode {tt:.3f}s')


def check(project, cast, worlds, treatment, built):
    from .cut_sound import clock
    from .world import World
    fps = project['fps']
    _, last = clock(treatment['shots'],fps)
    duration = last/fps
    reserved = set()
    tracked = {(p['world'],p['prop']) for p in treatment.get('continuity',{}).get('props',())}
    performers = {a['id'] for shot in treatment['shots'] for a in shot['actors']}
    for wid,raw in worlds.items():
        activity = raw.get('set_activity',{})
        if 'life' not in activity:
            continue
        label = f'{wid}.set_activity.life'
        if project.get('renderer') != 'threejs':
            raise ValueError(f'{label}: needs project.renderer: threejs')
        life = activity['life']
        if not life['condition'].strip() or not life['why'].strip():
            raise ValueError(f'{label}: describe what is happening here now and why')
        if not life.get('residents'):
            continue
        w = built[wid] if wid in built else World(raw)
        groups = {g['id']:g for g in activity['groups']}
        for a in residents(w):
            tag = f'{label}/{a["id"]}'
            d = cast.get(a['id'],{})
            if a['id'] in reserved or a['id'] in performers or d.get('rig')!='illustrated':
                raise ValueError(f'{tag}: use a distinct illustrated cast ID, not a shot actor or another resident lane')
            reserved.add(a['id'])
            if a['group'] not in groups or not a['routine'].strip():
                raise ValueError(f'{tag}: link a real use group and describe this person’s purpose')
            _clock(a['path'],duration,tag+'.path')
            _clock(a['acting'],duration,tag+'.acting')
            for i,event in enumerate(a['acting']):
                if event['act'] != 'walk':continue
                stop = a['acting'][i+1]['t'] if i+1<len(a['acting']) else duration
                if motion.distance(a['path'],stop)-motion.distance(a['path'],event['t'])<.04:
                    raise ValueError(f'{tag}: walk needs an actual traveled path')
            _path(w,a,tag)
            bilik.check_shot(w,dict(id=wid,actors=[a],camera=[]),cast)
            facing.check_actor(dict(id=wid,duration=duration),a,d,w)
            x,z = a['path'][0]['at']
            camera = Camera(450,800,(x,1.45,z-3),(x,1.20,z),.42,.45)
            _gestures(w,a,groups[a['group']],tag,duration,fps,tracked,camera,d)


def evidence(world, camera, t, cast):
    rows = []
    for a in residents(world):
        x,z = motion.sample(a['path'],t,'at')
        y = world.path_support((x,z))
        height = cast[a['id']]['height']
        foot,head = camera.point((x,y,z)),camera.point((x,y+height,z))
        candidate = bool(foot and head and -15<=head[0]<=camera.width+15 and
                         min(camera.height,foot[1])-max(0.,head[1])>=16)
        rows.append(dict(id=a['id'], group=a['group'], routine=a['routine'],
                         at_m=[round(v,3) for v in (x,y,z)], projected_candidate=candidate,
                         act=motion.action_at(a,t)['act'],
                         contact=[g['socket'] for g in a.get('gestures',()) if
                                  g['touch']<=t<=g.get('hold',g['touch'])]))
    return rows
