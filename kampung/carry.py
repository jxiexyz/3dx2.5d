"""Episode-owned civilian items on actual world-space rig anchors."""
from dataclasses import dataclass
from math import cos,sin,tau

from . import character_art,composition,facing
from .style import colour,tint

HANDS={'left_hand':0,'right_hand':1}
ITEMS={'backpack':(.31,.18,.38),'bundle':(.37,.19,.24),'tote':(.29,.15,.26),
       'basket':(.29,.19,.19),'bottle':(.078,.079,.23),'parcel':(.30,.21,.25)}
MOUNTS={'backpack':{'back'},'bundle':{'back','torso',*HANDS},
       'tote':set(HANDS),'basket':set(HANDS),'bottle':set(HANDS),'parcel':set(HANDS)}
SAFE_ACTIONS={'idle','walk','look','turn','call','hold','point'}


def verify_item(r,label):
    k=r['kind'];m=r['mount']
    if k in MOUNTS and m not in MOUNTS[k]:
        raise ValueError(f'{label}: {k} is not authored for {m}')
    if k=='custom':
        if not r.get('size') or not r.get('parts'):
            raise ValueError(f'{label}: custom gear needs size and normalized box parts')
        ids={x['id'] for x in r['parts']}
        if len(ids)!=len(r['parts']):raise ValueError(f'{label}: custom part IDs must be unique')
        for x in r['parts']:
            if any(b-a<.035 for a,b in zip(*x['bounds'])):
                raise ValueError(f'{label}: each custom box needs positive ordered widths')
        if not any(all(a-.072<=0.<=b+.072 for a,b in zip(*x['bounds'])) for x in r['parts']):
            raise ValueError(f'{label}: one custom part must touch its grip or mount origin')
    elif 'parts'in r:
        raise ValueError(f'{label}: use kind custom for new geometry, not extra preset parts')
    size=r.get('size',ITEMS.get(k))
    w,d,h=size
    if m in HANDS:
        if w>.43 or d>.27 or h>.43:
            raise ValueError(f'{label}: one hand supports light gear up to .43 × .27 × .43 m')
    elif w>.56 or d>.29 or h>.52:
        raise ValueError(f'{label}: back and torso bundles must fit close to the actor, under .56 × .29 × .52 m')
    if k=='bottle' and max(w,d)>.125:
        raise ValueError(f'{label}: the bottle must fit one hand')
    return size


def rig_mounts(items):
    return {r['mount']:r['color'] for r in items if r['mount'] not in HANDS}


@dataclass
class Registry:
    rows:dict

    @classmethod
    def compile(cls,treatment):
        owners={}
        for r in treatment.get('carry_items',()):
            owners.setdefault(r['owner'],[]).append(r)
        return cls(owners)


