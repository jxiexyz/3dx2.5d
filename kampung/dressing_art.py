"""Small, shaded set-dressing silhouettes and planes. Local coordinates are metres."""
import math
from .style import tint

class Art:
    def __init__(self, prop, c, p):
        self.prop, self.c, self.p = prop,c,p
        self.faces=[]
        depth=max(0,c.depth(prop.position)) if c else 0.
        self.haze=min(.48,max(0,depth-6)*.016)
        # Keep materials within the existing palette, never introduce a second grade.
        self.materials={
            'wood':tint(p['wall'],p['trim'],.20),'edge':tint(p['wall'],p['dry'],.39),
            'dark':tint(p['trim'],p['wall'],.23),'reed':tint(p['bund'],p['seed'],.52),
            'cloth':tint(tint(p['paddy_shine'],p['bamboo_lit'],.28),p['trim'],.22),'binding':tint(p['wall'],p['trim'],.45),
            'clay':tint(p['wall'],p['roof'],.55),'glaze':tint(p['paddy_shine'],p['wall'],.30),
            'soil':p['soil'],'leaf':tint(p['leaf'],p['seed'],.24),'shoot':tint(p['leaf'],p['seed'],.49),
            'bark':tint(p['bamboo'],p['trim'],.61),'stone':tint(p['bund_edge'],p['paddy_shine'],.51),
            'shadow':tint(p['soil'],p['ink'],.18)
        }

    def add(self,shape,tone,points,shade=0.,stroke=0.):
        pts=[self.prop.point(*q) for q in points]
        dep=0.
        if self.c:
            depths=[self.c.depth(q) for q in pts]
            dep=sum(depths)/len(pts)
            if max(depths)<self.c.near:return
        col=tint(tint(self.materials[tone],self.p['ink'],shade),self.p['haze'],self.haze)
        self.faces.append((dep,shape,pts,col,stroke))

    def poly(self,tone,points,shade=0.):
        self.add('poly',tone,points,shade)

    def line(self,tone,points,width=.012,shade=0.):
        self.add('line',tone,points,shade,width)

    def box(self,x,y,z,w,h,d,tone):
        ax,bx=x-w/2,x+w/2
        az,bz=z-d/2,z+d/2
        e=y+h
        for pts,shade in [
          ([(ax,e,az),(bx,e,az),(bx,e,bz),(ax,e,bz)],0.),
          ([(ax,y,az),(ax,e,az),(bx,e,az),(bx,y,az)],.14),
          ([(ax,y,bz),(ax,e,bz),(bx,e,bz),(bx,y,bz)],.23),
          ([(ax,y,az),(ax,e,az),(ax,e,bz),(ax,y,bz)],.28),
          ([(bx,y,az),(bx,e,az),(bx,e,bz),(bx,y,bz)],.19)]:
            self.poly(tone,pts,shade)

    def vessel(self,x,y,z,r,h,tone,profile,opening=True):
        n=12
        def ring(level,f):
            return [(x+r*f*math.cos(i*math.tau/n),y+h*level,z+r*f*math.sin(i*math.tau/n)) for i in range(n)]
        rows=[ring(lev,sz) for lev,sz in profile]
        for a,b in zip(rows,rows[1:]):
            for i in range(n):
                j=(i+1)%n
                self.poly(tone,[a[i],a[j],b[j],b[i]],.13+.13*math.sin(i*math.tau/n))
        cap=rows[-1]
        self.poly('dark' if opening else tone,[(px,py-.003,pz) for px,py,pz in cap],.12)
        for a,b in zip(cap,cap[1:]+cap[:1]): self.line(tone,[a,b],.014)

    def draw(self,d):
        for dep,shape,pts,col,sw in sorted(self.faces,key=lambda a:a[0],reverse=True):
            if shape=='line':
                xy=[self.c.point(q) for q in pts]
                if all(q is not None for q in xy):
                    d.line(xy,fill=col,width=max(1,round(sw*self.c.height*self.c.lens/max(dep,self.c.near))),joint='curve')
            else:
                xy=self.c.polygon(pts)
                if len(xy)>=3:d.polygon(xy,fill=col)

def basket(a):
    a.vessel(0,0,0,.27,.40,'reed',[(0,.65),(.12,.76),(.82,1),(1,.95)])
    for xx in (-.165,.165):
        a.line('reed',[(xx,.34,-.12),(xx,.43,-.10),(xx,.46,0),(xx,.43,.10),(xx,.34,.12)],.024)
    for j in range(1,5):
        r=.195+j*.012;y=.067+j*.052
        a.line('binding',[(r*math.cos(i*math.tau/12),y,r*math.sin(i*math.tau/12)) for i in range(13)],.010)

