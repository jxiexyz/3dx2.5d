"""Paint projected forearms and portable evidence; no floating bitmap hands."""
import math
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance
from .captions import font
from .character_art import Tile,mixp,normalized,delta,add,perp
from . import bilik,bilik_art,rimba_look,phone_layout
from .style import colour,tint

def _skin(design,p):
    base=rimba_look.actor(p,colour(design['skin']))
    shirt=rimba_look.actor(p,colour(design['shirt']))
    return base,shirt,tint(shirt,p['ink'],.36)

def _card(h):
    from .pov import dimensions
    sw,sh=dimensions(h.item)
    a=h.c.point(h.point(-sw*.5,sh*.5))
    b=h.c.point(h.point(sw*.5,-sh*.5))
    return a,b

def _arm(tile,c,grip,radius,side,skin,shirt,ink):
    out=(c.width*(-.18 if side<0 else 1.18),c.height*1.115)
    elbow=mixp(grip,out,.59)
    u=normalized(delta(grip,elbow))
    v=perp(u)
    ends=[]
    for pt,width in ((out,radius*1.65),(elbow,radius*1.18),(grip,radius*.59)):
        ends.append((add(pt,v,-width),add(pt,v,width)))
    tile.shape([q[0] for q in ends]+[q[1] for q in ends[::-1]],skin,ink,radius*.07,2)
    # Cloth overlaps the same forearm at its cuff; one connected shape extends out of frame.
    fold=mixp(elbow,grip,.31)
    f0,f1=add(fold,v,-radius*.99),add(fold,v,radius*.99)
    tile.shape([ends[0][0],ends[1][0],f0,f1,ends[1][1],ends[0][1]],shirt,ink,radius*.08,2)
    tile.line([f0,add(fold,u,radius*.12),f1],tint(shirt,ink,.33),radius*.073)
    palm=add(grip,u,radius*.36)
    tile.oval(palm,v,u,radius*.68,radius*.85,skin,ink,radius*.065)
    return u,v

def _finger(tile,a,b,w,col,ink):
    u=normalized(delta(b,a));v=perp(u)
    tile.shape([add(a,v,-w*.65),add(add(b,u,w*.18),v,-w*.56),add(b,u,w*.37),
                add(add(b,u,w*.14),v,w*.55),add(a,v,w*.68)],col,ink,max(.55,w*.12),2)

def _fit(d,text,px,maxw,minpx):
    while px>minpx and d.textlength(text,font=font(px))>maxw:px-=1
    rendered=text
    while len(rendered)>2 and d.textlength(rendered,font=font(px))>maxw:
        rendered=rendered[:-2]+'…'
    return rendered,font(px)

def _page_text(dst,screen):
    w,h=dst.size; d=ImageDraw.Draw(dst)
    stroke='#314b50';dark='#17282e'
    title,typ=_fit(d,screen['title'],max(8,round(w*.136)),w*.69,6)
    d.text((w*.165,h*.29),title,font=typ,fill=dark)
    for i,line in enumerate(screen['body']):
        text,typ=_fit(d,line,max(7,round(w*.106)),w*.69,6)
        d.text((w*.167,h*(.46+i*.131)),text,font=typ,fill=stroke)


def _display(img,rect,screen,frame=None):
    l,t,r,b=rect;w=r-l;h=b-t
    if w<30 or h<49:return
    face=Image.new('RGB',(w,h),'#202d36');d=ImageDraw.Draw(face)
    d.rounded_rectangle((0,0,w-1,h-1),radius=max(3,round(w*.085)),fill='#cadad7')
    d.rounded_rectangle((round(w*.11),round(h*.22),round(w*.89),round(h*.76)),
                        radius=max(3,round(w*.045)),fill='#ecf0e3')
    d.line((w*.35,h*.11,w*.65,h*.11),fill='#748b89',width=max(1,round(w*.018)))
    layout=isinstance(frame,phone_layout.LayoutFrame)
    if layout:
        phone_layout.draw(face,frame)
    elif frame is not None and frame.page.get('reels'):
        from .phone_reels import draw
        draw(face,frame.page,frame.age)
    elif frame is None or frame.progress>=1.:
        _page_text(face,screen if frame is None else frame.page)
    else:
        # Only the panel content scrolls. Viewport, body and grip never move.
        area=round(w*.125),round(h*.255),round(w*.875),round(h*.748)
        mw,mh=area[2]-area[0],area[3]-area[1]
        pane=Image.new('RGBA',(mw,mh))
        offset=round(mh*frame.progress)*frame.direction
        for page,dy in ((frame.previous,-offset),(frame.page,frame.direction*mh-offset)):
            ink=Image.new('RGBA',(w,h))
            _page_text(ink,page)
            pane.alpha_composite(ink.crop(area),(0,dy))
        face.paste(pane,area[:2],pane)
    if not layout and (frame is None or not frame.page.get('reels')):
        d.rounded_rectangle((w*.43,h*.889,w*.57,h*.912),radius=max(1,round(w*.028)),fill='#748885')
    mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=max(3,round(w*.085)),fill=255)
    if frame is not None and frame.brightness!=1.:
        face=ImageEnhance.Brightness(face).enhance(frame.brightness)
    img.paste(face,(l,t),mask)

