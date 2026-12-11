"""One optional illustrated character finish for stock, terrain, and supported poses.

The matte is an antialiased actor tile, never a frame crop. Joint positions and
furniture/terrain contacts still come from the existing authored rig.
"""
import math
from PIL import Image,ImageDraw
from . import terrain_motion,rimba_look,facing,character_v2,character_v3
from .poses import MOTIONS,active,pose
from .motion import clamp
from .style import tint,colour

RIG='illustrated'

def add(a,b,k=1.):
    return a[0]+b[0]*k,a[1]+b[1]*k
def delta(a,b):
    return a[0]-b[0],a[1]-b[1]
def normalized(v,fallback=(0.,-1.)):
    n=math.hypot(*v)
    return (v[0]/n,v[1]/n) if n>.0001 else fallback
def mixp(a,b,t):return add(a,delta(b,a),t)
def perp(v):return -v[1],v[0]
def shade(c,other,k):return tint(c,other,k)

def rounded(points,rounds=2):
    """Chaikin corner clipping is deterministic; keep broad masses intact."""
    q=list(points)
    for _ in range(rounds):
        z=[]
        for a,b in zip(q,q[1:]+q[:1]):
            z.extend((mixp(a,b,.19),mixp(a,b,.81)))
        q=z
    return q

class Tile:
    def __init__(self,image,points,margin):
        self.image=image
        w,h=image.size
        self.left=max(0,math.floor(min(a[0] for a in points)-margin))
        self.top=max(0,math.floor(min(a[1] for a in points)-margin))
        self.right=min(w,math.ceil(max(a[0] for a in points)+margin))
        self.bottom=min(h,math.ceil(max(a[1] for a in points)+margin))
        a,b=self.right-self.left,self.bottom-self.top
        self.upscale=3 if a*b<520000 else 2
        self.ok=a>1 and b>1
        if self.ok:
            self.layer=Image.new('RGBA',(a*self.upscale,b*self.upscale),(0,0,0,0))
            self.draw=ImageDraw.Draw(self.layer)
    def xy(self,p):
        return (p[0]-self.left)*self.upscale,(p[1]-self.top)*self.upscale
    def shape(self,points,fill,edge=None,width=1,soft=2):
        seq=[self.xy(p) for p in (rounded(points,soft) if soft else points)]
        if len(seq)<3:return
        self.draw.polygon(seq,fill=fill)
        if edge and width>.28:
            self.draw.line(seq+[seq[0]],fill=edge,width=max(1,round(width*self.upscale)),joint='curve')
    def line(self,points,fill,width):
        self.draw.line([self.xy(p) for p in points],fill=fill,width=max(1,round(width*self.upscale)),joint='curve')
    def oval(self,at,u,v,rx,ry,fill,edge=None,width=1):
        pp=[]
        for i in range(30):
            r=i*math.tau/30
            pp.append(add(add(at,u,rx*math.cos(r)),v,ry*math.sin(r)))
        self.shape(pp,fill,edge,width,0)
    def paste(self):
        target=(self.right-self.left,self.bottom-self.top)
        stamp=self.layer.resize(target,Image.Resampling.LANCZOS)
        self.image.paste(stamp,(self.left,self.top),stamp)

def curve(points):return rounded(points,2)

def limb(tile,joints,radii,fill,edge,width):
    """Taper one continuous skin or clothing shape through the elbow/knee."""
    normals=[]
    for i,p in enumerate(joints):
        a=normalized(delta(p,joints[max(i-1,0)]),(0,0))
        b=normalized(delta(joints[min(i+1,len(joints)-1)],p),(0,0))
        normals.append(perp(normalized(add(a,b),normalized(a))))
    ends=([add(p,n,w) for p,n,w in zip(joints,normals,radii)] +
          [add(p,n,-w) for p,n,w in reversed(list(zip(joints,normals,radii)))])
    tile.shape(ends,fill,edge,width,1)

def hands(tile,el,wr,width,skin,ink,sw,side):
    d=normalized(delta(wr,el));n=perp(d)
    def p(a,b):return add(add(wr,d,a*width),n,b*width*side)
    tile.shape([p(-.36,-.43),p(.34,-.56),p(1.06,-.34),p(1.12,.22),
                p(.78,.56),p(.32,.48),p(.55,.84),p(.10,.75),p(-.22,.29)],skin,ink,sw,2)
    if width>=5:
        tile.line([p(.61,-.16),p(.82,-.05),p(.81,.27)],shade(skin,ink,.24),max(.45,sw*.54))

