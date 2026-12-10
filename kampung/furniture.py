"""Furniture uses identical dimensions for drawing and the contact rig."""
from .poses import Support
from .style import colour,tint

def draw(d,c,p,world,o,emit_surface=None):
    s=Support.create(o,world)
    l,v,h=s.long*.5,s.deep*.5,s.top
    x,y,z=s.origin
    depth=c.depth(s.origin) if c else 0.
    shade=tint(colour(o.get('material', '#6a5343')),p['haze'],min(.35,max(0,depth-11)*.015))
    wood=shade
    dark=tint(wood,p['ink'],.27)
    rim=tint(wood,p['bund'],.36)
    fabric=tint(colour(o.get('cloth','#907b79')),p['haze'],min(.25,max(0,depth-9)*.016))
    faces=[]
    def polygon(points,fill):
        pts=[s.at(*q) for q in points]
        if emit_surface is not None:
            emit_surface(pts,fill)
            return
        xy=c.polygon(pts)
        if len(xy)>=3:
            depth=sum(c.depth(a) for a in pts)/len(pts)
            faces.append((depth,xy,fill))
    def box(a,b,e,f,lower,upper,top,side):
        polygon([(a,e,upper),(b,e,upper),(b,f,upper),(a,f,upper)],top)
        for u0,w0,u1,w1 in ((a,e,b,e),(b,e,b,f),(b,f,a,f),(a,f,a,e)):
            polygon([(u0,w0,lower),(u1,w1,lower),(u1,w1,upper),(u0,w0,upper)],side)
    thick=.038 if o['kind']=='chair' else .059
    level=h-(.116 if o['kind']=='bed' else thick)
    for a in (-1,1):
        for b in (-1,1):
            u=a*(l-.078); vv=b*(v-.07)
            box(u-.039,u+.039,vv-.035,vv+.035,0,level,rim,dark)
    box(-l,l,-v,v,level-.020,level+thick,wood,dark)
    if o['kind']=='bed':
        box(-l+.023,l-.023,-v+.023,v-.023,level+.031,h,fabric,tint(fabric,p['ink'],.20))
        inv=-1 if o.get('head_end','negative')=='negative' else 1
        pi=inv*(l-.276)
        box(pi-.139,pi+.139,-v+.102,v-.105,h,h+.057,tint(fabric,p['sky_horizon'],.27),tint(fabric,wood,.25))
        # Blanket folded near the foot; contact plane remains the mattress, not a floating prop.
        a,b=sorted((-inv*(l-.085),-inv*(l-.40)))
        box(a,b,-v+.029,v-.029,h,h+.009,tint(fabric,p['leaf'],.46),tint(fabric,p['ink'],.25))
    else:
        box(-l,l,-v,v,h-.022,h,rim,wood)
        if o['kind']=='chair':
            back=-v+.037
            for a in (-1,1):
                u=a*(l-.061);box(u-.034,u+.034,back-.031,back+.031,0,h+.435,wood,dark)
            box(-l,l,back-.023,back+.023,h+.22,h+.437,rim,wood)
    for _,pts,col in sorted(faces,key=lambda q:q[0],reverse=True):
        d.polygon(pts,fill=col)