def verify(project,cast,worlds,treatment):
    raw=treatment.get('carry_items',())
    if not raw:return
    if project.get('renderer')!='threejs':raise ValueError('carry_items requires project.renderer: threejs')
    registry=Registry.compile(treatment)
    ids={o['id'] for w in worlds.values() for key in ('objects','handheld') for o in w.get(key,())}
    for owner,items in registry.rows.items():
        if owner not in cast or cast[owner].get('rig')!='illustrated':
            raise ValueError(f'{owner}.carry: needs a named illustrated human')
        slots=set()
        for r in items:
            label=f'{owner}/{r["id"]}.carry'
            if r['id'] in ids:raise ValueError(f'{label}: carried ID must be globally distinct from existing props')
            ids.add(r['id'])
            if r['mount'] in slots:raise ValueError(f'{label}: one item per physical mount')
            slots.add(r['mount'])
            w,d,h=verify_item(r,label)
            stature=cast[owner]['height']
            if w>.37*stature or d>.23*stature or h>.39*stature:
                raise ValueError(f'{label}: reduce the gear size for this actor’s actual height')
        appears=False
        for s in treatment['shots']:
            a=next((a for a in s['actors'] if a['id']==owner),None)
            if not a:continue
            appears=True
            if a['id']==s.get('pov',{}).get('observer') and slots & HANDS.keys():
                raise ValueError(f'{owner}.carry: first-person hands use the separate POV handheld track')
            for e in a['acting']:
                if e['act'] not in SAFE_ACTIONS:
                    raise ValueError(f'{s["id"]}/{owner}.carry: use upright carry posing, not {e["act"]}')
                if 'right_hand' in slots and e['act'] in ('point','call'):
                    raise ValueError(f'{s["id"]}/{owner}.carry: right hand already carries an item')
            for g in a.get('gestures',[]):
                if g['hand']+'_hand' in slots:
                    raise ValueError(f'{s["id"]}/{owner}.carry: gesture hand already carries an item')
        if not appears:raise ValueError(f'{owner}.carry: owner is not staged in any shot')
        if slots & HANDS.keys():
            for p in treatment.get('continuity',{}).get('props',[]):
                for k in p['keys']:
                    holding=k.get('holder',{})
                    if holding.get('actor')==owner and holding['hand']+'_hand' in slots:
                        raise ValueError(f'{owner}.carry: tracked grip conflicts with an always-occupied carrying hand')
            # Existing door actions own the right hand when operated by a person.
            if any(e.get('by',{}).get('actor')==owner and e['by'].get('hand','right')+'_hand' in slots
                   for d in treatment.get('doors',[]) for e in d['actions'] if isinstance(e.get('by'),dict)):
                raise ValueError(f'{owner}.carry: door grip conflicts with a carrying hand')


def mount(r,m,h):
    w,d,hh=r.get('size',ITEMS.get(r['kind']))
    f=m['f']; slot=r['mount']
    yaw=-facing.from_vector(f[0],f[2])
    if slot in HANDS:
        return tuple(m['hands'][HANDS[slot]]),yaw
    sign=-1. if slot=='back' else 1.
    c=m['chest'];a=.106*h+.43*d
    return (c[0]+f[0]*a*sign,c[1]-.065*h,c[2]+f[2]*a*sign),yaw