def joints(world,design,actor,t,c):
    from .performance import source
    actor,t=source(actor,t)
    a,event,age,_=active(actor,t)
    ori=facing.rig_state(actor,t,c)
    m=pose(world,design,actor,t,c,forward=facing.to_vector(ori['body'])) if a in MOTIONS else terrain_motion.pose(world,design,actor,t,c,orientation=ori)
    if a in MOTIONS:
        # An occupied seat or bed owns the rig plane, regardless of camera or hint.
        actual=facing.wrap(facing.from_vector(m['f'][0],m['f'][2]))
        ori['body']=actual;ori['head']=facing.wrap(actual+ori['offset'])
    body_theta=facing.relative(c,ori['at'],ori['body'])
    head_theta=facing.relative(c,ori['at'],ori['head'])
    m.update(body_yaw=ori['body'],head_yaw=ori['head'],body_angle=body_theta,head_angle=head_theta,
             view=facing.face_label(body_theta),head_view=facing.face_label(head_theta))
    if a=='look':
        drift=math.sin(min(max(0.,age)*3.4,math.pi*.56))*.027*design['height']
        f=facing.to_vector(ori['head'])
        x,y,z=m['head'];m['head']=(x+f[0]*drift,y+drift*.34,z+f[2]*drift)
    elif a=='hold' and a not in MOTIONS:
        from .poses import V,up,chain,mul
        h=design['height']
        for j in range(2):
            f=m['f'];r=m['r'];s=m['shoulders'][j]
            wrist=V(V(V(s,up(-h*.175)),f,.142*h),r,(-1 if j else 1)*h*.04)
            el,wr=chain(s,wrist,h*.158,h*.147,mul(f,-1))
            m['elbows'][j]=el;m['hands'][j]=wr
    if actor.get('_mount'):
        from .ride import pose as ride_pose
        m=ride_pose(m,design,actor)
        body_theta=facing.relative(c,m['hip'][::2],facing.from_vector(m['f'][0],m['f'][2]))
        m.update(body_yaw=facing.from_vector(m['f'][0],m['f'][2]),
                 head_yaw=facing.from_vector(m['f'][0],m['f'][2]),
                 body_angle=body_theta,head_angle=body_theta,
                 view=facing.face_label(body_theta),head_view=facing.face_label(body_theta))
    if character_v3.modern(design):
        m['perception']=character_v2.perception(actor.get('expression_keys',()),t)
        m['liveness']=min(1.,m.get('drive',0.))
        m['art_time']=t
    return m,event,age

def shoe(tile,cam,foot,heel,sign,rx,shape_ink,sole,edge,sw):
    an=cam.point(foot);fl=cam.point((foot[0],heel,foot[2]))
    if an is None or fl is None:return
    x,y=fl;ax,ay=an
    h=max(2.,y-ay)
    toe=x+sign*rx*.31
    pp=[(x-rx*.80,y-h*.87),(ax-rx*.42,ay-h*.25),(ax+rx*.32,ay-h*.20),
        (toe+rx*.85,y-h*.53),(toe+rx*.95,y-h*.24),(toe+rx*.69,y),(x-rx*.65,y)]
    tile.shape(pp,shape_ink,edge,sw,1)
    tile.line([(x-rx*.61,y-h*.13),(toe+rx*.37,y-h*.09),(toe+rx*.65,y-h*.16)],sole,max(.42,sw*.72))

def garment_pattern(tile,pattern,quad,paint,edge,scale):
    if pattern=='plain' or scale<58:return
    a,b,c,d=quad  # paired edges: upper left/right, lower right/left
    def q(u,v):return mixp(mixp(a,d,v),mixp(b,c,v),u)
    if pattern=='dots':
        for yi in range(4):
            for xi in range(4):
                x=.18+.20*xi+(yi%2)*.020
                y=.30+yi*.155
                tile.oval(q(x,y),(1,0),(0,1),max(.51,.0049*scale),max(.47,.004*scale),shade(paint,edge,.16))
    elif pattern=='weave':
        for y in (.41,.54,.68,.82):
            tile.line([q(.19,y),q(.81,y)],shade(paint,edge,.21),max(.45,.0049*scale))
        for x in (.28,.45,.62,.74):
            tile.line([q(x,.38),q(x,.85)],shade(paint,edge,.12),max(.45,.0037*scale))

def head_scale(scale,design):
    return scale*(1.073 if design.get('portrait_age')=='teen' else 1.)

def face_prep(head,chest,scale,view,design):
    u=normalized(delta(head,chest));v=perp(u)
    mode=design.get('face_shape','oval')
    k={'oval':1.,'round':1.10,'tapered':.95,'square':1.04}[mode]
    s={'left':-1.,'right':1.}.get(view,0.)
    def hf(x,y,mirror=False):
        return add(add(head,v,x*scale*(s if mirror and s else 1.)),u,y*scale)
    return u,v,k,s,hf