def card(img,h,p,design):
    c=h.c
    ai,bi=_card(h)
    if not ai or not bi:return
    x0,y0=ai;x1,y1=bi
    if y0>=c.height or y1<0 or h.stage and (x1<=0 or x0>=c.width):return
    width=x1-x0; height=y1-y0
    if h.stage and (width<1. or height<1.):return
    sign=-1 if h.side=='left' else 1
    edge=x0 if sign<0 else x1
    grip=(edge+sign*width*.29,y0+height*.79)
    skin,cloth,ink=_skin(design,p)
    lip=tint(skin,p['ink'],.26); material=colour(h.item['color'])
    crop_points=[ai,bi,grip,(c.width*(-.18 if sign<0 else 1.18),c.height*1.11)]
    tile=Tile(img,crop_points,width*.27+5.)
    if not tile.ok:return
    _arm(tile,c,grip,width*.38,sign,skin,cloth,ink)
    if h.item['kind']=='phone':
        corner=min(height,width)*.14
        a,b=tile.xy((x0,y0)); q,r=tile.xy((x1,y1))
        tile.draw.rounded_rectangle((a,b,q,r),radius=max(1,round(corner*tile.upscale)),
                              fill=material,outline=ink,width=max(1,round(width*.032*tile.upscale)))
    else:
        def shape(points):return [(x0+u*width,y0+v*height) for u,v in points]
        for part in h.item['shapes']:
            tile.shape(shape(part['points']),colour(part['color']),ink,max(.4,width*.016),0)
    tile.paste()
    if h.item['kind']=='phone':
        screen=(round(x0+width*.083),round(y0+height*.061),round(x1-width*.082),round(y1-height*.053))
        _display(img,screen,h.item['screen'],h.display)
    # Interlocked fingers stay fixed. Only an authored thumb cue may move
    # across the lower glass, independently of the grip and phone body.
    base=(edge+sign*width*.26,y0+height*.926)
    tip=(edge-sign*width*.183,y0+height*.837)
    pad=width*.083
    bounds=[(edge-width*.32,y0+height*.50),(edge+width*.32,y0+height*.96)]
    if h.touch:
        l,t,r,b=screen
        x,y=h.touch.target
        touch=(l+(r-l)*x,t+(b-t)*y)
        gain=h.touch.amount
        base=add(base,(-sign*width*.048,-height*.012),gain)
        guide=normalized(delta(touch,base))
        # The rounded drawing extends beyond its endpoint, so position the
        # pad cap (not the underlying segment joint) at the screen target.
        pad*=1.-.10*float(h.touch.pressed)
        touch=add(touch,guide,-pad*.37)
        tip=mixp(tip,touch,gain)
        tip=add(tip,(0.,-height*.030),math.sin(gain*math.pi))
        bounds.extend((base,tip))
    tuck=Tile(img,bounds,width*.06+4)
    if not tuck.ok:return
    for k in range(2):
        a=(edge+sign*width*.23,y0+height*(.73+k*.103))
        b=(edge-sign*width*.125,y0+height*(.68+k*.103))
        _finger(tuck,a,b,width*(.069-.009*k),skin,lip)
    # Opposing thumb lies below the caption/card area and joins the palm.
    _finger(tuck,base,tip,pad,skin,lip)
    tuck.paste()

