"""Single matte organic vector actor. All anatomy is in height-relative units.

The motion model owns the metric joint targets. This module owns the contour,
material layers and expressions, never episode-specific coordinates or assets.
"""
from bisect import bisect_right
from math import cos, pi, radians, sin

from .motion import clamp, ease, mix
from .style import tint

NEUTRAL=(0.,0.,0.)
EXPRESSIONS={'neutral':(0.,0.,0.),'concerned':(.16,.32,-.40),
             'relieved':(-.10,-.15,.36),'alert':(.30,-.17,-.08),
             'sorrow':(-.22,.57,-.38),'focused':(-.21,-.54,-.12),
             'happy':(-.17,.10,.68),'sad':(-.22,.46,-.55),'angry':(-.23,-.74,-.38),
             'confused':(.12,.56,-.22),'frightened':(.56,.54,-.27),
             'shocked':(.75,.60,.12),'crying':(-.42,.72,-.62)}
VERSION='organic_v2'


def enabled(design):
    return design.get('illustration',{}).get('version')==VERSION


def anatomy(design):
    a=design.get('illustration',{})
    age=design.get('portrait_age','adult')
    frame=a.get('frame','balanced')
    # Body silhouette, not a sex/gender guess. The same metric IK limits apply.
    torso={'slender':(.91,.91,.96),'balanced':(1.,1.,1.),'broad':(1.11,1.09,1.03),
           'soft':(1.04,1.14,1.10)}[frame]
    return (*torso, a.get('head_size',1.)*({'teen':1.08,'older':.99}.get(age,1.)))


def perception(keys,t):
    """Lid/brow/mouth weights and retinal gaze, both build from authored cues."""
    if not keys:return (*NEUTRAL,0.)
    i=bisect_right([k['t'] for k in keys],t)-1
    a=keys[max(0,i)]
    b=keys[max(0,i)+1] if 0<=i<len(keys)-1 else a
    u=ease((t-a['t'])/max(.001,b['t']-a['t']),'smooth') if a is not b else 0.
    def val(k):return tuple(x*k.get('strength',1.) for x in EXPRESSIONS[k['mood']])
    return (*[mix(a,b,u) for a,b in zip(val(a),val(b))],mix(a.get('gaze',0.),b.get('gaze',0.),u))


def path(tile,tf,start,segments,fill,ink=None,width=0):
    """Sample a small authored cubic contour; do not require a system SVG interpreter."""
    x,y=start
    coords=[tf(x,y)]
    for a,b,c,d,h,k in segments:
        for i in range(1,9):
            t=i/8;s=1-t
            coords.append(tf(s**3*x+3*s*s*t*a+3*s*t*t*c+t**3*h,
                             s**3*y+3*s*s*t*b+3*s*t*t*d+t**3*k))
        x,y=h,k
    if fill is None:tile.line(coords,ink,width)
    else:tile.shape(coords,fill,ink,width,0)


def follow_length(a,b):
    from .character_art import delta,normalized
    return normalized(delta(b,a))


def shaped_limb(tile,points,radii,base,outline,sw,warm,shadow):
    """Sculpted cubic strips over continuous IK joints with a fold/shade plane."""
    from .character_art import add,delta,mixp,normalized,perp
    n=[]
    for i,p in enumerate(points):
        d0=normalized(delta(p,points[i-1]),(0.,0.)) if i else (0.,0.)
        d1=normalized(delta(points[i+1],p),d0) if i+1<len(points) else d0
        n.append(perp(normalized(add(d0,d1,.93),d1)))
    # Variable width at the elbow/knee, continuously curved into the shin/forearm.
    l=[add(p,v,r) for p,v,r in zip(points,n,radii)]
    r=[add(p,v,-w) for p,v,w in zip(points,n,radii)]
    tile.shape(l+r[::-1],base,outline,sw,2)
    l2=[add(p,v,w*.25) for p,v,w in zip(points,n,radii)]
    tile.shape(l2+l[::-1],shadow,None,0,2)
    if sw<.52:return
    light=[add(p,v,-w*.52) for p,v,w in zip(points,n,radii)]
    tile.line(light,warm,max(.39,sw*.56))
    if len(points)==3:
        angle=sum(a*b for a,b in zip(follow_length(*points[:2]),follow_length(*points[1:])))
        if angle<.79:
            p=points[1]; w=radii[1]
            q=add(points[1],delta(points[-1],points[1]),.15)
            tile.line([add(p,n[1],-.29*w),p,add(q,n[1],.43*w)],outline,sw*.61)