def back_hair(tile,design,hf,head,axis,side,ht,trim,ink,sw):
    hair=design['hair']
    s=side or 1.
    if hair=='long':
        outline=[(-.072,.065),(.070,.069),(.086,.018),(.094,-.063),
                 (.087,-.135),(.065,-.155),(.028,-.141),(-.015,-.158),
                 (-.073,-.147),(-.093,-.118),(-.085,-.050)]
        tile.shape([hf(x+(-.014*s if y<-.06 else 0),y) for x,y in outline],ht,ink,sw,2)
        tile.line([hf(-.066,.032),hf(-.080,-.04),hf(-.083,-.097),hf(-.064,-.131)],trim,sw*.73)
    elif hair=='tie':
        # The tail starts below the skull and tapers into loose strands.
        z=(-s if side else .46)
        tail=[(.043*z,.012),(.073*z,.001),(.095*z,-.036),(.102*z,-.081),
              (.119*z,-.117),(.081*z,-.118),(.054*z,-.077),(.056*z,-.040)]
        tile.shape([hf(x,y) for x,y in tail],ht,ink,sw,2)
        tile.line([hf(.057*z,-.031),hf(.076*z,-.037)],trim,max(.42,sw*1.4))
    elif hair=='scarf':
        wrap=[(-.072,.071),(.073,.075),(.096,.014),(.101,-.068),(.079,-.131),
              (.033,-.149),(-.069,-.132),(-.099,-.077),(-.094,-.012)]
        tile.shape([hf(x,y) for x,y in wrap],ht,ink,sw,2)
        tile.line([hf(.064,.042),hf(.081,-.025),hf(.057,-.089),hf(.022,-.109)],trim,sw*.64)

def short_hair(tile,hf,style,side,rear,hair,accent,ink,sw):
    # Separate silhouettes at the nape, sideburn and temples. Style is a drawing
    # choice, never an inferred attribute of a person's gender.
    if rear:
        if style=='short_part':
            outline=[(-.078,.024),(-.073,.065),(-.047,.093),(-.009,.109),(.039,.1),
                     (.070,.075),(.084,.043),(.076,.009),(.062,-.012),(.045,-.039),
                     (.012,-.046),(-.049,-.039),(-.061,-.016)]
            sweep=[(-.052,.069),(-.030,.079),(-.006,.085),(.025,.084)]
        else:
            outline=[(-.086,.019),(-.081,.058),(-.066,.089),(-.04,.101),(-.018,.115),
                     (.013,.111),(.035,.116),(.059,.093),(.079,.074),(.087,.032),
                     (.074,-.011),(.048,-.040),(-.031,-.041),(-.059,-.024)]
            sweep=[(-.064,.06),(-.048,.073),(-.028,.068),(-.009,.085),(.016,.091)]
        tile.shape([hf(x,y) for x,y in outline],hair,ink,sw*.75,2)
        tile.line([hf(x,y) for x,y in sweep],shade(hair,accent,.18),sw*.75)
        return
    if side:
        if style=='short_part':
            outline=[(-.081,-.010),(-.084,.038),(-.063,.080),(-.024,.106),(.018,.109),
                     (.061,.091),(.083,.061),(.075,.035),(.049,.041),(.024,.055),
                     (-.013,.042),(-.031,.009),(-.046,.002),(-.052,.022),(-.057,-.010)]
            sweep=[(.066,.074),(.037,.087),(.009,.086),(-.022,.070),(-.050,.052)]
        else:
            outline=[(-.082,-.009),(-.086,.039),(-.075,.071),(-.061,.094),(-.039,.095),
                     (-.019,.112),(.010,.101),(.037,.116),(.056,.100),(.072,.083),
                     (.083,.055),(.068,.037),(.044,.055),(.019,.041),(-.006,.047),
                     (-.034,.024),(-.049,.011),(-.058,-.016)]
            sweep=[(-.067,.057),(-.051,.071),(-.030,.066),(-.009,.080),(.019,.081)]
        tile.shape([hf(x,y,True) for x,y in outline],hair,ink,sw*.76,2)
        tile.line([hf(x,y,True) for x,y in sweep],shade(hair,accent,.26),sw*.89)
        return
    if style=='short_part':
        outline=[(-.080,.004),(-.087,.039),(-.077,.073),(-.045,.102),(-.009,.115),(.030,.109),
                 (.071,.086),(.088,.059),(.086,.029),(.072,.013),(.061,.042),(.038,.071),
                 (.020,.048),(-.012,.047),(-.052,.027),(-.067,.007)]
        sweep=[(-.065,.064),(-.039,.084),(-.012,.092),(.032,.091)]
    else:
        outline=[(-.082,.009),(-.088,.046),(-.080,.069),(-.065,.093),(-.043,.10),(-.022,.113),
                 (.002,.103),(.026,.115),(.057,.103),(.074,.087),(.086,.057),(.081,.025),
                 (.072,.011),(.055,.048),(.026,.047),(.001,.061),(-.025,.049),(-.047,.058),(-.066,.029)]
        sweep=[(-.065,.069),(-.043,.079),(-.021,.071),(.001,.088),(.028,.084),(.055,.078)]
    tile.shape([hf(x,y) for x,y in outline],hair,ink,sw*.77,2)
    tile.line([hf(x,y) for x,y in sweep],shade(hair,accent,.28),sw*.91)