def torch(img,h,p,design):
    c=h.c;o=h.point(0,0,-.035)
    target=h.aim if h.aim else c.look
    diff=tuple(b-a for a,b in zip(o,target));length=math.sqrt(sum(x*x for x in diff))
    direction=tuple(d/max(.01,length) for d in diff)
    end=tuple(x+d*.176 for x,d in zip(o,direction))
    p0,p1=c.point(o),c.point(end)
    if not p0 or not p1 or min(p0[1],p1[1])>c.height:return
    f=c.pixels(o);width=.032*f
    u=normalized(delta(p1,p0),(0.,-1.)); v=perp(u)
    sign=-1 if h.side=='left' else 1
    grip=add(mixp(p0,p1,.29),v,sign*width*.51)
    skin,cloth,ink=_skin(design,p)
    mat=colour(h.item['color'])
    tile=Tile(img,[p0,p1,grip,(c.width*(-.18 if sign<0 else 1.18),c.height*1.11)],width*2+5.)
    if not tile.ok:return
    _arm(tile,c,grip,width*1.17,sign,skin,cloth,ink)
    tile.shape([add(p0,v,-width*.61),add(p1,v,-width*.91),
                add(p1,v,width*.93),add(p0,v,width*.60)],mat,ink,width*.10,2)
    tip=mixp(p0,p1,.82)
    tile.oval(tip,v,u,width*.91,width*.28,tint(mat,'#9fad9b',.26),ink,width*.105)
    crown=add(p1,u,-width*.075)
    tile.oval(crown,v,u,width*.87,width*.24,tint(mat,ink,.32),ink,width*.08)
    tile.line([add(crown,v,-width*.63),add(add(crown,u,width*.17),v,width*.12),
               add(crown,v,width*.59)],tint(mat,'#d1d8b7',.40),width*.092)
    cap=mixp(p0,p1,.14)
    tile.line([add(cap,v,-width*.64),add(cap,v,width*.64)],tint(mat,ink,.38),width*.13)
    tile.oval(p0,v,u,width*.64,width*.27,tint(mat,ink,.44),ink,width*.11)
    for k in (.30,.48,.67):
        a=mixp(p0,p1,k); tile.line([add(a,v,-width*.56),add(a,v,width*.64)],tint(mat,ink,.32),width*.07)
    base=mixp(p0,p1,.28);tip=mixp(p0,p1,.51)
    _finger(tile,add(base,v,sign*width*.93),add(base,v,-sign*width*.43),width*.28,skin,tint(skin,ink,.25))
    _finger(tile,add(tip,v,sign*width*.83),add(tip,v,-sign*width*.34),width*.25,skin,tint(skin,ink,.25))
    tile.paste()

def walk_grip(img,c,beam,p,design):
    # Illustrated forearm and fingertips are tied to the projected grip of
    # the depth-tested native barrel. The light always uses its real lens.
    body=beam['body'];axis=beam['axis']
    front=tuple(x+y*.12 for x,y in zip(body,axis))
    u0,u1=c.point(body),c.point(front)
    if u0 is None or u1 is None or u0[1]>c.height*1.08:return
    q=c.pixels(body);r=.033*q
    u=normalized(delta(u1,u0),(0.,-1.));v=perp(u)
    sign=-1. if beam['side']=='left' else 1.
    if v[0]*sign<0:v=(-v[0],-v[1])
    grip=add(u0,v,r*.88)
    skin,shirt,ink=_skin(design,p)
    tile=Tile(img,[u0,u1,grip,(c.width*(-.18 if sign<0 else 1.18),c.height*1.11)],r*2.5+4)
    if not tile.ok:return
    _arm(tile,c,grip,r,sign,skin,shirt,ink)
    for i in (-.41,.06,.47):
        a=add(u0,u,r*i)
        _finger(tile,add(a,v,r*.93),add(a,v,-r*.17),r*.20,skin,tint(skin,ink,.28))
    tile.paste()


def paint(img,holds,p,design):
    for h in holds:
        if h.item['kind']=='flashlight':torch(img,h,p,design)
        else:card(img,h,p,design)

def illuminate(img,c,deck,side,polygon,lamps):
    items=[b for b in lamps if b['building']==deck.source['id'] and b['side']==side]
    if not items:return
    box=bilik_art._bounds(polygon,c)
    if not box:return
    x,y,x1,y1=box
    uv=bilik_art._uv_grid(deck,side,c,x,y,x1-x,y1-y)
    if uv is None:return
    u,v=uv; power=np.zeros((y1-y,x1-x),np.float32)
    for l in items:
        ru,rv=l['at'];radius=l['radius']
        r=((u-ru)**2+(v-rv)**2)/(radius*radius)
        power+=np.nan_to_num(np.maximum(0.,1.-r)**1.42)*l['strength']
    if not np.any(power>.004):return
    warm=np.array([87,80,62],np.float32)
    patch=np.asarray(img.crop(box),np.float32)+np.minimum(.9,power)[:,:,None]*warm
    mask=Image.new('L',(x1-x,y1-y));ImageDraw.Draw(mask).polygon([(a-x,b-y) for a,b in polygon],fill=255)
    img.paste(Image.fromarray(np.clip(patch,0,255).astype('uint8')),(x,y),mask)
