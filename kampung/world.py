"""Composable rural scenery. World x/z are metres; all props keep their anchors."""
import math
import random
from PIL import ImageDraw
from .style import tint,colour
from .stilt_stage import Deck
from . import rimba_look, place, timber

def poly(draw,c,pts,fill):
    xy=c.polygon(pts)
    if len(xy)>=3:draw.polygon(xy,fill=fill)

def ground(draw,c,points,fill,y=0.):poly(draw,c,[(x,y,z) for x,z in points],fill)

def line(d,c,pts,fill,width=1):
    points=[c.point(p) for p in pts]
    if all(p is not None for p in points):d.line(points,fill=fill,width=max(1,round(width)),joint="curve")

def reach(a):
    u,v=a['at'];return (u,0.,v)

def faded(base, pal, dist, cap=.62):
    return tint(base,pal['haze'],min(cap,max(0.,dist-11)*.010))

class World:
    def __init__(self, data):
        from . import route_continuity
        if data.get("environment"):
            from .environment import grow
            data=grow(data)
        data=route_continuity.expand(data)
        self.data=data
        from .pov import portable
        self.portable=portable(data)
        self.objects={o['id']:o for o in data.get('objects',[])}
        self.decks=[Deck.from_obj(o) for o in self.objects.values() if o['kind'] in timber.HOUSES]
        timber.compile(self)
        self.window_lights=()
        from . import set_direction
        if set_direction.uses_layout(data):
            set_direction.fixed_props(self)
            self.window_lights=set_direction.window_lights(self)
        self.landform=None
        if data.get('landform'):
            from .landform import Landform
            self.landform=Landform(data['landform'])
        self.fields=[]
        for f in data.get('fields',[]):
            rng=random.Random(f.get('seed',100))
            (x0,z0),(x1,z1)=f['bounds']
            dx,dz=f.get('spacing',[.42,.58])
            rows=[]
            for iz in range(1,math.ceil((z1-z0)/dz)):
                for ix in range(1,math.ceil((x1-x0)/dx)):
                    x=x0+ix*dx+rng.uniform(-.12,.12)*dx
                    z=z0+iz*dz+rng.uniform(-.16,.16)*dz
                    if x<x1 and z<z1:
                        rows.append((x,z,rng.uniform(.67,1.2)*f.get('plant_height',.26),
                                     rng.uniform(.6,1.1),rng.random()))
            self.fields.append((f,rows))
        self.paving={}
        if any('paving' in r or r.get('worn') for r in data.get('paths',())):
            from .three_ground import compile_ribbons
            self.paving=compile_ribbons(self)
        if route_continuity.opted(data):route_continuity.joins(self)
        self.path_textures={}
        for route in data.get("paths",[]):
            if route['id'] in self.paving:continue
            rng=random.Random(route['id'])
            surface=[]
            w=route['width']
            for a,b in zip(route['points'],route['points'][1:]):
                dx,dz=b[0]-a[0],b[1]-a[1]; length=math.hypot(dx,dz)
                if length<=0.001: continue
                for n in range(max(5,int(16*length*w))):
                    q=rng.random();off=w*(rng.random()-.5)*.91
                    x=a[0]+dx*q+dz/length*off;z=a[1]+dz*q-dx/length*off
                    surface.append((x,z,rng.uniform(.024,.103),rng.random()))
            self.path_textures[route['id']]=surface
        self.canopies={}
        for o in self.objects.values():
            if o['kind'] in ("bamboo","tree"):
                rng=random.Random(o.get('seed',725));h=o['height']
                stems=[];clusters=[]
                count=o.get('stems',8 if o['kind']=="bamboo" else 2)
                width=o.get('spread',h*.56)
                for j in range(count):
                    ci=(j/max(1,count-1)-.5)*2
                    start=ci*width*(.16 if o['kind']=="bamboo" else .04)+rng.uniform(-.14,.14)
                    end=ci*width*.55+rng.uniform(-.22,.24)
                    tall=h*rng.uniform(.77,1.04)
                    zoff=rng.uniform(-.34,.34)
                    stems.append((start,end,tall,zoff,rng.random()))
                    for level in (.55,.66,.77,.88,.96):
                        for k in range(7):
                            spread=(.79 if o["kind"]=="tree" else .51)*width/(1+level)
                            clusters.append((end*level**1.6+rng.gauss(0,spread*.26),
                                tall*level+rng.uniform(-.24,.21), zoff+rng.uniform(-.6,.6),
                                .30+width*rng.uniform(.13,.19),rng.randrange(5),rng.random()))
                leaves={}
                for n in range(5):
                    branches=[]
                    for _ in range(9):
                        px=rng.uniform(-1,1); py=rng.uniform(-.47,.47)*(1-.45*abs(px))
                        branches.append((px,py,rng.uniform(.27,.56),rng.uniform(-1.25,1.35),rng.uniform(.26,.43)))
                    leaves[n]=branches
                self.canopies[o['id']]=(stems,clusters,leaves)
        from .dressing import compile_world
        self.dressing=compile_world(self)
        self.weather=None
        if data.get('weather'):
            from .weather import Climate
            self.weather=Climate(self)
        self.neighbors={}
        if any(o['kind']=='neighbor_house' for o in data.get('objects',())):
            from .three_settlement import compile_world
            self.neighbors=compile_world(self)
        self.old_trees={}
        if any('old_growth' in o for o in data.get('objects',())):
            from .three_trees import assemble
            self.old_trees=assemble(self)
        self.debris=None
        if self.weather and self.weather.cfg.get('debris'):
            from .three_wind import Debris
            self.debris=Debris(self)
        self.environment=None
        if data.get("environment"):
            from .environment import Staging
            self.environment=Staging(self,data["environment"])
        self.cover=None
        if data.get('ground_cover'):
            from .ground_cover import Cover
            self.cover=Cover(self,data['ground_cover'])
        from .environment_materials import Plan as MaterialPlan, world_spec
        self.material_plan=MaterialPlan(self) if world_spec(data) else None
        self.signs=()
        if data.get('signage'):
            from .signage import compile as compile_signs
            self.signs=compile_signs(self)

    def path_support(self,at,continuous=False):
        for stage in self.decks:
            y=stage.support(at,continuous)
            if y is not None:return y
        if self.yard:
            support=self.yard.support(at)
            if support is not None:return support
        if self.landform and self.landform.bridge:
            deck=self.landform.bridge.support(at)
            if deck is not None:return deck
        base=self.landform.base(at) if self.landform else 0.
        x,z=at
        for p in self.data.get("paths",[]):
            if p['id'] in self.paving:
                y=self.paving[p['id']].support(at)
                if y is not None:return y
                continue
            pts=p['points']; half=p['width']*.5
            for a,b in zip(pts,pts[1:]):
                dx=b[0]-a[0]; dz=b[1]-a[1]
                l=dx*dx+dz*dz
                t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/l)) if l else 0.
                if math.hypot(x-a[0]-dx*t,z-a[1]-dz*t)<=half:return base+p.get('rise',.04)
        return base

    def landscape(self,img,c,p,t,wind):
        soil=self.data.get('earth_material')
        if soil:
            from . import earth
            if self.weather:
                rain=self.weather.conditions(t).rain
                if rain:soil={**soil,'damp':min(1.,soil.get('damp',.15)+.41*rain)}
            p={**p,'soil':earth.tone(soil,p)}
        d=ImageDraw.Draw(img); w,h=img.size
        horizon=c.horizon;dx,dz,_=c.basis
        def painted_form():
            if self.landform:
                from . import landform_art as art
                if self.landform.terrain:art.terrain(d,c,p,self.landform)
                if self.landform.water:
                    art.banks(d,c,p,self.landform)
                    art.water(img,c,p,self.landform.water,self,t,wind)
        if self.data.get('setting'):
            place.paint_land(img,d,c,p,self.data)
            painted_form()
            for f,rows in self.fields:
                self.field(d,c,p,t,wind,f,rows)
            for patch in self.data.get('ground',[]):
                self.ground_patch(d,c,p,patch)
            for path in self.data.get('paths',[]):
                self.path(d,c,p,path,clean=True)
            if self.yard:
                from .timber_art import paint_yard
                paint_yard(d,c,p,self.yard,soil)
            if soil:earth.paint(img,c,p,self)
            if self.cover:
                from .ground_cover import paint
                paint(img,c,p,self.cover,t,wind,weather=self.weather)
            return d
        # Hills are distant backdrops with minute lateral drift; foreground below is projected.
        for i in range(3):
            y = max(-h,min(2*h,horizon+h*(i*.024-.026)))
            pts=[]
            for x in range(-32,w+33,32):
                u=(x/w+dx*.32)*7
                yy=y-h*(.047+i*.005)*(math.sin(u*.76+i*.81)*.61+
                      math.sin(u*1.7+i*.5)*.19+math.sin(u*2.86-i)*.09)
                pts.append((x,yy))
            base=p['hill_far'] if i==0 else tint(p['hill_far'],p['hill_near'],i*.43)
            d.polygon(pts+[(w,h),(0,h)],fill=base)
        # The horizon is continuous; paints the visible ground in front of the last ridge.
        d.rectangle((0,max(0,min(h,horizon+h*.043)),w,h),fill=p['soil'])
        extent=self.data.get("extent",75.)
        ground(d,c,[(-extent,-extent),(extent,-extent),(extent,extent),(-extent,extent)],p['soil'])
        painted_form()
        for f,rows in self.fields:
            self.field(d,c,p,t,wind,f,rows)
        for patch in self.data.get('ground',[]):
            self.ground_patch(d,c,p,patch)
        for path in self.data.get('paths',[]):
            self.path(d,c,p,path)
        if self.yard:
            from .timber_art import paint_yard
            paint_yard(d,c,p,self.yard,soil)
        if soil:earth.paint(img,c,p,self)
        if self.cover:
            from .ground_cover import paint
            paint(img,c,p,self.cover,t,wind,weather=self.weather)
        return d

    def field(self,d,c,p,t,wind,f,rows):
        (x0,z0),(x1,z1)=f['bounds']
        ground(d,c,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)],colour(f.get('water',p['paddy'])),.009)
        # Subtle bands recede and pick up the sunset color without opaque flat blocks.
        for k in range(1,15):
            z=z0+(z1-z0)*k/16
            a=x0+(x1-x0)*(.035+.12*(k%3)/3)
            b=x1-(x1-x0)*(.022+.16*(k%5)/5)
            end=min(z1,z+.033+(k%4)*.035)
            ground(d,c,[(a,z),(b,z),(b,end),(a,end)],tint(p['paddy'],p['paddy_shine'],.18+(k%5)*.048),.012)
        # Ground stamps are projected; stems are rooted and bend on the authored wind.
        for x,z,h,var,v in rows:
            base=c.point((x,.013,z))
            if base is None:continue
            bx,by=base
            if bx<-30 or bx>c.width+30 or by>c.height+25 or by<-5:continue
            dep=c.depth((x,0,z)); pix=(c.height*c.lens/dep)
            if pix*h<1.32:continue
            ink=faded(tint(p['seed'],p['bund_edge'],v*.45),p,dep,.44)
            ss=(math.sin(t*1.7+x*.9+z*.16)*.035+wind*.15)*pix*h
            dy=h*pix
            for spread in (-.34,-.16,.16,.32):
                edge=spread*dy*var+ss
                d.line([(bx,by),(bx+edge*.73,by-dy*.69),(bx+edge,by-dy*(.92-abs(spread)*.48))],
                        fill=ink,width=max(1,round(pix*.007)))
            if dy>4.1:d.line([(bx,by),(bx+ss*.72,by-dy)],fill=tint(ink,p['seed'],.19),width=1)

    def ground_patch(self,d,c,p,patch):
        fill=colour(patch.get('color',p['dry']));rise=patch.get('height',.012)
        if self.landform and self.landform.terrain:
            poly(d,c,[(x,self.landform.base((x,z))+rise,z) for x,z in patch['points']],fill)
        else:ground(d,c,patch['points'],fill,rise)

    def path(self,d,c,p,r,clean=False):
        if self.landform:
            from .landform_art import path
            path(d,c,p,self.landform,r)
            return
        half=r['width']*.5
        rise=r.get('rise',.04)
        points=r['points']
        def sides(s):
            ans=[]
            for i,a in enumerate(points):
                b=points[max(0,i-1)]; e=points[min(len(points)-1,i+1)]
                dx,dz=e[0]-b[0],e[1]-b[1]; norm=math.hypot(dx,dz) or 1.
                ans.append((a[0]+s*half*dz/norm,a[1]-s*half*dx/norm))
            return ans
        left,right=sides(-1),sides(1)
        top=colour(r.get('color',p['bund']))
        edge_colour=tint(top,p['ink'],.33) if clean else p['bund_edge']
        for j in range(1,len(left)):
            for edge in (left,right):
                a,b=edge[j-1],edge[j]
                poly(d,c,[(a[0],0,a[1]),(b[0],0,b[1]),(b[0],rise,b[1]),(a[0],rise,a[1])],edge_colour)
            ground(d,c,[left[j-1],right[j-1],right[j],left[j]],top,rise)
            a,b=left[j-1],left[j]
            if not clean:line(d,c,[(a[0],rise+.001,a[1]),(b[0],rise+.001,b[1])],tint(p['bund'],p['seed'],.29),1)
        if clean:return
        dust=colour(r.get('color',p['bund']))
        for x,z,radius,u in self.path_textures[r['id']]:
            pp=(x,rise+.001,z); pt=c.point(pp)
            if pt is None:continue
            xx,yy=pt
            if xx<0 or xx>=c.width or yy<0 or yy>=c.height:continue
            a=min(14,c.pixels(pp)*radius)
            if a<.75: continue
            filling=tint(dust,p['bund_edge'] if u<.76 else p['seed'],.05+u*.10)
            d.polygon([(xx-a,yy),(xx-a*.13,yy-a*.15),(xx+a,yy-a*.05),(xx+a*.52,yy+a*.12)],fill=filling)

    def plant(self,d,c,p,o,t,wind):
        x,z=o['at']; q=self.canopies[o['id']]
        floor=self.path_support((x,z)) if self.yard or self.landform else 0.
        depth=c.depth((x,floor,z))
        scale=c.pixels((x,floor,z))
        if scale is None:return
        h=o['height']; root=c.point((x,floor,z))
        extent=scale*(o.get('spread',h*.56)+2*h)
        if not -extent<root[0]<c.width+extent or root[1]>c.height+extent:return
        foliage=colour(o.get('leaf_color',p['leaf']))
        bamboo=colour(o.get('stem_color',p['bamboo']))
        tree=o['kind']=="tree"
        gust=wind*(math.sin(t*1.14+z*.8+x*.15)*.44+.56)
        climate=self.weather
        wx,wz=climate.wind_field(t,(x,z)) if climate else (0.,0.)
        for a,b,tall,zz,var in q[0]:
            sw=gust*tall*.068
            foot=self.path_support((x+a,z+zz)) if self.yard or self.landform else 0.
            k=.175*tall if climate else 0.
            pts=[(x+a,foot,z+zz),
                 (x+a*.6+b*.40+sw*.29+wx*k*.225,floor+tall*.48,z+zz+wz*k*.225),
                 (x+b+sw+wx*k,floor+tall,z+zz+wz*k)]
            stem=faded(tint(bamboo,p['bund_edge'],var*.38),p,depth,.53)
            dia=(.19 if tree else .061)*scale
            line(d,c,pts,stem,dia*(.9+.35*var))
            line(d,c,[(px+.027,y,pz) for px,y,pz in pts],
                 faded(tint(bamboo,p['bamboo_lit'],.61),p,depth,.48),dia*.23)
            if not tree and scale>22:
                for i in range(1,8):
                    phase=i*.114; y=floor+tall*phase
                    px=x+a+(b-a)*phase+(sw+wx*k)*phase*phase
                    pz=z+zz+wz*k*phase*phase
                    line(d,c,[(px-.035,y,pz),(px+.05,y+.012,pz)],stem,1.)
        for ox,y,zz,span,var,sh in q[1]:
            carry=.175*h*(y/h)**1.75 if climate else 0.
            sprig=.042*y*math.hypot(wx,wz)*math.sin(t*2.57+ox*1.21+zz)
            px=x+ox+gust*y*.066+wx*carry+sprig
            pivot=c.point((px,y+floor,z+zz+wz*carry))
            if pivot is None:continue
            xx,yy=pivot
            ss=span*scale
            if ss<1.5 or xx<-ss or xx>c.width+ss or yy<-ss or yy>c.height+ss:continue
            if rimba_look.enabled(p):
                base=faded(tint(foliage,p['bamboo_lit'],sh*(.25 if p['night'] else .38)),p,depth,.50)
                if ss<4:
                    d.ellipse((xx-ss*.68,yy-ss*.28,xx+ss*.68,yy+ss*.28),fill=base)
                else:
                    rimba_look.canopy_cluster(d,p,xx,yy,ss,base,var,sh>.46,t)
                continue
            base=faded(tint(tint(foliage,p['bund_edge'],.17),p['bamboo_lit'],sh*.29),p,depth,.56)
            if ss<9:
                d.ellipse((xx-ss*.62,yy-ss*.23,xx+ss*.62,yy+ss*.24),fill=base)
                continue
            for u,v,ln,theta,m in q[2][var]:
                ox,oy=xx+u*ss,yy+v*ss
                tx=math.cos(theta)*ln*ss
                ty=math.sin(theta+gust*.15)*ln*ss
                cr=m*ss*(.58 if tree else .37)
                d.polygon([(ox-tx*.38,oy-ty*.38),(ox+tx*.13-cr*.17,oy+ty*.13-cr),
                       (ox+tx,oy+ty),(ox+tx*.27+cr*.15,oy+ty*.27+cr*.80)],fill=base)

    def house(self,d,c,p,o):
        x,z=o['at']; y=o.get('rise',.15)
        wd,dep,h=o.get('dimensions',[3.5,2.6,2.45])
        ax,bx=x-wd*.5,x+wd*.5
        az,bz=z-dep*.5,z+dep*.5
        e=y+h; ridge=e+wd*.27
        cu=c.coordinates((x,0,z))[2]
        fd=lambda col: faded(col,p,cu,.58)
        wall=fd(colour(o.get('wall',p['wall']))); roof=fd(colour(o.get('roof',p['roof'])))
        dark=tint(wall,p['trim'],.29)
        panels=[([(ax,y,az),(bx,y,az),(bx,e,az),(ax,e,az)], wall),
           ([(ax,y,bz),(bx,y,bz),(bx,e,bz),(ax,e,bz)],dark),
           ([(ax,y,az),(ax,y,bz),(ax,e,bz),(x,ridge,bz),(x,ridge,az),(ax,e,az)],dark),
           ([(bx,y,az),(bx,y,bz),(bx,e,bz),(x,ridge,bz),(x,ridge,az),(bx,e,az)],tint(wall,p['trim'],.23))]
        panels.sort(key=lambda item:sum(c.depth(q) for q in item[0])/len(item[0]),reverse=True)
        for pts,col in panels:poly(d,c,pts,col)
        za,zb=az-.30,bz+.30
        roofs=[([(ax-.30,e-.12,za),(x,ridge+.04,za),(x,ridge+.04,zb),(ax-.30,e-.12,zb)],roof),
               ([(bx+.30,e-.12,za),(x,ridge+.04,za),(x,ridge+.04,zb),(bx+.30,e-.12,zb)],tint(roof,p['trim'],.30))]
        for pts,col in sorted(roofs,key=lambda item:sum(c.depth(q) for q in item[0]),reverse=True):
            poly(d,c,pts,col)
        front=az-.008 if c.eye[2]<z else bz+.008
        wood=fd(p['trim'])
        for frac,low,high,fwidth,col in ((.14,.83,1.44,.14,wood),(.52,0,1.82,.21,wood),(.77,.85,1.47,.13,tint(wood,p['sky_horizon'],.42))):
            a=ax+wd*frac;b=a+wd*fwidth
            poly(d,c,[(a,y+low,front),(b,y+low,front),(b,y+high,front),(a,y+high,front)],col)
        poly(d,c,[(ax,y,front),(bx,y,front),(bx,y+.085,front),(ax,y+.085,front)],wood)
        line(d,c,[(x,ridge+.045,za),(x,ridge+.045,zb)],wood,2)

    def bell_tip(self,o,t):
        x,z=o['at']; h=o.get('height',1.92)
        active=o.get('swing',.0); speed=o.get('rate',1.15)
        ttl=o.get('ring_on',0.)
        ta=max(0,t-ttl)
        amount=active*(math.sin(ta*math.tau*speed))*min(1,ta/.18)*math.exp(-ta*.29)
        return x+.39+amount,h-.43+.13*abs(amount),z

    def prop(self,d,c,p,o,t,wind):
        x,z=o['at']; y=self.path_support(o['at']); h=o.get('height',1.92)
        loc=(x,y,z); pix=c.pixels(loc)
        if pix is None:return
        if o['kind']=="bell":
            y+=.002
            wood=colour(o.get('wood',p['trim']))
            light=tint(wood,p['bund'],.56)
            poly(d,c,[(x-.051,y,z),(x+.051,y,z),(x+.046,h+.11,z),(x-.051,h+.10,z)],wood)
            line(d,c,[(x-.038,y,z),(x-.038,h+.095,z)],light,max(1,pix*.014))
            poly(d,c,[(x-.1,h-.07,z),(x+.54,h-.07,z),(x+.51,h+.017,z),(x-.085,h+.017,z)],wood)
            line(d,c,[(x-.02,h-.44,z),(x+.28,h-.069,z)],light,max(1,pix*.046))
            tx,ty,tz=self.bell_tip(o,t)
            line(d,c,[(x+.39,h-.073,z),(tx,ty+.09,tz)],p['ink'],max(1,pix*.019))
            metal=colour(o.get('color','#a17654'))
            poly(d,c,[(tx-.065,ty+.084,tz),(tx+.065,ty+.084,tz),
                       (tx+.11,ty-.071,tz),(tx-.112,ty-.071,tz)],metal)
            poly(d,c,[(tx-.022,ty+.07,tz),(tx+.06,ty+.07,tz),(tx+.108,ty-.065,tz),(tx+.025,ty-.065,tz)],tint(metal,p['trim'],.49))
            line(d,c,[(tx-.11,ty-.075,tz),(tx+.115,ty-.075,tz)],p['ink'],pix*.026)
            line(d,c,[(tx,ty-.05,tz),(tx+.02,ty-.124,tz)],colour('#ba8780'),pix*.021)
            # Cloth remains still unless wind, independent of the unexplained bell movement.
            ribbon=colour(o.get('ribbon','#667c80')); rz=x+.045
            sway=wind*.13*math.sin(t*2.17+z)
            poly(d,c,[(rz,h-.27,z),(rz+.073,h-.28,z),(rz+.077+sway,h-.62,z),
                      (rz+.041+sway,h-.586,z),(rz+.002+sway,h-.63,z)],ribbon)
        else:
            steel=colour(o.get('color',p['trim']));beam=o.get('span',1.2)
            line(d,c,[(x,y,z),(x,h,z)],steel,pix*.081)
            line(d,c,[(x-beam*.28,h*.94,z),(x+beam*.72,h*.94,z)],steel,pix*.13)
            line(d,c,[(x-beam*.28,h*.94,z),(x+beam*.72,h*.94,z)],tint(steel,p['dry'],.26),pix*.042)

    def paint_object(self,d,c,p,o,t,wind,image=None):
        if o['kind'] in ("bamboo","tree"):self.plant(d,c,p,o,t,wind)
        elif o['kind']=="house":self.house(d,c,p,o)
        elif o['kind']=='outcrop':place.paint_rock(d,c,p,self,o)
        elif o['kind'] in ("chair","bench","bed"):
            from .furniture import draw
            draw(d,c,p,self,o)
        elif o['kind']=='stilt_house':
            from .stilt_stage import draw
            draw(d,c,p,o)
        elif o['kind']=='practical':
            # It is a real prop in both palettes; only night has a warm core.
            if rimba_look.enabled(p):
                rimba_look.practical(d,c,p,o,self.path_support(o['at']))
        elif o['kind']=='authored':
            from .composition import paint_world
            paint_world(d,c,p,self,o,t)
            if image is not None and o.get("runoff"):
                from .runoff import surface
                surface(image,c,self,o,t)
            if image is not None and o.get("drip"):
                from .drip import shape
                from .composition import transform
                spec=o["drip"]
                source=transform(self,o,spec["source"])
                surface=transform(self,o,(spec["source"][0],spec["surface"],spec["source"][2]))
                shape(image,c,source,surface[1],spec,t)
        else:self.prop(d,c,p,o,t,wind)