def face(tile,design,m,event,age,head,chest,scale,skin,hair,accent,ink,sw,mouth=None):
    view=m.get('head_view',m['view']);rear=view=='rear'
    scale=head_scale(scale,design)
    u,v,k,s,hf=face_prep(head,chest,scale,view,design)
    cut=design['hair'];soft=shade(skin,ink,.20)
    facebase=hair if rear and cut not in ('short_part','short_wave') else skin
    forehead=.067*k
    if s and not rear:
        # Nose is part of the same continuous contour, with no extra triangle.
        p=[(-.062,.064),(-.021,.088),(.034,.082),(.063,.061),(.068,.038),
           (.063,.019),(.073,.004),(.080,-.007),(.076,-.016),(.061,-.022),
           (.066,-.041),(.051,-.063),(.032,-.086),(.003,-.091),(-.036,-.080),
           (-.064,-.057),(-.075,-.032),(-.077,.010)]
        if design.get('face_shape')=='square':
            p[10:16]=[(.068,-.041),(.065,-.061),(.046,-.083),(.019,-.091),(-.029,-.080),(-.062,-.056)]
        tile.shape([hf(x*k,y,True) for x,y in p],facebase,ink,sw,1)
        q=hf(-.044*k,-.024,True)
        tile.oval(q,v,u,.014*scale,.019*scale,shade(skin,soft,.39))
        tile.line([hf(-.049*k,-.026,True),hf(-.043*k,-.035,True)],soft,sw*.55)
    else:
        jaw={'round':.060,'oval':.052,'tapered':.041,'square':.062}[design.get('face_shape','oval')]*k
        p=[(-forehead,.055),(-.047*k,.090),(-.006,.100),(.037*k,.092),(forehead,.062),
           (.077*k,.023),(.074*k,-.020),(jaw,-.070),(.022*k,-.089),(-.012*k,-.091),
           (-jaw,-.072),(-.076*k,-.021),(-.077*k,.019)]
        if design.get('face_shape')=='square':
            p[7:11]=[(jaw,-.065),(.032*k,-.087),(-.027*k,-.087),(-jaw,-.066)]
        if not rear and cut!='scarf':
            for ear in (-1.,1.):
                q=hf(ear*.071*k,-.020)
                tile.oval(q,v,u,.0115*scale,.017*scale,soft,ink,sw*.46)
        tile.shape([hf(x,y) for x,y in p],facebase,ink,sw,2)
    shaded=shade(hair,accent,.15)
    if cut in ('short_part','short_wave'):
        short_hair(tile,hf,cut,s,rear,hair,accent,ink,sw)
    elif cut=='scarf':
        tile.shape([hf(x,y) for x,y in [(-.084,.054),(-.062,.088),(-.018,.105),
                    (.046,.096),(.077,.066),(.088,.026),(.070,.043),(.038,.055),
                    (-.010,.053),(-.065,.025),(-.087,.013)]],hair,ink,sw*.83,2)
        if rear:
            tile.shape([hf(x,y) for x,y in [(-.071,.061),(.073,.064),(.089,-.018),
                         (.087,-.089),(.044,-.125),(-.062,-.124),(-.087,-.073)]],hair,ink,sw*.79,2)
    elif rear:
        tile.shape([hf(x,y) for x,y in [(-.078,.046),(-.063,.084),(-.022,.100),(.032,.094),(.067,.068),
                     (.085,.019),(.076,-.033),(.054,-.069),(.005,-.076),(-.049,-.061),(-.073,-.048)]],hair,ink,sw*.78,2)
        tile.line([hf(-.046,.064),hf(-.063,.037),hf(-.054,-.009)],shaded,sw*.80)
        if cut=='tie':
            tile.oval(hf(.013,-.064),v,u,.019*scale,.015*scale,shade(hair,accent,.39))
    else:
        hp=[(-.077,.024),(-.078,.056),(-.045,.093),(-.013,.103),(.033,.100),(.071,.077),
            (.084,.040),(.079,.018),(.063,.031),(.051,.033),(.032,.055),(-.002,.051),(-.041,.027),(-.062,.008)]
        tile.shape([hf(x,y,bool(s)) for x,y in hp],hair,ink,sw*.75,2)
        tile.line([hf(-.058,.069,bool(s)),hf(-.034,.080,bool(s)),hf(-.006,.083,bool(s))],shaded,sw*.83)
    if rear or scale<43:return
    eye=[s*.040*k] if s else [-.031*k,.031*k]
    closed=m['closed'] or (int(event['t']*30+age*30)+design.get('blink_offset',57))%157<3
    for x in eye:
        a=hf(x-.014,.011);b=hf(x,.016);z=hf(x+.015,.012)
        lift=.023+(.006 if m['action']=='startle' else 0.)
        if design.get('brow_shape')=='straight':
            tile.line([hf(x-.014,lift+.004),hf(x-.003,lift+.005),hf(x+.015,lift+.002)],
                      shade(hair,ink,.21),max(.46,sw*.91))
        else:
            tile.line([hf(x-.013,lift+.004),hf(x,lift+.008),hf(x+.014,lift+.004)],shade(hair,ink,.19),max(.42,sw*.83))
        if closed:
            tile.line([a,hf(x,.008),z],shade(hair,ink,.24),max(.45,sw*.92))
        else:
            tile.shape([a,b,z,hf(x+.007,.006),hf(x-.007,.005)],shade(skin,(237,219,193),.65),shade(hair,ink,.23),sw*.66,1)
            pupil=hf(x+(s*.004 if s else .0018),.011)
            tile.oval(pupil,v,u,.0047*scale,.0062*scale,shade(hair,ink,.37))
            if scale>180:tile.oval(add(pupil,v,-.0008*scale),v,u,.00145*scale,.00145*scale,(250,237,214))
    if design.get('portrait_age')=='older' and scale>140:
        for x in ([s*.045] if s else [-.039,.039]):
            tile.line([hf(x-.006,-.005),hf(x,-.010),hf(x+.005,-.009)],shade(skin,ink,.29),max(.41,sw*.49))
    if not s:
        tile.line([hf(.003,.000),hf(-.004,-.017),hf(.004,-.021)],soft,sw*.56)
    else:
        tile.line([hf(.062*s,-.018),hf(.054*s,-.024)],soft,sw*.60)
    c=(.031*s)
    if mouth is not None:
        if scale<94 or m['action'] in ('sleep','lie_down','wake'):
            mouth=(0.,1.,0.,0.)
        speech_lips(tile,hf,scale,s,mouth,skin,soft,ink,sw)
    elif m['action'] in ('call','startle') and age>.12 and m['action']!='sleep':
        tile.oval(hf(c,-.044),v,u,.013*scale,.0085*scale,shade(soft,ink,.46))
    else:
        tile.line([hf(c-.013,-.048),hf(c-.002,-.051),hf(c+.013,-.046)],shade(soft,ink,.25),sw*.72)
    if scale>125:
        side=s or 1.
        cheek=shade(skin,(190,98,78),.12)
        tile.oval(hf(.043*side,-.030),v,u,.012*scale,.006*scale,cheek)

