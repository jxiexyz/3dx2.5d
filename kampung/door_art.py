"""Illustrated real-volume wooden leaves and matching lever hardware."""
from .style import colour,tint
from .door import HALF_T

def paint(draw,c,p,leaf,angle,press,emit_surface=None):
    deck=leaf.stage; cfg=leaf.data
    style=colour(cfg.get('color',deck.source.get('wall',p['wall'])))
    night=p.get('night',False) or p['sky_top'][0]<45
    base=tint(style,p['trim'],.35 if night else .22)
    edge=tint(base,p['ink'],.35)
    rail=tint(style,p['trim'],.67 if night else .53)
    light=tint(style,(207,153,94),.31 if night else .26)
    metal=tint((139,107,75),p['trim'],.49 if night else .25)
    shiny=tint((204,155,93),p['trim'],.24)
    width,height=leaf.width,leaf.height; low=0.009;half=HALF_T
    origin=lambda r,y,z:leaf.point(angle,r,y,z)
    parts=[]
    def face(points,col,detail=None):
        pts=[origin(*a) for a in points]
        if emit_surface is not None:
            parts.append((0,pts,col,detail))
            return
        xy=c.polygon(pts)
        if len(xy)>=3:parts.append((sum(c.depth(q) for q in pts)/len(pts),xy,col,detail))
    def plane(a,b,l,h,n,col,detail=None):face([(a,l,n),(b,l,n),(b,h,n),(a,h,n)],col,detail)
    def solid(a,b,l,h,v,w,top,side,other=None):
        plane(a,b,l,h,v,side)
        plane(a,b,l,h,w,other or side)
        for r in (a,b):face([(r,l,v),(r,l,w),(r,h,w),(r,h,v)],top)
        for y in (l,h):face([(a,y,v),(b,y,v),(b,y,w),(a,y,w)],top)
    # Front and rear planes hold opaque plank runs. The four edge faces make
    # thickness visible as the projected width of the face approaches zero.
    plane(0,width,low,height,-half,base,'front')
    plane(0,width,low,height,half,tint(base,p['trim'],.12),'back')
    for r in (0,width):
        face([(r,low,-half),(r,low,half),(r,height,half),(r,height,-half)],edge)
    for h in (low,height):
        face([(0,h,-half),(width,h,-half),(width,h,half),(0,h,half)],rail)
    cx,y,cz=origin(width*.5,height*.5,0.)
    ux,uy,uz=origin(width*.5,height*.5,1.)
    side=1 if c is None or (c.eye[0]-cx)*(ux-cx)+(c.eye[2]-cz)*(uz-cz)>0 else -1
    # Real bolts/hinges and two levers affixed at the same metric anchor as IK.
    for h in (.25,height-.27):
        solid(-.012,.050,h-.047,h+.045,-.033,.033,metal,rail)
    for s in (-1.,1.):
        pos=half*s; a,b=sorted((pos,pos+.022*s)); h=leaf.handle_h; u=leaf.grip_r
        solid(u-.030,u+.042,h-.097,h+.094,a,b,metal,edge)
        qa,qb=sorted((pos+.018*s,pos+.071*s))
        solid(u-.019,u+.024,h-.018,h+.033,qa,qb,metal,rail)
        # Maintain exact shared lever tip for both the pixels and the hand.
        import math
        a,b=sorted((pos+.054*s,pos+.084*s))
        dy=.104*math.sin(.36*press);dx=.104*math.cos(.36*press)
        for n in (a,b):
            face([(u+.019,h-.016,n),(u-dx-.016,h-dy-.015,n),
                  (u-dx-.016,h-dy+.021,n),(u+.019,h+.022,n)],shiny if s==side else metal)
        face([(u-dx-.014,h-dy-.014,a),(u-dx-.014,h-dy-.014,b),
              (u-dx-.014,h-dy+.02,b),(u-dx-.014,h-dy+.02,a)],metal)
    # A held slab is shaded by its orientation (bounded so a dusk leaf remains legible).
    for _,xy,fill,detail in sorted(parts,key=lambda q:q[0],reverse=True):
        if emit_surface is None:draw.polygon(xy,fill=fill)
        else:emit_surface(xy,fill)
        if detail is None:continue
        n=-half if detail=='front' else half
        if emit_surface is not None:n*=1.10
        def band(a,b,l,h,col):
            pts=[origin(a,l,n),origin(b,l,n),origin(b,h,n),origin(a,h,n)]
            if emit_surface is not None:
                emit_surface(pts,col)
                return
            poly=c.polygon(pts)
            if len(poly)>=3:draw.polygon(poly,fill=col)
        count=max(3,round(width/.197))
        for i in range(count):
            a,b=i*width/count,(i+1)*width/count
            v=(i*i*9+13*i+2)%11/10
            band(a,b,low,height,tint(fill,edge,.08+v*.19))
            if i:band(a,a+.009,low,height,tint(fill,edge,.78))
        for h in (.18,height-.23):
            band(.08,width-.08,h,h+.087,rail)
            band(.08,width-.08,h+.087,h+.099,tint(fill,light,.45))
        for u in (0,width-.061):
            band(u,u+.061,low,height,tint(fill,rail,.54))
