"""Draw colored articulated illustration, with separate front/rear/profile contours."""
import math
from .motion import action_at, clamp, distance, sample, mix
from .style import tint, colour
from .poses import MOTIONS
from .composition import paint_actor_parts
from . import rimba_look,terrain_motion

VIEWS=("front","rear","left","right")
ACTIONS=("idle","walk","look","call","point","hold")

def state(actor,t):
    a=action_at(actor,t)
    at=sample(actor['path'],t,'at')
    dt=.04
    v=math.dist(sample(actor['path'],t-dt,'at'),sample(actor['path'],t+dt,'at'))/(2*dt)
    amp=min(1.,v/.55) if a['act']=="walk" else 0.
    stride=.76
    phase=distance(actor['path'],t)/stride
    return at, a['face'],a['act'],t-a['t'],phase,amp

def paint_actor(d,c,p,world,design,actor,t,image=None,mouth=None,elapsed=None,apparition=None,contacts=None):
    if design.get("rig")=="apparition" and image is not None:
        from .ghost_art import draw
        draw(image,c,p,world,design,actor,t,elapsed,apparition=apparition)
        return
    if design.get('rig')=='illustrated' and image is not None:
        from .character_art import draw
        draw(image,c,p,world,design,actor,t,mouth=mouth,contacts=contacts,elapsed=elapsed)
        return
    at,view,act,rel,phase,amp=state(actor,t)
    if act in MOTIONS or terrain_motion.want(actor,t):
        from .posed_actor import paint
        paint(d,c,p,world,design,actor,t)
        return
    x,z=at; y=world.path_support(at)
    h=design['height']
    root=(x,y,z); xy=c.point(root)
    ppm=c.pixels(root)
    if xy is None:return
    sx,sy=xy
    s=ppm*h
    if s<7 or sx<-.76*s or sx>c.width+.76*s or sy<0 or sy>c.height+1.22*s:return
    dep=c.depth(root)
    # Skin, cloth and edges remain readable; color temperature merges through distance.
    al=min(.36,max(0,dep-7)*.011)
    def local(co):return rimba_look.actor(p,tint(colour(co),p['haze'],al))
    skin=local(design['skin']); top=local(design['shirt']); bot=local(design['bottom'])
    hair=local(design['hair_color']); paper=local(p['ink'])
    seam=tint(top,paper,.25); skinshade=tint(skin,paper,.22)
    shoe=local(design.get('shoe','#40343b'))
    facing={'front':0,'rear':0,'left':-1,'right':1}[view]
    rear=view=='rear'; side=facing!=0
    character_w=design.get('build',1.)
    garment=design.get('garment','trousers'); hairstyle=design.get('hair','crop')
    def pt(x,y):return (sx+x*s,sy-y*s)
    def path(pts,fill,outline=None,width=.008):
        pts=[pt(a,b) for a,b in pts]
        d.polygon(pts,fill=fill)
        if outline and s>26:d.line(pts+[pts[0]],fill=outline,width=max(1,round(s*width)),joint="curve")
    def ellipse(x,y,rx,ry,fill,edge=None,width=.006):
        p0=pt(x-rx,y+ry); p1=pt(x+rx,y-ry)
        d.ellipse((*p0,*p1),fill=fill,outline=edge,width=max(1,round(s*width)))
    def stroke(pts,fill,width):
        d.line([pt(a,b) for a,b in pts],fill=fill,width=max(1,round(s*width)),joint="curve")
    shad=tint(p['bund_edge'],p['soil'],.31)
    ellipse(.027,-.002,.125*character_w,.012,shad)
    bop=.010*amp*math.cos((phase*2+.4)*math.tau)+.003*math.sin(t*3)
    ar=math.sin(phase*math.tau)*amp
    lean=(.036*facing if side else 0)*amp
    gesture=clamp(rel*4.2)
    if act=='look':
        lean+=(.024*(facing or 1))*gesture
    if act=='point':
        lean+=(.033*(facing or 1))*gesture
    hips=.475+bop; waist=hips+.088; shoulder=.754+bop
    hx=lean*1.42
    heady=.879+bop-(.014*gesture if act=="look" else 0)
    headw=.077 if side else .085
    headh=.111
    # Two fully colored legs. On a stride, the loaded segment translates smoothly;
    # only the airborne half lifts. Hard swept kicks are consciously absent.
    ends=[]
    for i,sg in enumerate((-.98,1.0)):
        u=(phase+i*.5)%1.
        eff=u/.57 if u<=.57 else 1-(u-.57)/.43
        l=0. if u<=.57 else math.sin((u-.57)/.43*math.pi)*(.042 if side else .035)*amp
        k=amp*(.13-.26*eff)
        ex=(k*facing+sg*.025 if side else sg*(.058+.016*amp)*character_w)
        start=(sg*.037 if side else sg*.052*character_w,hips)
        knee=(mix(start[0],ex,.55)+(facing*.033 if side and l else 0),.249+bop*.55+l*.55)
        foot=(ex,.033+l)
        ends.append((start,knee,foot,l,sg))
    end_shoe=.052 if side else .043
    for i,(start,knee,foot,l,sg) in enumerate(ends):
        shade=tint(bot,paper,.21 if i==0 else .03)
        stroke([start,knee,foot],shade,.074*character_w)
        ellipse(knee[0],knee[1],.034*character_w,.033,shade)
        if garment=="skirt":
            stroke([(mix(knee[0],start[0],.65),.40),knee,foot],skinshade if i==0 else skin,.040)
        elif garment=="shorts":
            stroke([(knee[0],knee[1]+.036),foot],skinshade if i==0 else skin,.042)
        ellipse(foot[0]+facing*.019,l+.022,end_shoe,.021,shoe,paper)
    w=(.063 if side else .109)*character_w
    # Far arm first; near arm is composited on top at the end.
    def arm(which):
        a=-1 if which==0 else 1
        ox=lean+a*w*(.36 if side else .86)
        oy=shoulder-.019
        q=a*.031 if side else a*.035
        spread=ar*a*(.12 if side else .026)
        ex=ox+q+spread
        ey=oy-.164
        fx=ex+.67*spread
        fy=ey-.135
        if which==1:
            if act=='call':
                ex=mix(ex,ox+.085*(facing or 1),gesture);ey=mix(ey,oy-.082,gesture)
                fx=mix(fx,hx+.086*(facing or 1),gesture);fy=mix(fy,heady-.020,gesture)
            elif act=='point':
                ex=mix(ex,ox+.15*(facing or 1),gesture);ey=mix(ey,oy-.033,gesture)
                fx=mix(fx,ex+.124*(facing or 1),gesture);fy=mix(fy,oy-.063,gesture)
            elif act=='hold':
                ex=mix(ex,ox+.066*(facing or -1),gesture);fy=mix(fy,waist+.049,gesture)
                fx=mix(fx,ex+.123*(facing or -1),gesture)
        return (ox,oy),(ex,ey),(fx,fy)
    for which in (0,1):
        if which==1:break
        a,b,f=arm(which);stroke([a,b,f],skinshade,.045);ellipse(*f,.025,.028,skinshade);stroke([a,(mix(a[0],b[0],.48),mix(a[1],b[1],.48))],seam,.068)
    if garment=='skirt':
        spread=ar*.035
        path([(-w*.86,waist),(w*.86,waist),(w*1.41+spread,.136),(-w*1.25+spread,.134)],bot,paper)
        stroke([(-w*.66,.49),(-w*.79+spread,.155)],tint(bot,paper,.22),.009)
        stroke([(w*.52,.49),(w*.89+spread,.159)],tint(bot,paper,.14),.008)
    elif garment=='shorts':
        path([(-w*.83,hips+.046),(w*.83,hips+.046),(w*.83,.311),(w*.055,.315),
              (0,.385),(-w*.115,.318),(-w*.83,.31)],bot,paper)
    path([(-w*.72,waist-.030),(w*.75,waist-.030),(lean+w,shoulder-.013),
          (lean+w*.58,shoulder+.042),(lean-w*.73,shoulder+.038),(lean-w,shoulder-.01)],top,paper)
    stroke([(lean-w*.65,shoulder-.065),(-w*.48,waist-.01)],seam,.006)
    stroke([(lean+w*.54,shoulder-.053),(w*.59,waist-.012)],tint(top,skin,.20),.007)
    if design.get('pattern','plain')=='dots' and s>=45:
        for i in range(4):
            for j in range(3):
                xx=lean*(1-i*.2)+(j-1)*w*.39+((i%2)*w*.11)
                ellipse(xx,shoulder-.070-i*.033,.008,.006,tint(top,skin,.32))
    if not rear:
        path([(lean-w*.35,shoulder+.026),(hx,shoulder-.033),(lean+w*.35,shoulder+.026),
              (lean+w*.22,shoulder+.049),(hx,shoulder+.007),(lean-w*.22,shoulder+.049)],tint(top,paper,.2))
    stroke([(lean,shoulder+.004),(hx,heady-.086)],skinshade,.054)
    # Hair back mass is deliberately drawn before exposed face.
    if hairstyle in ('long','tie'):
        taildir=(facing or (-1 if rear else 1))
        yy=heady-.18 if hairstyle=='long' else heady-.123
        path([(hx-.084,heady+.025),(hx+.077,heady+.03),(hx+.094,heady-.071),
              (hx+.081-taildir*.045,yy-.025),(hx-.093-taildir*.022,yy)],hair,paper)
    ellipse(hx,heady,headw,headh,hair if rear else skin,paper)
    if side and not rear:
        path([(hx+facing*.049,heady+.022),(hx+facing*.087,heady+.008),
              (hx+facing*.094,heady-.008),(hx+facing*.065,heady-.021)],skin)
        ellipse(hx-facing*.055,heady-.009,.019,.027,skinshade)
    elif not rear:
        ellipse(hx-.079,heady-.008,.014,.022,skinshade)
        ellipse(hx+.079,heady-.008,.014,.022,skinshade)
    path([(hx-headw*.99,heady+.001),(hx-headw*.98,heady+.052),(hx-headw*.72,heady+.094),
          (hx-.015,heady+.116),(hx+headw*.74,heady+.091),(hx+headw*.98,heady+.032),
          (hx+headw*.76,heady+.018),(hx+.019,heady+.039),
          (hx-headw*.25,heady+.018)],hair)
    if rear:
        stroke([(hx-.040,heady+.075),(hx-.056,heady+.035),(hx-.043,heady-.058)],tint(hair,skin,.21),.005)
        if hairstyle=='tie':
            stroke([(hx+.052,heady-.038),(hx+.083,heady-.084),(hx+.067,heady-.15)],hair,.040)
            ellipse(hx+.046,heady-.061,.017,.011,tint(top,skin,.25))
    elif s>=24:
        visible=[hx+facing*.040] if side else [hx-.033,hx+.034]
        blink=((int(t*30)+design.get('blink_offset',57))%142)<4
        for eyex in visible:
            stroke([(eyex-.016,heady+.024),(eyex,heady+.028),(eyex+.015,heady+.026)],hair,.008)
            if blink:stroke([(eyex-.012,heady+.003),(eyex+.013,heady+.003)],paper,.006)
            else:
                ellipse(eyex,heady+.006,.013,.011,tint(skin,(246,222,190),.54))
                ellipse(eyex+.003*facing,heady+.006,.006,.009,hair)
        if not side:
            stroke([(hx+.001,heady+.002),(hx-.006,heady-.019),(hx+.006,heady-.022)],skinshade,.005)
        mouth=hx+facing*.035
        if act=='call' and gesture>.6:ellipse(mouth,heady-.045,.019,.012,paper)
        else:stroke([(mouth-.015,heady-.049),(mouth+.014,heady-.046)],tint(skin,paper,.50),.006)
    a,b,f=arm(1)
    stroke([a,b,f],skin,.047)
    ellipse(b[0],b[1],.022,.021,skin)
    ellipse(*f,.021,.027,skin,paper)
    stroke([a,(mix(a[0],b[0],.52),mix(a[1],b[1],.52))],top,.070)
    stroke([(mix(a[0],b[0],.49)-.018,mix(a[1],b[1],.49)),(mix(a[0],b[0],.49)+.018,mix(a[1],b[1],.49))],seam,.009)
    if design.get('parts'):
        an={'head':pt(hx,heady),'torso':pt(lean,shoulder-.104),'hip':pt(0.,hips),
            'near_hand':pt(*arm(1)[-1]),'far_hand':pt(*arm(0)[-1])}
        paint_actor_parts(d,design,view,an,s,local)