def hand(tile,el,wr,size,sign,skin,edge,sw,style):
    from .character_art import add,perp
    d=follow_length(el,wr);n=perp(d)
    def uv(u,v):return add(add(wr,d,u*size),n,v*size*sign)
    if style=='point':
        path(tile,uv,(-.32,-.33),[
             (-.05,-.43,.19,-.39,.38,-.39),(.58,-.44,1.26,-.38,1.48,-.30),
             (1.62,-.25,1.60,-.10,1.45,-.09),(1.10,-.11,.85,-.13,.68,-.04),
             (.83,.14,.72,.38,.55,.37),(.46,.44,.30,.36,.20,.24),
             (-.01,.31,-.27,.24,-.32,-.33)],skin,edge,sw)
        if size>6:
            path(tile,uv,(.22,.10),[(.41,.12,.55,.20,.69,.20)],None,tint(skin,edge,.31),sw*.58)
        return
    curled=style in ('grip','hold','call')
    k=.74 if curled else 1.0
    path(tile,uv,(-.31,-.34),[
        (-.02,-.47,.21,-.41,.42,-.41),(.69,-.40,.99*k,-.37,1.05*k,-.17),
        (1.12*k,-.05,1.03*k,.08,1.03*k,.15),(1.04*k,.23,.92*k,.34,.79*k,.35),
        (.59*k,.38,.49*k,.26,.32,.25),(.46,.38,.57,.49,.43,.56),
        (.30,.65,.13,.50,.06,.38),(-.13,.31,-.36,.29,-.31,-.34)],
        skin,edge,sw)
    if size>6:
        depth=tint(skin,edge,.27)
        path(tile,uv,(.15,-.31),[(.45,-.28,.67*k,-.26,.92*k,-.17),
                                (.94*k,-.12,.93*k,-.06,.87*k,.01)],None,depth,sw*.61)
        path(tile,uv,(.30,.19),[(.52,.18,.63*k,.22,.80*k,.22)],None,depth,sw*.54)


