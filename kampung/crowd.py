"""Optional bounded extras: metric staging, not a fighting or navigation solver."""
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
import random

from PIL import Image,ImageDraw
from . import facing,place
from .motion import clamp,sample

CAP=72
BODY_RADIUS=.24
STYLES=6
TW,TH,BASE,PIXELS,COLS=86,144,126,66,18
POSES=16  # idle 2, walk 6; repeat with pinned plain placard
FACES=('front','right','rear','left')
MODE=('residents','peaceful_march','disperse')
LEGACY='legacy'
RISO='kampung_riso'
WARDROBES={'village':('#6b7b69','#8f7260','#6b7c8a','#897b55','#8f756c','#756f88'),
           'earth':('#77644b','#8b7659','#5f6e61','#8f7467','#7d7960','#555d59'),
           'muted':('#676f66','#776f67','#637178','#746d62','#7a6b66','#6e6b72')}


@dataclass(frozen=True)
class Extra:
    side:float
    row:float
    height:float
    style:int
    phase:float
    drift:float
    placard:bool
    yaw:float


def extras(g):
    r=random.Random(g.get('seed',181))
    rows=math.ceil(g['count']/g['columns'])
    x,z=g.get('spacing',[.83,.89]); d=g.get('variation',.65)
    signs=min(g['count'],round(g['count']*g.get('signs',0.)))
    holders=set(r.sample(range(g['count']),signs))
    for i in range(g['count']):
        k,j=divmod(i,g['columns'])
        n=min(g['columns'],g['count']-g['columns']*k)
        # A half-row stagger + independent offsets; relative gaps do not
        # snap when this group is seen from a second camera.
        a=(j-(n-1)*.5)*x + (k%2-.5)*.31*x + r.uniform(-.20,.20)*x*d
        b=(k-(rows-1)*.5)*z + r.uniform(-.21,.21)*z*d
        yield Extra(a,b,r.uniform(1.48,1.83),r.randrange(STYLES),r.random(),r.uniform(.81,1.19),
                    i in holders,r.uniform(-22.,22.)*d)


def transfer(g,t):
    # Authored absolute episode seconds, persistent across cut/world changes.
    keys=g.get('travel',())
    if not keys:return (0.,0.),0.
    from .take import curve,slope_values
    times=tuple(q['t'] for q in keys)
    offsets=tuple(q['offset'] for q in keys)
    speeds=tuple(zip(*(slope_values(times,v) for v in zip(*offsets))))
    return curve(times,offsets,speeds,t),clamp((t-times[0])/max(.01,times[-1]-times[0]))


