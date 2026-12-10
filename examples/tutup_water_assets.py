"""Reproducible episode-local water on wood and matte rice for Tutup Kaleng."""
import math
from random import Random
from kampung.drip import seconds
from .continuity_rehearsal import prop


def table_water(where):
    water=prop('air_limpah',where[:],[],anchor=[-.355,.823,.043])
    rice=prop('beras_lepas',where[:],[])
    # Clock-keyed route in local metres. The film starts with an already wet source.
    wet=[
        (-1.25,-.511,-.113,.037),(-.45,-.465,-.098,.042),(.1,-.423,-.079,.047),
        (2.9,-.378,-.065,.045),(3.54,-.330,-.019,.061),(4.12,-.272,.021,.051),
        (4.68,-.214,.060,.040), (5.02,-.187,.077,.018)]
    surface=.820
    water['parts']=[dict(id='wet_entry',kind='polygon',color='#796049',
                         points=[[-.525,.821,-.113],[-.52,.821,-.126],[-.508,.821,-.129],[-.495,.821,-.119],
                                 [-.495,.821,-.106],[-.508,.821,-.101],[-.521,.821,-.104]])]
    water['runoff']=[dict(t=t,at=[x,surface+.001,z],width=r) for t,x,z,r in wet]
    # Equal depth uses stable object order: table, wet film, grains. All
    # coordinates share the same board origin and no shot-specific offsets.
    rice['at']=where[:]
    rice['anchor']=[-.333,.823,.030]
    rice['parts']=[]
    rng=Random(62)
    colors=['#b9a17a','#c5ae86','#c3b18a','#ceb890','#cbb58f','#d1bc96','#b49c74','#c5ae88']
    clusters=[(-.451,.027,8,.026,.014),(-.410,-.058,7,.025,.02),(-.345,-.025,12,.030,.022),
              (-.296,.014,6,.027,.019),(-.252,.058,7,.029,.023),(-.210,.008,5,.021,.015)]
    for x0,z0,count,dx,dz in clusters:
     for _ in range(count):
        x=x0+rng.uniform(-dx,dx); z=z0+rng.uniform(-dz,dz)
        theta=rng.random()*math.tau; a=rng.uniform(.0036,.0051); b=rng.uniform(.00135,.00235)
        sortno=len(rice['parts'])
        hull=[]
        for i in range(11):
            phi=(i+.19)*math.tau/11
            u,v=a*math.cos(phi)*rng.uniform(.90,1.10),b*math.sin(phi)*rng.uniform(.81,1.12)
            hull.append([x+u*math.cos(theta)-v*math.sin(theta),surface+.003,
                         z+u*math.sin(theta)+v*math.cos(theta)])
        p=dict(id=f'grain_{sortno:02}',kind='polygon',color=rng.choice(colors),points=hull)
        # Grains outside the shallow rivulet stay where they were spilled. When the
        # front reaches a wetted cluster, grains shift a few mm, then drag stops
        # against the tabletop. Never orbit around a remote pivot.
        for w0,w1 in zip(wet,wet[1:]):
            ta,xa,za,ra=w0;tb,xb,zb,rb=w1
            if not xa<=x<=xb:
                continue
            u=(x-xa)/(xb-xa); zflow=za+(zb-za)*u; reach=ra+(rb-ra)*u
            t=ta+(tb-ta)*u
            if abs(z-zflow)<reach*.43 and t>3.0:
                advance=rng.uniform(.003,.016)
                p['offset_keys']=[
                    dict(t=0.,at=[0,0,0]),dict(t=round(t,4),at=[0,0,0]),
                    dict(t=round(t+.11,4),at=[advance*.39,0,advance*.066]),
                    dict(t=round(t+.29,4),at=[advance,0,advance*.17],ease='smooth')]
            break
        rice['parts'].append(p)

    return water,rice


def rain_bead(where):
    """Wet part fixed to the ceiling timber; one vertical path to the tin top."""
    height, lid, radius=2.152,1.018,.0078
    fall=height-lid-2.45*1.44*radius
    return prop('tetes',where,[
        {'id':'batten','kind':'box','color':'#5a483e','points':[[-.60,2.155,-.085],[.79,2.29,.065]]},
        {'id':'wet_wood','kind':'polygon','color':'#494743','points':[[-.105,2.154,-.065],[-.067,2.154,-.075],
          [-.016,2.154,-.038],[.045,2.154,-.051],[.105,2.154,-.028],[.079,2.154,.035],
          [.017,2.154,.031],[-.034,2.154,.049],[-.111,2.154,.027]]},
        {'id':'soft_wet_rim','kind':'line','color':'#696f66','stroke':.006,
          'points':[[-.077,2.152,-.011],[-.059,2.152,-.008],[-.027,2.152,.003],[-.012,2.152,.002],[0,2.152,0]]},
    ],anchor=[0,2.155,0],drip=dict(source=[0,height,0],surface=lid,release=9.65-seconds(fall),build=4.69,radius=radius))