def mat(a,finished):
    tone='cloth' if finished else 'reed'
    a.poly(tone,[(-.67,.010,-.35),(.67,.010,-.35),(.67,.010,.35),(-.67,.010,.35)],.16)
    for j in range(1,13):
        z=j*.050-.325
        a.line('binding',[(-.64,.011,z),(.64,.011,z)],.009,.0 if finished else .05)
    for x in (-.56,-.61,.56,.61):
        a.line('binding',[(x,.013,-.349),(x,.013,.349)],.022 if finished else .013)

def cupboard(a,finished):
    a.box(0,.047,0,.89,.51,.38,'wood')
    for x in (-.35,.35):
        for z in (-.128,.128):a.box(x,0,z,.070,.089,.071,'dark')
    a.box(0,.555,0,.94,.038,.41,'edge')
    for x in (-.22,.22):
        a.box(x,.146,-.194,.387,.32,.024,'edge' if finished else 'wood')
        if finished:a.box(x,.186,-.211,.297,.207,.013,'wood')
        xx=x*.48
        a.line('dark',[(xx-.030,.337,-.219),(xx+.030,.337,-.219)],.023)

def pegs(a):
    a.box(0,.18,.177,.67,.090,.058,'wood')
    for x in (-.22,0,.22):
        a.line('edge',[(x,.218,.149),(x,.181,-.087),(x,.224,-.112)],.031)
    a.poly('cloth',[(-.30,.198,-.125),(-.17,.25,-.115),(-.121,.20,-.112),
         (-.095,-.226,-.14),(-.265,-.247,-.174),(-.333,-.221,-.163)],.12)
    a.line('binding',[(-.25,.16,-.143),(-.214,-.210,-.185)],.021)
    a.line('reed',[(-.299,-.211,-.166),(-.122,-.219,-.131)],.016,.12)

def shelf(a,finished):
    a.box(0,0,.021,.91,.055,.338,'wood')
    for x in (-.34,.34):
        a.poly('dark',[(x,-.17,.189),(x,.015,-.131),(x,.015,.189)])
    a.vessel(-.24,.056,.005,.106,.27,'glaze' if finished else 'clay',
            [(0,.65),(.32,.95),(.59,1),(.86,.54),(1,.50)])
    a.vessel(.095,.056,-.013,.159,.086,'glaze' if finished else 'reed',[(0,.63),(.36,.79),(1.,1)])
    a.vessel(.32,.056,.023,.064,.137,'clay',[(0,.68),(.37,1),(1,.93)])

def artwork(a):
    a.box(0,-.07,.034,.65,.045,.111,'dark')
    a.box(-.08,-.031,.022,.43,.307,.043,'edge')
    for i in range(3):
        off=i*.027
        a.poly(('cloth','reed','leaf')[i],[(-.252,.029+off,-.003),(-.160,.146+off,-.003),
            (.065,.081+off,-.003),(.08,.005+off,-.003),(-.252,.005+off,-.003)])
    a.box(.224,-.021,-.006,.147,.183,.047,'dark')
    a.box(.224,.003,-.034,.112,.13,.014,'cloth')

def fern(a,x=0,z=0,s=1.):
    for n,ang in enumerate((.2,1.30,2.30,3.09,4.44,5.34,6.0)):
        u,w=math.cos(ang),math.sin(ang)
        size=s*(.34+.034*(n%3))
        def q(t,y,v=0):
            return (x+t*u-v*w,y,z+t*w+v*u)
        stem=[q(i*.2*size,size*(.02+.90*(i*.2)**.62-.31*(i*.2)**5)) for i in range(6)]
        a.line('leaf',stem,.017*s)
        for k in range(1,7):
            t=k/7.; b=size*(.02+.90*t**.62-.31*t**5)
            for sign in (-1.,1.):
                length=(.12-.07*t)*sign*s
                a.poly('shoot' if (n+k)%3==0 else 'leaf',[
                    q(t*size,b),q(t*size+.055*s,b+.033*s,length*.76),
                    q(t*size+.114*s,b+.023*s,length),q(t*size+.076*s,b-.005*s,length*.37)])
        a.poly('leaf',[stem[-2],q(size*1.09,stem[-1][1]-.025*s,.024),
                     stem[-1],q(size*1.09,stem[-1][1]-.025*s,-.024)])

def ground_shadow(a,rx,rz):
    a.poly('shadow',[(math.cos(i*math.tau/14)*rx,.003,math.sin(i*math.tau/14)*rz) for i in range(14)])

def leaves(a,bamboo=False):
    for j in range(13):
        x=.58*math.sin(5.04*j+.38);z=.22*math.sin(4.41*j+.69)
        s=.076+.011*(j%4)
        v=.03 if bamboo else .061
        a.poly('reed' if bamboo else 'clay',[(x-s,.008,z),(x-s*.31,.011,z-v),
             (x+s,.014,z+v*.17),(x+s*.23,.019,z+v)],.20+(j%4)*.07)