class Group:
    def __init__(self,g,w,default_art=LEGACY):
        self.g=g;self.world=w;self.art=g.get('art',default_art)
        stock=g.get('wardrobe','village')
        custom=json.dumps(g.get('looks',[]),sort_keys=True,separators=(',',':'))
        self.var=stock if custom=='[]' else stock+'_'+hashlib.sha256(custom.encode()).hexdigest()[:16]
        if self.art==RISO:self.var=RISO+':'+self.var
        self.pack=(self.var,stock,custom,self.art)
        self.people=tuple(extras(g))
        self.orient=facing.to_vector(g.get('heading',0.))
        self.label=f"{w.data['id']}/{g['id']}.crowd"

    def positions(self,t):
        cfg=self.g; (dx,dz),a=transfer(cfg,t)
        x,z=cfg['at'];sn,_,cs=self.orient
        dispersing=cfg['mode']=='disperse'
        for e in self.people:
            expand=(a*a*(3.-2.*a))*cfg.get('spread',0.)*e.drift if dispersing else 0.
            # Expansion is gentle enough to read as worried departure, not a
            # stampede. Keep the group's original ordering.
            side=e.side*(1.+expand); front=e.row*(1.+expand*.45)
            yield (x+dx+side*cs+front*sn,z+dz-side*sn+front*cs)

    def sample(self,c,t):
        w=self.world; cfg=self.g
        xyz=tuple(self.positions(t))
        previous=self.positions(t-.045)
        afterward=self.positions(t+.045)
        knots=cfg.get('travel',())
        marks=[tuple(self.positions(j['t'])) for j in knots if j['t']<t]
        for i,((x,z),past,next_,e) in enumerate(zip(xyz,previous,afterward,self.people)):
            y=w.path_support((x,z),continuous=True)
            height=e.height
            foot=(x,y,z)
            top=(x,y+height,z)
            if not c.point(top) or c.pixels(top)*height<9.:continue
            q=c.point(top)
            if not (-.19*c.width<q[0]<1.19*c.width and -.3*c.height<q[1]<1.25*c.height):continue
            motion=math.dist(past,next_)/.09
            heading=cfg.get('heading',0.)
            if motion>.10:heading=facing.from_vector(next_[0]-past[0],next_[1]-past[1])
            elif aim:=cfg.get('look_at'):
                heading=facing.from_vector(aim[0]-x,aim[1]-z)
            heading+=e.yaw*(.32 if motion>.10 else 1.)
            v=facing.relative(c,(x,z),heading)
            face=FACES.index(facing.face_label(v))
            far=c.pixels(top)*height<55.
            if motion>.10:
                # Integrate along the same actual group trajectory at
                # authored knots. The sparse extras are only used mid/far.
                points=[samples[i] for samples in marks]
                points.append((x,z))
                walked=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
                phase=int(6*(walked/(.74*e.drift)+e.phase))%6
                pose=2+phase
            else:
                pose=int((t*.61*e.drift+e.phase)%1.>.54) if not far else 0
            pose += 8*int(e.placard)
            # Night extras inherit the Rimba body colours at atlas generation;
            # allow only measured apparent scale, never perspective duplicates.
            step=.14
            gx=(w.path_support((x+step,z),continuous=True)-w.path_support((x-step,z),continuous=True))/(step*2)
            gz=(w.path_support((x,z+step),continuous=True)-w.path_support((x,z-step),continuous=True))/(step*2)
            yield [*foot,height,self.var,e.style,face,pose,min(.45,max(-.45,gx)),min(.45,max(-.45,gz))]


def group_table(worlds,treatment,default_art=LEGACY):
    return {k:tuple(Group(g,w,default_art) for g in treatment.get('crowds',()) if g['world']==k)
            for k,w in worlds.items()}


def guard(g,at):
    w=g.world;x,z=at;b=BODY_RADIUS
    if max(abs(x),abs(z))+b>w.data.get('extent',75.):return 'the world edge'
    land=w.landform
    if land:
        if land.terrain and not all(land.terrain.includes(q) for q in ((x+b,z),(x-b,z),(x,z+b),(x,z-b))):
            return 'unsupported terrain'
        for a in ((x,z),(x-b,z),(x+b,z),(x,z-b),(x,z+b)):
            if land.wet(a) and not (land.bridge and land.bridge.support(a) is not None):return 'open water'
    for deck in w.decks:
        u,v=deck.inverse(x,z)
        if abs(u)<deck.hw+b and deck.base-b<v<deck.hd+b:return 'a room, stairs or porch'
    for h in w.neighbors.values():
        u=(x-h.x)*h.cs+(z-h.z)*h.sn
        v=-(x-h.x)*h.sn+(z-h.z)*h.cs
        if abs(u)<h.hw+b and -h.hd-h.porch-b<v<h.hd+b:return 'a neighbor house'
    def proximity(a):return math.dist(at,a)
    for id,o in w.objects.items():
        key=o['kind']
        if key in ('house','outcrop','bench','bed','chair'):
            u,v=o['at'];wid,dep,_=o.get('dimensions',[3.5,2.6,2.45])
            if abs(x-u)<wid*.5+b and abs(z-v)<dep*.5+b:return f'prop {id}'
        if key in ('tree','bamboo'):
            radius=w.old_trees[id].diameter*.5 if id in w.old_trees else .24
            if proximity(o['at'])<radius+b:return f'the roots of {id}'
    for f,_ in w.fields:
        (a,c),(b,d)=f['bounds']
        if a-BODY_RADIUS<=x<=b+BODY_RADIUS and c-BODY_RADIUS<=z<=d+BODY_RADIUS:return 'a planted field'
    for r in w.data.get('paths',()):
        if r['id'] in g.g.get('keep_clear',()) and any(place.distance_to_segment(at,a,k)<r['width']*.5+BODY_RADIUS
                     for a,k in zip(r['points'],r['points'][1:])):
            return f'protected path {r["id"]}'
    for region in g.g.get('avoid',()):
        if proximity(region['at'])<=region['radius']+BODY_RADIUS:
            return 'an authored clearance zone'
    return None