def footwear(tile,cam,world,m,i,scale,base,edge,sw):
    from .poses import V
    from .character_art import add,delta,normalized,perp
    foot=m['feet'][i]
    heel=(foot[0],m['heel_y'][i],foot[2]);f=m['f'];r=m['r'];h=m['height']
    ankle=cam.point(foot);origin=cam.point(heel)
    if not ankle or not origin:return
    # Toe derives from world heading, not a camera-specific label. The sole
    # plane passes through the actual supported heel on hills, stairs and beds.
    def space(x,z,y):
        p=V(V(heel,r,h*x),f,h*z)
        if m.get('contact')=='terrain':
            height_delta=world.path_support((p[0],p[2]))-world.path_support((heel[0],heel[2]))
            p=(p[0],p[1]+clamp(height_delta,-.042,.042),p[2])
        return V(p,(0.,1.,0.),h*y)
    def q(x,z,y):return cam.point(space(x,z,y))
    shell=[q(x,z,y) for x,z,y in [(-.027,-.036,.009),(.027,-.036,.009),(.034,-.006,.009),
         (.034,.049,.009),(.026,.075,.011),(-.026,.075,.011),(-.034,.053,.009),(-.034,-.011,.009)]]
    if not all(shell):return
    toe=q(0,.072,.028)
    if toe is None:return
    d=normalized(delta(toe,ankle),(1.,0.));n=perp(d)
    # Physical projected footprint and a rounded ankle/quarter; foot size is
    # independent of the silhouette LOD.
    upper=[add(ankle,n,side*.022*scale) for side in (-1,1)]
    p=shell+upper+[toe]
    # convex outline of the boot's small projected support/ankle control
    # points; avoids a crossed lace polygon from the reverse angle.
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def half(data):
        out=[]
        for x in data:
            while len(out)>1 and cross(out[-2],out[-1],x)<=0:out.pop()
            out.append(x)
        return out[:-1]
    z=sorted(p)
    tile.shape(half(z)+half(reversed(z)),base,edge,sw,1)
    seam=[q(x,z,y) for x,z,y in [(-.027,.034,.016),(0,.064,.013),(.027,.034,.016)]]
    if all(seam):tile.line(seam,tint(base,(228,203,165),.24),max(.35,sw*.69))
    # Separate physical support plane avoids a sole being incorrectly hidden
    # by terrain because a whole foot inherited only shin depth.
    return [space(0.,-.027,.015),space(0.,.071,.016)]


def torso(tile,at,hip,chest,shoulders,mid,hipw,ink,fill,sw,angle,compressed,trim):
    """Cut cloth across the waist; dart/shadow and neckline follow torso yaw."""
    front=cos(radians(angle));turn=sin(radians(angle))
    def q(x,y):
        from .character_art import mixp
        a=mixp(hip,chest,clamp(y)); high=max(y-1.,0.)*.278
        low=min(y,0.)*.278
        return at(a,x,high+low)
    front_x=.035*turn
    path(tile,q,(-hipw,-.09),[
        (-hipw*.60,-.19,hipw*.57,-.17,hipw,-.08),
        (hipw*1.04,.06,mid,.26,mid,.39),
        (mid,.64,shoulders*.99,.78,shoulders,.91),
        (shoulders*.98,1.015,shoulders*.54,1.10,shoulders*.41,1.11),
        (shoulders*.11,1.08,-shoulders*.13,1.05,-shoulders*.38,1.10),
        (-shoulders*.62,1.075,-shoulders*.98,1.005,-shoulders,.89),
        (-shoulders*.97,.65,-mid,.54,-mid*1.04,.46),
        (-mid*1.01,.21,-hipw,.04,-hipw,-.09)],fill,ink,sw)
    dark=tint(fill,ink,.28);light=tint(fill,(246,212,168),.22)
    path(tile,q,(-shoulders*.74,.94),[
        (-shoulders*.68,.80,-mid*.68,.62,-mid*.66,.41),
        (-mid*.91,.20,-hipw*.53,.01,hipw*.72,-.045),
        (hipw*.19,-.105,-hipw*.60,-.10,-hipw*.86,-.045),
        (-hipw*.89,.27,-shoulders*.72,.64,-shoulders*.74,.94)],
        dark)
    if sw<.68:return
    k=compressed
    path(tile,q,(-mid*.68,.34+k*.14),[(-mid*.52,.23+k*.20,-mid*.07,.31+k*.16,mid*.23,.29+k*.06)],
         None,dark,sw*.73)
    path(tile,q,(-mid*.29,.07+k*.07),[(mid*.06,.035,mid*.52,.15,mid*.68,.18)],
         None,light,sw*.55)
    if front>-.35:
        w=shoulders*(.51-.15*abs(turn));y=1.04
        path(tile,q,(front_x-w,y),[(front_x-w*.61,.87,front_x+w*.47,.83,front_x+w,y*.99)],
             None,trim,sw*1.76)
        path(tile,q,(front_x-w*.93,y+.024),[(front_x-w*.56,.91,front_x+w*.42,.88,front_x+w*.95,y+.023)],
             None,light,sw*.61)
    else:
        path(tile,q,(-shoulders*.49,.87),[(-shoulders*.21,.80,shoulders*.14,.80,shoulders*.51,.87)],
             None,trim,sw*.67)