def log(a):
    ground_shadow(a,.63,.24)
    n=9
    for i in range(n):
        alpha=i*math.tau/n;beta=(i+1)*math.tau/n
        u,v=math.sin(alpha),math.cos(alpha)
        w,j=math.sin(beta),math.cos(beta)
        a.poly('bark',[(-.63,.174+.15*u,.16*v),(-.6,.174+.15*w,.16*j),
                       (.61,.168+.136*w,.154*j),(.64,.168+.136*u,.154*v)],.13-.10*u)
    a.poly('reed',[(.643,.171+.13*math.sin(i*math.tau/n),.148*math.cos(i*math.tau/n)) for i in range(n)],.22)
    a.line('bark',[(.647,.180+.09*math.sin(i*math.tau/12),.105*math.cos(i*math.tau/12)) for i in range(13)],.018)
    a.line('bark',[(-.18,.26,0),(-.28,.35,-.12),(-.49,.52,-.29)],.084)
    for x in (-.36,-.25,.11,.37):
        a.poly('leaf',[(x-.07,.29,.071),(x-.07,.322,-.041),(x+.05,.313,.02),(x+.067,.277,.102)])

def stones(a,dry):
    ground_shadow(a,.49,.301)
    for x,z,w,h in [(-.185,.025,.272,.24),(.197,.09,.22,.134),(.155,-.17,.14,.105)]:
        floor=[]; top=[]
        for j in range(7):
            r=j*math.tau/7
            floor.append((x+math.cos(r)*w,.008,z+math.sin(r)*w*.62))
            top.append((x+math.cos(r)*w*.60+w*.14,h*(.90+.10*math.sin(6*j)),z+math.sin(r)*w*.34))
        a.poly('stone',top)
        for j in range(7):
            k=(j+1)%7
            a.poly('stone',[floor[j],floor[k],top[k],top[j]],.12+.12*(j%3))
        if not dry:
            a.poly('leaf',[(x-.07,h+.012,z-.06),(x+.085,h+.018,z-.045),(x+.127,h+.011,z+.029),
             (x-.012,h+.008,z+.095)],.08)

def geometry(c,p,prop):
    a=Art(prop,c,p);k=prop.kind
    if k in ('woven_mat','bound_mat'):mat(a,k=='bound_mat')
    elif k=='reed_basket':basket(a)
    elif k in ('low_shelf','paneled_chest'):cupboard(a,k=='paneled_chest')
    elif k=='cloth_peg':pegs(a)
    elif k in ('vessel_shelf','glazed_shelf'):shelf(a,k=='glazed_shelf')
    elif k=='picture_rail':artwork(a)
    elif k=='water_jar':
        a.vessel(0,0,0,.237,.62,'clay',[(0,.67),(.19,.80),(.56,1),(.80,.81),(1,.51)])
    elif k=='reed_tray':
        a.vessel(0,0,0,.285,.087,'reed',[(0,.81),(.06,.82),(1,1.)])
    elif k in ('porch_plant','glazed_planter'):
        a.vessel(0,0,0,.237,.28,'glaze' if k=='glazed_planter' else 'clay',[(0,.67),(.09,.71),(1.,1.)])
        # Leaves begin at the actual planter lip, not under the floor.
        for j,arc in enumerate((.3,1.7,2.9,4.1,5.2)):
            x,z=math.cos(arc),math.sin(arc)
            h=.39+.048*(j%3)
            a.line('shoot',[(0,.276,0),(x*.10,h,z*.10),(x*.26,h+.09,z*.26)],.015)
            a.poly('leaf',[(x*.1,h,z*.1),(x*.17-z*.06,h+.12,z*.17+x*.06),
              (x*.31,h+.083,z*.31),(x*.21+z*.05,h+.026,z*.21-x*.05)])
    elif k=='slat_screen':
        for x in (-.36,.36):a.box(x,0,0,.057,.99,.052,'dark')
        for j in range(9):
            a.box(0,.08+j*.09,0,.72,.048,.042,'edge')
    elif k=='fern':
        ground_shadow(a,.40,.25);fern(a);fern(a,.24,.16,.56)
    elif k in ('bamboo_litter','leaf_litter'):leaves(a,k=='bamboo_litter')
    elif k=='fallen_log':log(a)
    elif k in ('lichen_stone','dry_stones'):stones(a,k=='dry_stones')
    else:raise ValueError(f'unknown dressing mesh {k}')
    return a

def paint(d,c,p,prop):
    geometry(c,p,prop).draw(d)