def speech_lips(tile,hf,scale,side,shape,skin,soft,ink,sw):
    opening,span,pucker,teeth=shape
    line=shade(soft,ink,.30)
    center=side*(.034+.004*pucker)
    width=.022*span*(.82 if side else 1.)
    # Small, asymmetric jaw articulation is attached to the projected jaw.
    # All vertices stay within the head art, including a true profile.
    def q(x,y):return hf(center+x*width,-.047+y)
    if opening<.055:
        tile.line([q(-.77,-.001),q(-.10,-.004),q(.71,.001)],line,sw*.71)
        return
    hi=.0055+.004*pucker+.002*opening
    lo=.004+.020*opening
    tile.shape([q(-1,0),q(-.52,hi*.82),q(-.08,hi),q(.57,hi*.82),
                q(1.,0),q(.56,-lo*.75),q(.10,-lo),q(-.47,-lo*.82)],
               shade(skin,ink,.66),line,max(.43,sw*.58),2)
    if teeth>.12 and scale>=148:
        k=min(.0075,lo*.43)*teeth
        tile.shape([q(-.60,hi*.32),q(-.29,hi*.62),q(.39,hi*.53),q(.61,hi*.20),
                    q(.32,hi*.20-k),q(-.28,hi*.22-k)],shade(skin,(242,222,196),.40),soft,
                   max(.2,sw*.19),1)
    if opening>.44 and scale>=132:
        tile.line([q(-.29,-lo*.52),q(.06,-lo*.65),q(.35,-lo*.47)],shade(skin,(140,77,71),.38),max(.45,sw*.42))