def verify(project,cast,worlds,treatment,world_cache):
    raw=treatment.get('crowds',())
    if not raw:return
    if project.get('renderer')!='threejs':raise ValueError('crowds require project.renderer: threejs')
    from .world import World
    ids=set(); used={}; spans={};packs={};clock=0.;fps=project['fps']
    default_art=project.get('crowd_art',LEGACY)
    for s in treatment['shots']:
        length=round(s['duration']*fps)/fps
        if s['type']!='black':spans.setdefault(s['world'],[]).append((clock,clock+length,s))
        clock+=length
    for g in raw:
        k=g['world']; name=g['id']
        if k not in spans or name in ids:raise ValueError(f'{name}.crowd: use a unique ID and a world with visible picture')
        ids.add(name)
        used[k]=used.get(k,0)+g['count']
        if used[k]>CAP:raise ValueError(f'{k}.crowd: exceed maximum {CAP} extras per world')
        if g['columns']>g['count']:raise ValueError(f'{name}.crowd: columns cannot exceed count')
        if (g.get('signs') and g['mode']!='peaceful_march') or (g.get('spread') and g['mode']!='disperse'):
            raise ValueError(f'{name}.crowd: signs are for peaceful march; spread is for dispersal')
        keys=g.get('travel',())
        if keys:
            if keys[0]['offset']!=[0,0] or keys[-1]['t']>clock+1e-6 or any(
                b['t']-a['t']<.18 for a,b in zip(keys,keys[1:])):
                raise ValueError(f'{name}.crowd: start at zero offset, use increasing episode times within the cut')
        elif g['mode']=='disperse':raise ValueError(f'{name}.crowd: author travel keys for dispersal')
        if k not in world_cache:world_cache[k]=World(worlds[k])
        group=Group(g,world_cache[k],default_art)
        packs.setdefault(k,set()).add(group.var)
        if len(packs[k])>3:raise ValueError(f'{k}.crowd: reuse at most three distinct art/wardrobe packs in a world')
        for i,look in enumerate(g.get('looks',[])):
            if group.art==RISO:
                from .crowd_riso import check_look
                check_look(look,f'{name}.crowd look {i+1}')
            if gear:=look.get('carry'):
                from .carry import verify_item,HANDS
                verify_item(gear,f'{name}.crowd look {i+1}')
                if g.get('signs') and gear['mount'] in HANDS:
                    raise ValueError(f'{name}.crowd: separate handheld gear and signs into different groups')
        if not set(g.get('keep_clear',())).issubset({q['id'] for q in worlds[k].get('paths',())}):
            raise ValueError(f'{name}.crowd: unknown keep_clear route')
    groups=group_table(world_cache,treatment,default_art)
    for k in used:
        gs=groups[k]
        for start,end,s in spans[k]:
            n=math.ceil((end-start)*10)
            for j in range(n+1):
                t=start+(end-start)*j/max(1,n)
                positions=[]
                actors=[(a['id'],sample(a['path'],t-start,'at')) for a in s['actors']]
                for g in gs:
                    poses=tuple(g.positions(t))
                    for q,past in zip(poses,g.positions(t-.1)):
                        if math.dist(q,past)> .21:
                            raise ValueError(f'{g.label}: slow the crowd to a readable walk, not a jump or run')
                        bad=guard(g,q)
                        if not bad:
                            for name,xy in actors:
                                if math.dist(q,xy)<.62:bad=f'featured actor {name}';break
                        if not bad and any(math.dist(q,other)<.53 for other in positions):
                            bad='another extra'
                        if bad:raise ValueError(f'{g.label}: overlaps {bad} at {t:.2f} s; change the spacing, route or placement')
                        positions.append(q)


class _Stage:
    data={}
    weather=None

    def path_support(self,at,continuous=False):return 0.


class _Orthographic:
    eye=(0.,1.44,-8.)
    basis=(0.,1.,8.)

    def __init__(self,scale=1):
        self.width=TW*scale; self.height=TH*scale
        self.base=BASE*scale; self.density=PIXELS*scale

    def point(self,q):return self.width*.5+q[0]*self.density,self.base-q[1]*self.density
    def depth(self,q):return q[2]+8.
    def pixels(self,q):return self.density


