"""A daylight workroom: one shared floor, meaningful props and a real window."""
import argparse
from copy import deepcopy
import math
from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck

from .bilik_story import CAST
from .continuity_rehearsal import box
from .demo import behaviour,cam,person,pos
from .ground_cover_story import rect
from .timber_story import timber,tree


def furniture(id,building,at,purpose,parts,yaw=0.):
    return dict(id=id,kind='authored',at=at,yaw=yaw,parts=parts,
                room_anchor=dict(building=building,purpose=purpose))


def scene(live=True,angle=-9.,material='timber'):
    h=timber('pondok_jahit',[.24,11.0],False,angle)
    h['dimensions']=[4.78,4.28,2.57]
    h['wall']='#9d7757'
    wg=dict(side='right',center=.56,width=1.20,sill=.79,height=.92,state='open')
    h['timber']['windows']=[wg,dict(side='back',center=1.26,width=.71,height=.61,sill=1.18,state='shuttered')]
    if material=='bilik':
        h['kind']='bilik_house'
        h['bilik']=dict(door='open',opening='open',pitch=.073,windows=h.pop('timber')['windows'])
        h['bilik'].pop('opening')
    house=Deck.from_obj(h); home=h['id']; wid='ruang_jahit'
    def xy(x,z):return list(house.point(x,0,z)[::2])
    def point(p):return list(house.point(*p))
    def lens(t,eye,look,f,a=.466,e='linear'):return cam(t,point(eye),point(look),f,a,e)
    bench=furniture('bangku_dekat',home,[-1.34,-1.0],'Bench by the wall to take off outdoor shoes before entering the work area.',[
        box('dudukan','#8e684b',[-.42,.386,-.179],[.42,.451,.179]),
        box('kaki_kiri','#634b3b',[-.34,.0,-.134],[-.27,.388,.134]),
        box('kaki_kanan','#634b3b',[.27,.0,-.134],[.34,.388,.134]),
        box('kain_sandal','#6d786d',[-.27,.452,-.115],[.049,.477,.084])
    ])
    table=furniture('meja_jahit',home,[.95,.50],'Window-side worktable with a laid out piece of cloth and a thread spool.',[
        box('meja','#946844',[-.55,.662,-.282],[.55,.733,.282]),
        *[box(f'kaki_{i}','#75543c',[x-.045,0,z-.042],[x+.045,.66,z+.042])
          for i,(x,z) in enumerate(((-.44,-.219),(-.44,.219),(.44,-.219),(.44,.219)))],
        box('kain_biru','#627e79',[-.37,.736,-.21],[.17,.754,.17]),
        box('kain_lipat','#78948a',[-.348,.756,-.11],[-.02,.782,.128]),
        box('alas_benang','#7e5e46',[.281,.736,-.145],[.358,.751,-.071]),
        box('benang','#b08557',[.296,.752,-.13],[.344,.832,-.083]),
        box('pucuk_gulungan','#6d5140',[.287,.833,-.138],[.353,.848,-.074])
    ],7.)
    shelf=furniture('rak_kain',home,[-.95,1.56],'A low shelf stores folded finished fabric against the back wall, not in the door route.',[
        box('papan_bawah','#785c46',[-.44,.090,-.206],[.44,.144,.206]),
        box('rak_tengah','#85674d',[-.44,.484,-.206],[.44,.537,.206]),
        box('papan_atas','#9c7a5d',[-.47,.878,-.23],[.47,.949,.23]),
        box('sisi_kiri','#674e3c',[-.465,.004,-.19],[-.418,.91,.196]),
        box('sisi_kanan','#6e5440',[.419,.004,-.187],[.467,.91,.197]),
        box('kain_lapis','#7f8d74',[-.355,.542,-.142],[.07,.61,.162]),
        box('kain_lapis_lain','#9e775f',[-.36,.612,-.151],[.055,.676,.162]),
        box('kain_simpan','#746667',[-.09,.151,-.155],[.35,.237,.173])
    ])
    basket=furniture('keranjang_sisi',home,[1.50,-1.19],'Open fabric bin after the door landing, on the side of the room by the worktable.',[
        box('dasar','#8b6f4d',[-.195,.012,-.16],[.195,.062,.16]),
        box('kiri','#9d8359',[-.209,.06,-.161],[-.18,.34,.161]),
        box('kanan','#826745',[.18,.06,-.161],[.209,.34,.161]),
        box('depan','#977950',[-.205,.055,-.175],[.205,.344,-.151]),
        box('belakang','#a88962',[-.205,.056,.15],[.205,.344,.177]),
        box('tumpuk_kain','#766e60',[-.14,.069,-.137],[.147,.204,.124])
    ],-12.)
    plants=[tree('bambu_jendela',*xy(4.39,1.33),3.55,1.71,57,'bamboo'),
            tree('bambu_samping',*xy(5.17,2.34),4.15,2.32,44,'bamboo'),
            tree('nangka_depan',*xy(-4.6,-2.25),6.22,4.11,42),
            tree('pohon_belakang',*xy(5.38,5.29),6.45,4.25,97),
            tree('pohon_ujung',*xy(-4.35,5.53),7.02,4.1,67)]
    world=dict(id=wid,extent=38.,wind=.66,objects=[h,*plants],
               earth_material=dict(color='#9f805a',contrast=.43,damp=.22,scale=1.15),
               atmosphere=dict(mist=.21,moon_strength=.37,moon_elevation=24),
               paths=[dict(id='setapak_serambi',points=[xy(0,-7.8),xy(0,house.base)],width=1.33,rise=.023,worn=True,
                          color='#a38156')],
               ground_cover=dict(context='home_yard',regions=[rect(-5,3.61,-.9,9.6),rect(1.,3.58,4.72,8.2)],
                                 density=.56,patch_scale=.89,seed=39,grass=dict(height=.15)),
               setting=dict(context='home',landmark=home,cues=['setapak_serambi','bambu_jendela'],
                    ridges=[dict(id='bukit_jahit',color='#54665e',crest=[[-14.8,.5,23.],[-7.2,2.75,23.],
                          [-1.5,3.25,24.],[5.7,2.01,24.],[12.3,1.1,23.]])]))
    if live:
        world['objects'].extend([bench,table,shelf,basket])
        world['window_lights']=[dict(id='sinar_kebun',building=home,side='right',center=.56,elevation=35.,
                                    skew=8.,intensity=.75,softness=.164,color='#cfdcca')]
    d=1.65
    t1=dict(id='dari_kebun',world=wid,type='establish',name='Papan dan bukaan rumah dari halaman',duration=d,
        actors=[],focus=home,beat='From the garden, see the stair and window on one building.',
        camera=[lens(0.,[4.51,1.64,-6.13],[.28,1.36,-1.38],.48),
                lens(d,[4.25,1.68,-5.85],[.19,1.38,-1.41],.48,e='smooth')])
    def actor(duration,arrive=False):
        x,z=xy(.11,.20)
        a0=xy(-.66,-.10)
        if arrive:
            a=person('sita',[pos(0,*a0),pos(1.33,x,z,'smooth'),pos(duration,x,z)],
                     behaviour(0.,'walk','front'),dict(t=1.45,act='look',face='front',glance=12))
        else:
            a=person('sita',[pos(0,x,z),pos(duration,x,z)],behaviour(0.,'idle','front'))
        a.update(heading=73.+angle,contact='terrain')
        if arrive:a.update(step_m=.312)
        return a
    d=2.6
    first=actor(d,True)
    t2=dict(id='sisi_bangku',world=wid,type='medium',name='Jendela dan meja dari dekat ambang',duration=d,
        actors=[first],focus='sita',beat='Sita is already crossing the room; she slows at the worktable and looks toward the real bamboo outside.',
        camera=[lens(0.,[-1.85,1.75,-1.80],[.37,1.48,.56],.505),
                lens(d,[-1.68,1.78,-1.66],[.39,1.51,.55],.504,e='smooth')])
    d=2.65
    t3=dict(id='lihat_balik',world=wid,type='reverse',name='Balik dari ruang kerja',duration=d,
        actors=[actor(d)],focus='sita',beat='A separate interior angle holds the same floorboards, cloth and shelves in place.',
        camera=[lens(0.,[1.85,1.74,1.91],[-.22,1.41,-.36],.507),
                lens(d,[1.62,1.77,1.82],[-.25,1.42,-.43],.502,e='smooth')])
    if live:
        t2['set_view']=dict(near='bangku_dekat',attention='sita',deep='bambu_jendela',
                            why='Keep bench near the camera, actor at the work position and outdoor leaves behind the opening.')
        t3['set_view']=dict(near='meja_jahit',attention='sita',deep='bangku_dekat',
                            why='The table is closer now, but the bench remains on the same opposite side.')
    return deepcopy(CAST),world,dict(shots=[t1,t2,t3],audio=[])


def write_episode(ep,live=True,material='timber'):
    if not untouched_story(ep):raise ValueError('start with main.py init')
    cast,w,shots=scene(live=live,material=material)
    project={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,'palette':'rimba_day','captions':'off'}
    for k,v in [('project',project),('cast',cast),('worlds',[w]),('treatment',shots)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Kain di Bawah Jendela\n\nBangku di dekat pintu, kain yang belum selesai, dan ranting bambu terlihat dari jendela. Sita melihat ke arah kebun sebelum kembali bekerja.\n',encoding='utf-8')


if __name__=='__main__':
    q=argparse.ArgumentParser(description=__doc__)
    q.add_argument('--episode',required=True)
    q.add_argument('--bare',action='store_true',help='Same room and shots without the authored set or projected source.')
    q.add_argument('--material',choices=('timber','bilik'),default='timber')
    a=q.parse_args()
    write_episode(episode(a.episode),not a.bare,a.material)