def draw(image,c,p,world,design,actor,t,mouth=None,contacts=None,*,layers=False,views=None,elapsed=None,wind=None,painter=None):
    """Paint the original art, or return its separate rendered articulated layers."""
    m,event,age=joints(world,design,actor,t,c)
    if contacts:
        from .hand_continuity import assign
        assign(m,m['height'],contacts)
    organic=character_v3.modern(design)
    manhwa=character_v3.enabled(design)
    if views:
        m.update(view=views[0],head_view=views[1])
    hip=c.point(m['hip']);chest=c.point(m['chest']);head=c.point(m['head'])
    if None in (hip,chest,head):return
    h=m['height'];scale=c.pixels(m['hip'])*h
    if scale<7:return
    projected={k:[c.point(pos) for pos in m[k]] for k in ('hips','shoulders','hands','elbows','knees','feet')}
    if any(q is None for grp in projected.values() for q in grp):return
    margin=.24 if design.get('illustration',{}).get('version') in ('manhwa_v8','kampung_riso') else .17
    tile=Tile(image,[hip,chest,head,*[q for grp in projected.values() for q in grp]],scale*margin+4.)
    if not tile.ok:return
    planes=[]
    def keep(nodes,front=0.):
        if not layers:return
        # Drawing order stays identical to the ordinary illustration. Capture
        # only serialized art when the optional spatial renderer requests it.
        shot=tile.layer.resize((tile.right-tile.left,tile.bottom-tile.top),Image.Resampling.LANCZOS)
        planes.append((shot,nodes,front))
        tile.layer.paste((0,0,0,0),(0,0,*tile.layer.size))
    from . import manhwa_source, manhwa_v8, kampung_riso
    painter=painter or next((a for a in (kampung_riso,manhwa_v8,manhwa_source) if a.enabled(design)),None)
    if painter:
        painter.draw_reference(tile,world,design,actor,t,c,m,mouth,keep,elapsed=elapsed,wind=wind,
                                    contacts=contacts)
        if layers:return (tile.left,tile.top,tile.right,tile.bottom),planes,m
        tile.paste()
        return
    view=m['view'];side=view in ('left','right');rear=view=='rear'
    sign={'left':-1.,'right':1.}.get(view,0.)
    build=design.get('build',1.);fade=min(.36,max(0.,c.depth(m['hip'])-7.)*.011)
    local=lambda v:rimba_look.actor(p,shade(colour(v),p['haze'],fade))
    from . import wardrobe
    outfit=design.get('wardrobe',{})
    outer=outfit.get('outer')
    inner=local(design['shirt'])
    skin=local(design['skin'])
    terse=local(outer['color']) if outer and outer['kind'] in ('vest','jacket') else inner
    pants=local(design['bottom'])
    trim=local(design.get('shoe','#51413b'));base=local(design['hair_color'])
    if design['hair']=='scarf':base=local(design.get('scarf_color',design['shirt']))
    line=shade(terse,p['ink'],.61);shadow=shade(skin,p['ink'],.21)
    sw=max(.35,(.0032 if organic else .0047)*scale);axis=normalized(delta(chest,hip));rx=perp(axis)
    def along(q,b,y):return add(add(q,rx,b*scale),axis,y*scale)
    legs=sorted((0,1),key=lambda i:c.depth(m['knees'][i]),reverse=True)
    arms=sorted((0,1),key=lambda i:c.depth(m['shoulders'][i]),reverse=True)
    garment=design['garment']
    if organic:
        frame,drape,hips,headshape=character_v2.anatomy(design)
        def brush(nodes,widths,base,edge,weight):
            character_v2.shaped_limb(tile,nodes,widths,base,edge,weight,
                shade(base,(230,203,164),.17),shade(base,edge,.24))
    for i in legs:
        a,b,v=[projected[name][i] for name in ('hips','knees','feet')]
        light=i==legs[-1]
        cskin=skin if light else shadow;co=pants if light else shade(pants,p['ink'],.14)
        for kind,top,last,nodes in (
            [('leg',.041,.023,[a,b,v])] if garment=='trousers' else
            [('skin',.030,.017,[a,b,v])]+([('short',.049,.037,[a,mixp(a,b,.88)])] if garment=='shorts' else [])):
            ink=shade(cskin if kind=='skin' else co,p['ink'],.52)
            radii=[top*scale*build]+([top*.82*scale*build] if len(nodes)==3 else [])+[last*scale*build]
            if organic:
                hue=cskin if kind=='skin' else co
                brush(nodes,radii,hue,ink,sw*.83)
            else:limb(tile,nodes,radii,cskin if kind=='skin' else co,ink,sw*.73)
        if scale>70 and garment=='trousers':
            q=mixp(a,b,.68);e=mixp(b,v,.42)
            tile.line([add(q,rx,.008*scale),add(b,rx,.010*scale),add(e,rx,.010*scale)],shade(co,terse,.16),sw*.65)
        depth_nodes=[m[k][i] for k in ('hips','knees','feet')]
        if organic:
            keep(depth_nodes,.034*h)
            support=character_v2.footwear(tile,c,world,m,i,scale,trim,shade(trim,p['ink'],.61),sw*.77)
            if support:keep(support,.036*h)
        else:
            shoe(tile,c,m['feet'][i],m['heel_y'][i],sign,scale*(.043 if side else .036),
                 trim,shade(trim,terse,.24),shade(trim,p['ink'],.61),sw*.63)
            keep(depth_nodes,.034*h)
    head_view=m.get('head_view',view)
    hu,hv,_,hs,hf=face_prep(head,chest,head_scale(scale,design),head_view,design)
    if manhwa:
        force=character_v3.hair_response(world,actor,t,t if elapsed is None else elapsed,m,c,
            world.data.get('wind',0.) if wind is None else wind,design) if character_v3.model(design)=='ika' else ((0.,0.),)*3
        character_v3.portrait(tile,head,chest,scale,design,m,t,age,local,force,mouth,far=True)
    elif organic:
        def behind(x,y):return add(add(head,hv,scale*headshape*x),hu,scale*(.010+y*headshape))
        if math.cos(math.radians(m['head_angle']))>=-.49 or design['hair']!='tie':character_v2.tail(tile,behind,design,{'angle':m['head_angle']},skin,base,
            shade(base,terse,.30),shade(base,p['ink'],.62),sw,m['art_time'],
            (.003+.006*m['liveness'])*(1.-m['laid']))
    else:
        back_hair(tile,design,hf,head,hu,hs,base,shade(base,terse,.22),shade(base,p['ink'],.57),sw*.77)
    keep([m['head'],m['chest']],.025*h)
    body_frontal=abs(math.cos(math.radians(m['body_angle'])))
    shoulders=max((.071+.033*body_frontal)*build,
                  min(.125,math.dist(*projected['shoulders'])*.58/max(1,scale)))
    mid=(.060 if side else .071)*build
    hipw=(.065 if side else .081)*build
    if organic:
        # Continuous yaw section, with measured projected shoulder joints.
        sview=abs(math.sin(math.radians(m['body_angle'])))
        shoulders=max((.108-.034*sview)*build*frame,
                      min(.138,math.dist(*projected['shoulders'])*.59/scale))
        mid=(.070-.023*sview)*build*drape
        hipw=(.081-.025*sview)*build*hips
    def arm(i,near=False):
        a,b,v=[projected[k][i] for k in ('shoulders','elbows','hands')]
        # Pull the upper join slightly inside the shirt; the hand stays on its rig mark.
        a=mixp(a,chest,.22 if organic else .12)
        s=skin if near else shadow
        sleeve_tone=inner if outer and outer['kind'] in ('vest','apron') else terse
        c1=sleeve_tone if near else shade(sleeve_tone,p['ink'],.14)
        edge=shade(s,p['ink'],.44)
        if manhwa and not (outer and outer['kind']=='jacket'):
            bare=mixp(a,b,.50)
            brush([bare,b,v],[.0179*scale*build,.0154*scale*build,.0115*scale],
                  s,edge,sw*.68)
        elif organic:
            brush([a,b,v],[.0215*scale*build,.016*scale*build,.0115*scale],
                  s,edge,sw*.77)
        else:limb(tile,[a,b,v],[.029*scale*build,.0185*scale,.013*scale],s,edge,sw*.72)
        if outer and outer['kind']=='jacket':
            sleeve=mixp(b,v,.78)
            if organic:brush([a,b,sleeve],[.034*scale*build,.027*scale,.018*scale],c1,line,sw*.83)
            else:limb(tile,[a,b,sleeve],[.038*scale,.031*scale,.021*scale],c1,line,sw*.70)
        else:
            sleeve=mixp(a,b,.51)
            if manhwa:
                # The static shape already includes cloth at rest. Add only a
                # small responsive cuff when a posed upper arm leaves the torso.
                if abs(b[0]-a[0])>.057*scale or (b[1]-a[1])<.042*scale:
                    limb(tile,[mixp(a,sleeve,.23),sleeve],[.029*scale,.020*scale],
                         shade(c1,terse,.53),None,0)
            elif organic:brush([a,sleeve],[.033*scale*build,.025*scale*build],c1,line,sw*.86)
            else:limb(tile,[a,sleeve],[.033*scale,.028*scale],c1,line,sw*.64)
        if not manhwa or outer and outer['kind']=='jacket':
            d=normalized(delta(sleeve,a))
            tile.line([add(sleeve,perp(d),-.020*scale),add(sleeve,perp(d),.020*scale)],shade(c1,base,.22),sw*.63)
        if organic:
            grip=(contacts or {}).get(i, (None,0.))[1]>.58 or ('left_hand' if i==0 else 'right_hand') in design.get('_hand_mounts',())
            dexterity='grip' if grip else 'idle' if m['action']=='point' and i!=1 else m['action']
            character_v2.hand(tile,b,v,max(.95,.025*scale),1 if near else -1,s,edge,sw*.63,dexterity)
        else:hands(tile,b,v,max(1.4,.026*scale),s,edge,sw*.59,1 if near else -1)
        keep([m[k][i] for k in ('shoulders','elbows','hands')],.020*h)
    arm(arms[0])
    # Neck drawn through collar before the torso, instead of a detached head cutout.
    n0=along(chest,0.,-.026);n1=add(head,hu,-.073*scale)
    if manhwa:
        character_v3.neck(tile,head,chest,hip,scale,design,m,local)
        keep([m['head'],m['chest']],.035*h)
    elif organic:
        n1=add(head,hu,(.010-.050*headshape)*scale)
        brush([n0,n1],[.023*scale,.021*scale],skin,shade(skin,p['ink'],.36),sw*.64)
    else:limb(tile,[n0,n1],[.028*scale,.024*scale],shadow,shade(shadow,p['ink'],.42),sw*.57)
    if garment=='skirt':
        ks=mixp(*projected['knees'],.5)
        hip_spread=hipw
        side_spread=.092*build if side else .112*build
        lower=add(ks,axis,-.024*scale)
        polygons=[along(hip,-hip_spread,.032),along(hip,hip_spread,.032),
                  along(lower,side_spread,0.),along(lower,side_spread*.62,-.013),
                  along(lower,-side_spread*.63,-.012),along(lower,-side_spread,0.)]
        tile.shape(polygons,pants,shade(pants,p['ink'],.60),sw*.93,2)
        for i in (-1.,1.):
            tile.line([along(hip,i*hipw*.39,.008),along(mixp(hip,lower,.53),i*hipw*.52,.004),
                       along(lower,i*side_spread*.66,.003)],shade(pants,terse,.16),sw*.64)
    poly=[along(hip,-hipw,-.019),along(hip,hipw,-.019),along(hip,mid,.079),
          along(chest,shoulders,-.025),along(chest,shoulders*.60,.027),
          along(chest,-shoulders*.59,.027),along(chest,-shoulders,-.021),along(hip,-mid,.075)]
    if manhwa and not (outer and outer['kind'] in ('jacket','vest')):
        character_v3.shirt(tile,head,chest,hip,scale,design,m,local)
    elif organic:
        compressed=clamp(1.-abs(axis[1]))
        character_v2.torso(tile,along,hip,chest,shoulders,mid,hipw,line,terse,sw,
            m['body_angle'],compressed,shade(terse,base,.25))
    else:tile.shape(poly,terse,line,sw*.91,2)
    garment_pattern(tile,design.get('pattern','plain'),
         [along(chest,-shoulders*.76,-.005),along(chest,shoulders*.76,-.005),
          along(hip,hipw*.80,.024),along(hip,-hipw*.80,.024)],terse,base,scale)
    if not organic and view!='rear':
        tile.shape([along(chest,-.041,.026),along(chest,0.,-.052),along(chest,.039,.027),
                   along(chest,.024,.035),along(chest,0.,-.020),along(chest,-.027,.035)],shade(terse,base,.31),None,0,1)
    if not organic:tile.line([along(hip,-mid*.55,.046),along(hip,-mid*.38,.069),along(hip,-mid*.34,.085)],shade(terse,base,.21),sw*.63)
    # Outfit and carry harness share the same torso depth. Old unconfigured
    # design layers stay untouched.
    wardrobe.torso_detail(tile,outer,inner,terse,local,p['ink'],along,hip,chest,view,sw)
    if design.get('_carry_mounts'):
        wardrobe.straps(tile,design['_carry_mounts'],local,p['ink'],along,hip,chest,view,scale,sw)
    keep([m['head'],m['chest'],m['hip']],.052*h)
    arm(arms[-1],True)
    if manhwa:
        character_v3.portrait(tile,head,chest,scale,design,m,t,age,local,force,mouth,no_hair=True)
        keep([m['head']],.047*h)
        character_v3.portrait(tile,head,chest,scale,design,m,t,age,local,force,mouth,only_hair=True)
        def hf(x,y,mirror=False):
            return add(add(head,hv,x*.76*scale),hu,(y*.81+.018)*scale)
    elif organic:
        character_v2.portrait(tile,head,chest,scale,design,m,age,m['art_time'],skin,base,shade(base,p['ink'],.53),sw,mouth)
        def hf(x,y,mirror=False):
            return add(add(head,hv,x*.68*scale),hu,(y*.78+.010)*scale)
    else:face(tile,design,m,event,age,head,chest,scale,skin,base,terse,shade(base,p['ink'],.55),sw,mouth=mouth)
    if item:=outfit.get('headwear'):
        wardrobe.headwear(tile,item,hf,head_view,local,p['ink'],sw)
    keep([m['head'],m['chest']] if manhwa else [m['head']],.051*h if manhwa else .047*h)
    if design.get('parts'):
        # Apply data overlays to the same pose, inside the antialiasing pass.
        from .composition import paint_actor_parts
        near,far=arms[-1],arms[0]
        anchors=dict(head=tile.xy(head),torso=tile.xy(mixp(chest,hip,.43)),
            hip=tile.xy(hip),near_hand=tile.xy(projected['hands'][near]),far_hand=tile.xy(projected['hands'][far]))
        if layers:
            world_anchors=dict(head=m['head'],torso=m['chest'],hip=m['hip'],
                near_hand=m['hands'][near],far_hand=m['hands'][far])
            for part in design['parts']:
                paint_actor_parts(tile.draw,{'parts':[part]},view,anchors,scale*tile.upscale,local)
                keep([world_anchors[part['anchor']]],.060*h)
        else:
            paint_actor_parts(tile.draw,design,view,anchors,scale*tile.upscale,local)
    if layers:return (tile.left,tile.top,tile.right,tile.bottom),planes,m
    tile.paste()