def _design(style,wardrobe):
    # Simple silhouettes come from the same painted rig, not a second design
    # stack. Clothing profiles are scene-neutral and never force a uniform.
    return dict(id='atlas',rig='illustrated',name='Background extra',height=1.66,
        skin=['#ba8869','#98705c','#b07d58','#996651','#855a47','#bc9275'][style],
        shirt=WARDROBES[wardrobe][style],
        bottom=['#55514f','#605b53','#625c65','#4c5252','#55504e','#5d605b'][style],
        hair=['short_part','crop','scarf','bob','crop','short_part'][style],
        hair_color=['#3b312d','#513e34','#40362d','#372d2a','#7e766e','#3b3530'][style],
        scarf_color='#6d685d',garment=['trousers','shorts','skirt','trousers','trousers','trousers'][style],
        face_shape=['square','oval','round','oval','tapered','round'][style],
        build=[1.02,.94,.91,1.01,1.08,.89][style],portrait_age='older' if style==4 else 'adult',
        shoe='#4b423c',pattern='plain',brow_shape='straight',blink_offset=style*23)


def _draw_stamp(p,style,wardrobe,face,pose,look=None,*,art=LEGACY,scale=1):
    from . import character_art
    from .style import tint
    c=_Orthographic(scale);world=_Stage();design=_design(style,wardrobe)
    look=look or {}; painter=None
    if art==RISO:
        from . import crowd_riso
        design=crowd_riso.design(design,style,wardrobe,look,WARDROBES[wardrobe][style])
        painter=crowd_riso
    else:
        design.update({k:v for k,v in look.items() if k!='carry'})
    gear=look.get('carry')
    if gear:
        from .carry import rig_mounts,stamp_gear
        design['_carry_mounts']=rig_mounts([gear])
        if art==RISO and gear['mount'] in ('left_hand','right_hand'):
            design['_hand_mounts']=(gear['mount'],)
    angle=[180.,90.,0.,-90.][face]
    side=FACES[face]
    dx,_,dz=facing.to_vector(angle)
    walks=pose%8>=2
    t=.32+((pose%8-2)/6.)*.82 if walks else .18+pose%8*.38
    path=[dict(t=0,at=[0.,0.])]
    if walks:
        speed=.85; path[0]['at']=[-dx*t*speed,-dz*t*speed]
        path.append(dict(t=2.,at=[dx*(2.-t)*speed,dz*(2.-t)*speed]))
    pose_mode='walk' if walks else ('look' if pose%8==1 else 'idle')
    actor=dict(id='atlas',heading=angle,path=path,contact='terrain',step_m=.35,
               acting=[dict(t=0.,act=pose_mode,face=side,glance=18. if pose_mode=='look' else 0.)])
    im=Image.new('RGBA',(c.width,c.height),(0,0,0,0))
    character_art.draw(im,c,p,world,design,actor,t,views=(side,side),painter=painter)
    if gear:
        m,_,_=character_art.joints(world,design,actor,t,c)
        obj,depth=stamp_gear(c,p,world,gear,design,m)
        if depth>=c.depth(m['chest']):
            im=Image.alpha_composite(obj,im)
        else:
            im=Image.alpha_composite(im,obj)
            if gear['mount'] in ('left_hand','right_hand'):
                i=0 if gear['mount']=='left_hand' else 1
                x,y=c.point(m['hands'][i]);r=1.55*scale
                ImageDraw.Draw(im).ellipse((x-r,y-r,x+r,y+r),fill=tint(design['skin'],p['ink'],.30 if p.get('night') else .13))
    if pose>=8:
        # Plain, compact readable cardboard, with real hand-contact from the
        # same current rig sample, no borrowed campaign marks or slogan.
        m,_,_=character_art.joints(world,design,actor,t,c)
        hand=min(m['hands'],key=c.depth);x,y=c.point(hand)
        canvas=ImageDraw.Draw(im)
        y-=2.*scale
        tone=tint('#ac997b',p['ink'],.28 if p.get('night') else .10)
        edge=tint(tone,p['ink'],.45)
        sign_width=(24 if side in ('front','rear') else 13)*scale
        board=[(x-sign_width*.5-2*scale,y-30*scale),(x+sign_width*.5-scale,y-30.9*scale),
               (x+sign_width*.5+scale,y-16*scale),(x-sign_width*.5-scale,y-15.*scale)]
        canvas.line((x,y-23*scale,x,y+4*scale),fill=edge,width=2*scale)
        canvas.polygon(board,fill=tone,outline=edge,width=scale)
        if side!='rear':
            canvas.line((x-sign_width*.27,y-24*scale,x+sign_width*.19,y-24.2*scale),fill=edge,width=2*scale)
            canvas.line((x-sign_width*.20,y-20*scale,x+sign_width*.29,y-20.4*scale),fill=edge,width=scale)
        # Repaint the real grip as a small cap over the sign stick.
        r=2.*scale;skin=tint(design['skin'],p['ink'],.20)
        canvas.ellipse((x-r,y-r,x+r,y+r),fill=skin)
    return im