def parts(spec):
    k=spec['kind']; mount_at=spec['mount']
    w,d,h=spec.get('size',ITEMS.get(k))
    color=spec['color'];trim=spec.get('trim',tint(color,'#47382c',.46))
    bright=tint(color,'#d6bc96',.22)
    rows=[]
    def box(id,p,q,ink=color):
        rows.append(dict(id=id,kind='box',color=ink,points=[p,q]))
    def polygon(id,ps,ink=color):rows.append(dict(id=id,kind='polygon',color=ink,points=ps))
    def oval_shell(id,cy,width,depth,height):
        # Bounded sewn-cloth shoulder shape with actual faceted sides.
        shape=[(-.36,-.5),(.35,-.5),(.5,-.29),(.5,.25),(.31,.50),
               (-.28,.5),(-.5,.26),(-.5,-.28)]
        a=[(u*width,cy+v*height,-depth*.5) for u,v in shape]
        b=[(u*width,cy+v*height,depth*.5) for u,v in shape]
        polygon(id+'_front',b);polygon(id+'_back',a,tint(color,trim,.19))
        for i in range(8):
            j=(i+1)%8
            polygon(f'{id}_gusset_{i}',[a[i],a[j],b[j],b[i]],tint(color,trim,.18 if i%2 else .33))
    if k=='custom':
        for q in spec['parts']:
            a,b=q['bounds'];scale=(w,h,d)
            box(q['id'],[x*y for x,y in zip(a,scale)],[x*y for x,y in zip(b,scale)],q.get('color',color))
    elif k=='backpack':
        oval_shell('main',0.,w,d*.91,h)
        box('pocket',[-w*.31,-h*.33,-d*.57],[w*.31,h*.03,-d*.435],trim)
        box('flap',[-w*.37,h*.105,-d*.518],[w*.37,h*.26,-d*.442],bright)
        box('closing_tab',[-w*.032,h*.052,-d*.549],[w*.032,h*.19,-d*.515],trim)
    elif k=='bundle':
        y=-h*.65 if mount_at in HANDS else -.012
        oval_shell('cloth',y,w,d,h*.80)
        for j,a in enumerate((-.22,.24)):
            box(f'wrap_{j}',[a*w-.016,y-.40*h,-d*.525],[a*w+.013,y+.40*h,d*.525],trim)
        if mount_at in HANDS:
            box('folded_grip',[-.052,-.097,-.022],[.052,.012,.022],trim)
    elif k=='bottle':
        for a,b,r,co,id in ((-h*.87,-h*.23,.50,color,'body'),(-h*.23,-h*.105,.40,color,'shoulder'),
                            (-h*.105,.01,.30,trim,'neck'),(.01,.071,.35,bright,'top')):
            rings=[[(cos(tau*i/10)*w*r,y,sin(tau*i/10)*d*r) for i in range(10)] for y in (a,b)]
            polygon(id+'_cap',rings[1],co)
            polygon(id+'_base',rings[0],co)
            for i in range(10):
                j=(i+1)%10
                polygon(id+str(i),[rings[0][i],rings[0][j],rings[1][j],rings[1][i]],tint(co,trim,(i%5)*.04))
    else:
        y=-.67*h
        if k=='tote':
            oval_shell('woven_pouch',y,w,d,h*.62)
        else:
            box('carrier',[-w*.5,y-h*.28,-d*.5],[w*.5,y+h*.30,d*.5])
            if k=='basket':
                for j,v in enumerate((-.15,-.025,.11,.24)):
                    a=y+h*v
                    box('weave'+str(j),[-w*.51,a,-d*.512],[w*.51,a+.012,d*.513],tint(color,trim,.36))
            else:
                box('paper_fold',[-w*.067,y-h*.28,-d*.52],[w*.066,y+h*.318,d*.52],bright)
        # Top handle crosses the real wrist at local zero. One-handed props
        # hang underneath it rather than clip through hip or change their owner.
        for i,x in enumerate((-.29*w,.29*w)):
            box(f'handle_{i}',[x-.011,y+h*.25,-.014],[x+.012,.005,.015],trim)
        box('grip',[-.30*w,-.011,-.016],[.30*w,.009,.015],trim)
    return rows


def make(spec,origin,yaw):
    return dict(id=spec.get('id','extra_gear'),kind='authored',at=origin[::2],
                _world_origin=origin,yaw=yaw,parts=parts(spec))


def actor_gear(world,cast,shot,c,t,contacts,registry):
    props=[];costumes={}
    for actor in shot['actors']:
        aid=actor['id'];rows=registry.rows.get(aid)
        if not rows or aid==shot.get('pov',{}).get('observer'):continue
        design=cast[aid]
        m=character_art.joints(world,design,actor,t,c)[0]
        if constraints:=contacts.get(aid):
            from .hand_continuity import assign
            assign(m,design['height'],constraints)
        for r in rows:
            p,a=mount(r,m,design['height']);props.append(make(r,p,a))
        costumes[aid]=rig_mounts(rows)
    return props,costumes


def stamp_gear(c,p,world,gear,design,m):
    """One wardrobe detail in an extras atlas cell, using the same gear mesh."""
    from PIL import Image,ImageDraw
    origin,yaw=mount(gear,m,design['height'])
    obj=make(gear,origin,yaw)
    result=Image.new('RGBA',(c.width,c.height));d=ImageDraw.Draw(result)
    for xyz,part,side in composition.sample_planes(world,obj,c,0.):
        shade=(.12,.08,.18,.30,.13,.29)[side] if part['kind']=='box' else .09
        ink=tint(colour(part['color']),p['ink'],shade+(.20 if p.get('night') else .04))
        d.polygon([c.point(x) for x in xyz],fill=ink,outline=tint(ink,p['ink'],.19))
    return result,c.depth(origin)