def tail(tile,p,design,art,skin,hair,light,outline,sw,time,lag):
    from .character_art import add
    if design['hair'] not in ('tie','long','scarf'):return
    turn=reproject(art['angle'])[1]
    forward=cos(radians(art['angle']))
    s=-turn
    phase=sin(time*5.8)*lag
    def a(u,v):return p(u+s*.030+phase*max(0.,-v*3.5),v)
    c=(-.012 if forward>.3 else -.003) if design['hair']=='tie' else -.019
    reach=-.134 if design['hair']=='tie' else -.175
    path(tile,a,(c-.030,.011),[(c-.074,-.03,c-.029,-.077,c-.065,reach+.025),
            (c-.021,reach+.015,c+.023,reach+.069,c+.026,-.05),
            (c+.020,-.006,c-.011,.025,c-.030,.011)],hair,outline,sw*.78)
    path(tile,a,(c-.021,-.025),[(c-.029,-.061,c-.001,-.106,c-.046,reach+.023)],
         None,light,sw*.73)


def reproject(angle):
    yaw=radians(angle)
    return cos(yaw),sin(yaw)


def portrait(tile,head,chest,scale,design,m,age,t,skin,hair,ink,sw,mouth):
    from .character_art import add,delta,normalized,perp
    # Anchored narrow adult head, not shrunk around its geometric center:
    # retain crown heights while keeping jaw and chin near the neck.
    _,_,_,hs=anatomy(design)
    yaw=m['head_angle'];fr,s=reproject(yaw);k=abs(s)
    axis=normalized(delta(head,chest));right=perp(axis)
    mode=design.get('face_shape','oval')
    width={'oval':1.,'round':1.095,'tapered':.94,'square':1.06}[mode]
    shift=.021*s
    def q(x,y):return add(add(head,right,x*width*scale*hs),axis,(.010+y*hs)*scale)
    def f(x,y):return q(x+shift,y)
    def contour(x,y):return q(x if s>=0 else -x,y)
    faceShade=tint(skin,ink,.20);reflect=tint(skin,(247,218,177),.22)
    hair_edge=tint(hair,ink,.57)
    sheen=tint(hair,(180,141,117),.25)
    crown=tint(hair,(145,106,89),.15)
    rear=fr<-.70
    if rear:
        # Nape/crown intermediate states remain a single silhouette; no
        # duplicate eyes, cheeks, split or alpha-dissolved faces.
        ear=(.037+.016*k)*(1 if s>=0 else -1)
        tile.oval(q(ear,-.011),right,axis,.009*scale,.014*scale,faceShade,ink,sw*.60)
        path(tile,contour,(-.039,.056),[(-.063,.035,-.060,-.040,-.024,-.061),
            (.005,-.072,.057,-.045,.057,-.010),(.061,.026,.049,.054,.029,.068),
            (.016,.080,-.021,.077,-.039,.056)],skin,ink,sw)
    else:
        w=.049-.003*k; jaw=.034 if mode=='square' else .026 if mode=='tapered' else .031
        for ei in (-1,1):
            if ei*s>0 and k>.55:continue
            tile.oval(q(ei*(w-.002),-.013),right,axis,.008*scale,.013*scale,faceShade,ink,sw*.55)
        path(tile,contour,(-w*.87,.042),[
            (-w*1.2,.005,-w*.89,-.040,-jaw,-.053),
            (-jaw*.44,-.067,.007+.009*k,-.067,.018+.014*k,-.057),
            (.033+.011*k,-.052,.045+.002*k,-.034,.048+.005*k,-.026),
            (.047+.005*k,-.023,.057+.010*k,-.019,.050+.018*k,-.014),
            (.044+.010*k,-.004,.053-.004*k,.012,w,.026),
            (w,.061,.036,.073,.014,.076),(-.011,.080,-.036,.067,-w*.87,.042)],
             skin,ink,sw)
        path(tile,q,(-w*.79,.027),[(-w*.93,-.026,-.033,-.059,.008,-.060),
             (.017,-.061,.022,-.056,.024,-.053),(-.009,-.055,-.026,-.031,-.032,-.005),
             (-.039,.002,-.032,.025,-w*.79,.027)],faceShade)
        path(tile,f,(-.015,.021),[(-.012,.038,.017,.040,.029,.022),(.023,.013,.009,.015,-.015,.021)],reflect)
    # Secondary hair volumes: biologically continuous crown and nape. The left
    # part belongs to the character; camera yaw does not flip the part randomly.
    cloth=design['hair']=='scarf'
    if cloth:
        path(tile,q,(-.051,.048),[(-.062,.008,-.06,-.039,-.044,-.062),
             (-.026,-.085,.014,-.077,.035,-.056),(.050,-.031,.050,.004,.052,.041),
             (.049,.080,-.037,.090,-.051,.048)],hair,hair_edge,sw*.82)
        if not rear:
            path(tile,f,(-.036,.037),[(-.046,.014,-.033,-.042,-.022,-.054),
                 (-.012,-.063,.029,-.055,.036,-.040),(.050,-.014,.044,.020,.036,.034),
                 (.018,.042,-.013,.040,-.036,.037)],skin,None,0)
            if scale>100:
                path(tile,q,(-.045,-.024),[(-.043,-.046,-.031,-.065,.009,-.065)],
                     None,sheen,sw*.65)
    cap=design['hair'] in ('short_part','crop')
    wave=design['hair']=='short_wave'
    cut=design['hair']
    peek=mix(.037,-.034,ease((.24-fr)/1.0,'smooth'))
    if cap or wave:peek+=.014*max(0.,fr)
    if cloth:peek-=.011

    peak=.075+(.006 if wave else -.003 if cap else .0)
    flow=.005 if wave else .012 if cap else .020
    part=.013*cos(radians(yaw))+.025*s
    peak+=.0035
    forelock=mix(-.015,.038,ease(k,'smooth'))
    profile=ease((k-.63)/.34,'smooth')
    def crown_point(x,y):
        # Near profile the forward temple sweeps back from the ridge over the eye.
        return q(x-.014*s*profile*clamp((s*x+.020)/.043)*clamp((.063-y)/.041),y)
    path(tile,crown_point,(-.048,-.013 if not rear else -.03),[
        (-.060,.002,-.057,.047,-.039,peak-.007),
        (-.030,peak+.020 if wave else peak+.006,-.023,peak+.016 if wave else peak+.008,part,peak),
        (.030,peak+.009 if wave else peak+.015,.047,peak-.009 if wave else peak,.053,.047),
        (.059,.026,.052,.013,.043,(.024 if wave else .016)*max(0.,fr)-.043*max(0.,-fr)),
        (.037,forelock+peek*.63,.029,peek+.006,part,peek+flow),
        (part-.008,peek+.002,-.016,peek-.001,-.032,peek-.015),
        (-.044,peek-.021,-.047,-.008,-.048,-.014 if not rear else -.03)],hair,hair_edge,sw*.95)
    path(tile,q,(-.039,.051),[(-.027,peak+.003,-.014,peak+.003,part,peak-.001),
        (-.002,peak-.008,-.025,.045,-.036,.040),(-.039,.045,-.040,.048,-.039,.051)],crown)
    if scale>90:
        for a,b in [(-.036,-.018),(-.024,-.011),(.043,.036)]:
            path(tile,q,(a,.047),[(b,.057,b,.066,part+(a*.22),peak-.008)],
                 None,sheen,sw*(.49 if cloth else .74))
        if fr<-.49 and cut=='tie':
            tail(tile,q,design,{'angle':yaw},skin,hair,sheen,hair_edge,sw,t,.007*m.get('liveness',0.))
            tile.oval(q(-.002-.021*s,-.019),right,axis,.009*scale,.005*scale,tint(hair,(99,142,145),.68))
    if fr<-.16 or scale<43:return
    lift,brow,affect,gaze=m['perception']
    closed=m['closed'] or (int(t*30)+design.get('blink_offset',57))%157<3
    # Features are progressively foreshortened at profile; the far eye's
    # contour shrinks into the nasal plane, not a floating second pupil.
    eyes=[(-1.,1.),(1.,1.)]
    for i,_ in eyes:
        far=i*s>0
        visibility=clamp(1.-k*(1.24 if far else .31))
        if visibility<.18:continue
        center=mix(i*.024,.031*s,k*k)
        center=mix(center,.016*s,profile)
        center+=.002*s*k
        cy=.009+(.0018 if not far else -.0007)*k
        e=.0104*visibility*(1.-.18*profile)
        ff=tint(skin,(252,240,213),.76)
        line=tint(hair,ink,.35)
        peak=cy+(.0061+.007*lift)*visibility
        bx=.018+.005*brow
        path(tile,f,(center-e,bx),[(center-e*.25,bx+.006,center+e*.23,bx+.005,center+e,bx+.0015-.006*brow)],
             None,line,sw*.77)
        if closed:
            path(tile,f,(center-e,cy),[(center-e*.29,cy-.005,center+e*.36,cy-.005,center+e,cy)],
                 None,line,sw*.72)
            continue
        path(tile,f,(center-e,cy),[(center-e*.41,peak,center+e*.42,peak,center+e,cy+.001),
             (center+e*.62,cy-.0048,center-e*.42,cy-.0045,center-e,cy)],ff,line,sw*.60)
        pupil=f(center+e*clamp(.19*s+.44*gaze,-.48,.48),cy+.0008)
        tile.oval(pupil,right,axis,.0040*scale*visibility,.0041*scale*hs,line)
        if scale>140:tile.oval(add(pupil,axis,.0014*scale),right,axis,.0011*scale,.0011*scale,(250,231,204))
        if design.get('portrait_age')=='older' and scale>145:
            path(tile,f,(center-e,cy-.009),[(center-e*.5,cy-.013,center+e*.32,cy-.013,center+e*.78,cy-.009)],
                 None,faceShade,sw*.43)
    # Pronounced nose construction and soft color plane, not a dot or triangle.
    n=.010*s; np=.012*k
    path(tile,f,(n+.001,.008),[(n-.001,.001,n+np*.22,-.009,n+np*.38,-.013),
                             (n+np*.14-.006,-.018,n+.004,-.021,n+.008,-.017)],
          None,tint(skin,ink,.38),sw*.62)
    center=.029*s
    def lip(x,y):return f(center+x*(.82+.18*max(0.,fr)),y+affect*(.0041*abs(x/.020)))
    if mouth is not None and scale>=94 and m['action'] not in ('sleep','lie_down','wake'):
        from .character_art import speech_lips
        def lips(x,y):return lip(x,y+.012)
        speech_lips(tile,lips,scale,0,mouth,skin,faceShade,ink,sw)
    elif m['action'] in ('call','startle') and age>.12:
        tile.oval(lip(0.,-.035),right,axis,.010*scale,.0058*scale,tint(faceShade,ink,.54))
    else:
        path(tile,lip,(-.017,-.035),[(-.009,-.038,-.004,-.035,0.,-.036),
                (.007,-.037,.012,-.035,.018,-.034)],None,tint(skin,ink,.49),sw*.84)
        path(tile,lip,(-.009,-.043),[(-.001,-.047,.006,-.045,.009,-.043)],
             None,reflect,sw*.65)