def atlas(palette_name,wardrobes,signs):
    # The unconfigured crowd uses the same deterministic presets as before.
    packs=tuple(sorted((x,x,'[]',LEGACY) if isinstance(x,str) else (*x,LEGACY) if len(x)==3 else x
                       for x in wardrobes))
    return _atlas(palette_name,packs,signs)


@lru_cache(maxsize=5)
def _atlas(name,wardrobes,signs):
    from .style import palette
    from .three_illustration import png
    p=palette(name)
    cols=(COLS,30,43)[len(wardrobes)-1]
    # One Riso pack uses the sharp 2x artwork in the approved sheet. Mixed
    # worlds stay inside the original atlas budget and never scale all packs up.
    scale=2 if len(wardrobes)==1 and wardrobes[0][3]==RISO else 1
    width,height=TW*scale,TH*scale
    sheet=Image.new('RGBA',(cols*width,math.ceil(len(wardrobes)*STYLES*4*POSES/cols)*height),(0,0,0,0))
    for group,(_,wardrobe,payload,art) in enumerate(wardrobes):
        looks=json.loads(payload)
        for style in range(STYLES):
            for face in range(4):
                for pose in range(POSES if signs else 8):
                    n=((group*STYLES+style)*4+face)*POSES+pose
                    look=looks[style] if style<len(looks) else None
                    sheet.paste(_draw_stamp(p,style,wardrobe,face,pose,look,art=art,scale=scale),
                                ((n%cols)*width,(n//cols)*height))
    return dict(png=png(sheet),width=sheet.width,height=sheet.height,tile=[width,height],columns=cols,
                basis=[TW/(PIXELS*1.66),TH/(PIXELS*1.66),BASE/TH],wardrobes=[q[0] for q in wardrobes])


def audit(project,cast,worlds,treatment):
    if not treatment.get('crowds'):return [],[]
    from .world import World
    from .zoom import view
    raw=treatment['crowds']
    stages={k:World(worlds[k]) for k in {g['world'] for g in raw}}
    table=group_table(stages,treatment,project.get('crowd_art',LEGACY)); fps=project['fps']
    out=[];warn=[];on=0.
    for s in treatment['shots']:
        duration=round(s['duration']*fps)/fps
        if (gs:=table.get(s['world'])) and s['type']!='black':
            rows=[]
            for proportion in (.15,.50,.85):
                t=duration*proportion
                c=view(1080,1920,s,t,stages[s['world']],cast,on+t)
                values=[row for g in gs for row in g.sample(c,on+t)]
                peak=max((c.pixels(row[:3])*row[3]/1920 for row in values),default=0.)
                rows.append(dict(t=round(t,3),projected_count=len(values),largest_fraction=round(peak,3)))
            out.append(dict(shot=s['id'],groups=[dict(id=g.g['id'],mode=g.g['mode'],count=len(g.people),art=g.art)
                                                  for g in gs],
                            samples=rows,limits='Candidate bodies only; scene depth can hide some. Use a featured actor rig for close acting.'))
            if any(row['largest_fraction']>.31 for row in rows):
                warn.append(dict(shot=s['id'],code='CROWD_TOO_CLOSE',
                    message='An extra fills over 31% of portrait height. Give close acting to an ordinary cast member.'))
        on+=duration
    return warn,out
