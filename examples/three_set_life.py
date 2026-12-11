"""Two original set-direction studies, composed from existing world assets."""
import argparse
from math import cos, pi, sin

from kampung.model import episode, untouched_story, write
from kampung.npc import compile_blueprints
from kampung.style import json_read
from kampung.stilt_stage import Deck
from .dialogue_story import BLUEPRINT
from .demo import behaviour, cam, pos
from .ground_cover_story import rect
from .three_component_workshop import box, plate
from .three_hamlet_story import house
from .three_lived_places import component, group, placed, sign, table, open_shop
from .three_room_story import furniture
from .timber_story import timber, tree


def view(world,id,title,kind,d,eye,look,lens,groups,why,marks=()):
    act = dict(expects=groups,why=why)
    if marks:
        act['moments']=[dict(t=t,why=s) for t,s in marks]
    return dict(world=world,id=id,name=title,type=kind,duration=d,camera=[cam(0.,eye,look,lens,.43)],
                beat=why,actors=[],activity_view=act)


def reading(staged):
    home=timber('balai_baca',[.18,9.15],True,-6.)
    home.update(dimensions=[4.70,4.32,2.59],wall='#a68e72',roof='#67625e')
    home['timber'].update(door='closed',floor_direction='along',trim='#605747',windows=[
        dict(side='right',center=.58,width=1.27,sill=.99,height=.86,state='open'),
        dict(side='back',center=-.44,width=.89,sill=1.05,height=.70,state='shuttered')])
    deck=Deck.from_obj(home)
    def u(p):return list(deck.point(*p))
    def xy(a,b):return list(deck.point(a,0,b)[::2])
    book_colors=['#a9825d','#788b83','#807983','#ad9a68','#6d7f68','#a5745d','#b2a98c','#838585']
    shelf=component('buku_pinjam','Short bookcase holding donations and the return shelf.',
       {'shelf':'#946e4f','frame':'#724e3e',**{f'spine{i}':k for i,k in enumerate(book_colors)}},[
        box('left','frame',[-.61,0,-.207],[-.555,1.54,.209]),
        box('right','frame',[.555,0,-.207],[.61,1.54,.209]),
        box('back','frame',[-.56,.012,.171],[.56,1.54,.216]),
        *[box(f'tier{i}','shelf',[-.61,h,-.22],[.61,h+.05,.220]) for i,h in enumerate((.115,.53,.98,1.48))],
        *[box(f'book{i}_{j}',f'spine{(i*5+j)%8}',
             [x,h,-.176+.03*(j%2)],[x+.060+.018*(j%3),h+.24+(j%3)*.038,.124])
            for i,h in enumerate((.17,.582,1.033))
            for j,x in enumerate((-.514,-.425,-.339,-.232,-.135,.018,.113,.234,.365,.451))
            if (i*3+j)%7!=5],
       ])
    seat=furniture('kursi_dekat',home['id'],[-1.46,-.88],'A bench lies across the near wall, out of the walking lane.',[
       box('seat','#9c7555',[-.57,.365,-.19],[.57,.43,.19]),
       box('foot_a','#745340',[-.47,0,-.143],[-.38,.389,.14]),
       box('foot_b','#745340',[.38,0,-.143],[.47,.389,.14]),
       box('left_book','#738376',[-.45,.43,-.129],[-.207,.478,.102]),
       box('page_wrapped','#cab99b',[-.444,.441,-.133],[-.210,.47,-.118]),
    ])
    desk=furniture('meja_baca',home['id'],[.82,.51],'A reading table beside the daylight has an open ledger and a pencil.',[
       box('top','#a58060',[-.51,.70,-.315],[.51,.77,.315]),
       *[box(f'leg{i}','#795e4d',[x-.045,0,z-.044],[x+.048,.70,z+.048])
         for i,(x,z) in enumerate((a,b) for a in (-.40,.40) for b in (-.21,.21))],
       box('ledger_cover','#6d7965',[-.36,.769,-.147],[.164,.792,.196]),
       box('page_l','#c9ba96',[-.348,.793,-.133],[-.091,.806,.18]),
       box('page_r','#d8c8a3',[-.085,.793,-.133],[.151,.805,.18]),
       box('pencil','#816455',[.245,.774,-.092],[.263,.794,.181]),
    ],-6.)
    for o in (seat,desk):
        for q in o["parts"]:q["color"]=q.pop("material")
    signpost=component('notice_board','Closed reading hours mounted on a small board by the inside door.',
        {'frame':'#8e684e','board':'#63776e'},
        [box('foot','frame',[-.24,.0,-.13],[.24,.081,.13]),
         box('post','frame',[-.041,.064,-.028],[.041,.956,.037]),
         box('face','board',[-.29,.953,-.083],[.29,1.313,-.027])])
    w='balai_baca'
    world=dict(id=w,extent=34.,wind=.28,atmosphere=dict(mist=.06),
        environment=dict(look=dict(yaw=-60.,elevation=38.,key=1.05,fill=1.65,warmth=.42,
                          shadows=True,shadow_center=[.2,9.0],shadow_size=12.,material=.25,contact=.24,fog=[9.,41.])),
        setting=dict(context='home',landmark=w,cues=['bambu_jendela','pohon_akses']),
        objects=[home,tree('bambu_jendela',*xy(4.19,.85),4.68,1.43,68,'bamboo'),
                 tree('daun_jauh',*xy(5.95,6.40),6.9,5.2,37),
                 tree('pohon_akses',*xy(-4.18,-1.94),7.3,3.6,51)],
        earth_material=dict(color='#9a805c',contrast=.36,damp=.16),
        paths=[dict(id='jalan_baca',points=[xy(-.6,-13),xy(0,-7),xy(0,deck.base-.05)],width=1.10,rise=.022,worn=True,color='#9b7f58')])
    world['set_activity']=dict(use='A small reading room has closed for the day; the books and register remain where people use them.',
       groups=[group('reading','The desk and window establish where reading takes place.',('meja_baca','top')),
               group('returns','The bookcase shows where returned books belong.',('rak_kembali','tier1'))],
       life=dict(condition='Closed, library empty before the rain',why='The used books, returned copy and reading light carry the place without an idle person.'))
    world['instances']=[dict(placed('rak_kembali','buku_pinjam',-.93,1.78),room_anchor=dict(
        building=w,purpose='Book storage stays against the rear wall off the entry path.'))]
    world['objects'] += [desk]
    if staged:
        world['objects'] += [seat]
        world['instances'] += [dict(placed('jadwal_buka','notice_board',1.65,-1.41),room_anchor=dict(
            building=w,purpose='The standing sign answers whether the room is open without blocking its threshold.'))]
        msg=sign('jam','TUTUP\nBUKA BESOK','jadwal_buka','face',ink='#f1e8c9')
        msg['target']['face']='back'
        msg['size']=.77
        world['signage']=[msg]
        world['window_lights']=[dict(id='sinar_samping',building=w,side='right',center=.58,
                    elevation=36,skew=-7,intensity=.91,softness=.185,color='#ded8b3')]
        world['set_activity']['groups'].insert(1,group('hours','Closing time is understandable without an attendant.',('jadwal_buka','face')))
    first=view(w,'dari_ambang','Ruang baca di ambang pintu','establish',1.5,
                u((-1.52,1.74,-1.92)),u((.03,1.36,.94)),.425,['reading','returns'],
                'Locate the register and the actual shelves in the side-window light.')
    second=view(w,'dari_rak','Balik dari rak buku','reverse',1.5,
                u((1.90,1.78,1.86)),u((.38,1.34,-1.27)),.425,['reading']+(['hours'] if staged else []),
                'See the same room and entry from the opposite corner; the close route stays empty.')
    from .pov_story import setup
    return setup()[0],world,[first,second],[shelf,signpost], 'Ruang Baca Sepulang Sekolah','Tidak ada orang di balai baca. Buku yang dikembalikan dan daftar pinjam masih di tempatnya.'


def poly_jug():
    w=.15
    def ring(y,r):
        return [(cos(i*pi/4)*r,y,sin(i*pi/4)*r) for i in range(8)]
    rows=[]
    profile=((.861,.119),(.900,.147),(1.083,w),(1.132,.112),(1.187,.055))
    for k,((y,a),(h,b)) in enumerate(zip(profile,profile[1:])):
        lo,hi=ring(y,a),ring(h,b)
        for j in range(8):
            n=(j+1)%8
            rows.append(plate(f'galon_{k}_{j}',('blue_dark','blue','blue','blue_light','blue_dark','blue','blue_dark','blue_light')[j],
                        lo[j],lo[n],hi[n],hi[j]))
    rows.append(box('cap','cap',[-.045,1.184,-.045],[.045,1.217,.045]))
    return rows


def depot(active):
    w='depot_galon'
    shape=open_shop()
    shape['id']='roofed_refill_bay'
    shape['materials'].update(rear='#8f8575',roof='#647371',timber='#65594a',concrete='#a89579')
    shape['parts']=[q for q in shape['parts'] if q['id'] not in ('west_low','east_low','notice','west_rail')]
    jug=poly_jug()
    fill=component('prep_station','A stable countertop for empty returned vessels and the pump panel beside it.',
        {'counter':'#ad8866','legs':'#697472','panel':'#576d69','label':'#4f625c','light':'#bfb49a'},[
        *table('top','counter',-.9,.88,-.482,.35,.861),
        box('rail','legs',[-.87,.531,.238],[.84,.593,.328]),
        box('machine','panel',[-.89,.862,.08],[-.47,1.479,.344]),
        box('controls','label',[-.846,1.389,.057],[-.503,1.452,.091]),
        box('dial_left','light',[-.799,1.401,.054],[-.757,1.438,.082]),
        box('dial_right','light',[-.692,1.400,.053],[-.647,1.440,.079]),
    ])
    old=component('waiting_jug','An upright empty return vessel waiting for sorting.',
        {'blue':'#537989','blue_dark':'#4f6b76','blue_light':'#7599a2','cap':'#a98958'},
        [{**q,'points':[[x,y-.861,z] for x,y,z in q['points']]} for q in jug])
    old['sockets']=[dict(id='rim',part='cap',at=[-.022,1.205-.861,.030])]
    signboard=component('refill_sign','Timber board mounted on the bay beam.',
        {'board':'#546d67','trim':'#78705d'},
        [box('left','trim',[-.90,-.19,-.021],[-.83,.172,.091]),
         box('right','trim',[.83,-.19,-.021],[.90,.172,.091]),
         box('face','board',[-.91,-.153,-.095],[.91,.151,-.025])])
    props=[placed('kanopi','roofed_refill_bay',.38,7.08),
           placed('isi_ulang','prep_station',-.28,7.42),
           placed('galon_1','waiting_jug',-1.21,7.98,7.),
           placed('galon_2','waiting_jug',-1.62,7.61,-9.,.92),
           placed('galon_3','waiting_jug',.68,7.89,4.,1.04)]
    header=placed('nama_depot','refill_sign',.12,5.488);header['lift']=2.32;props.append(header)
    sorting=placed('galon_siap','waiting_jug',-.28,7.42)
    sorting['lift']=.861
    props.append(sorting)
    if active:
        keys=[dict(t=0.,at=[0,0,0]),dict(t=1.35,at=[0,0,0]),dict(t=2.65,at=[.28,0,0],ease='smooth')]
        sorting['shift']=keys
    world=dict(id=w,extent=40,wind=.42,atmosphere=dict(mist=.13),
        environment=dict(look=dict(yaw=-48.,elevation=35.,key=1.18,fill=1.45,warmth=.54,shadows=True,
           shadow_center=[.6,7.45],shadow_size=18.0,material=.32,contact=.28,fog=[8.4,58.])),

        setting=dict(context='custom',landmark='kanopi',route=['jalur_depot']),
        earth_material=dict(color='#9b815b',contrast=.42,damp=.21),
        ground_cover=dict(context='home_yard',regions=[rect(-5,2.6,-2,8.9),rect(2.78,4.46,5.2,10.4)],
           density=.40,seed=33,patch_scale=1.02,grass=dict(height=.13,clumps=[
               dict(at=[-1.68,4.25],height=.17,radius=.61),dict(at=[4.02,5.10],height=.149,radius=.55),
               dict(at=[-1.13,5.10],height=.117,radius=.29)])),
        objects=[tree('ketapang',-4.06,8.23,7.36,4.1,71),
                 tree('bambu_belakang',4.38,11.79,5.71,2.68,47,'bamboo'),
                 tree('ompreng_jauh',-4.93,14.63,7.77,4.73,34),
                 tree('tepi_jalan',5.59,7.49,6.1,3.65,59),
                 house('gudang_samping',[3.26,16.90],[2.83,2.76,2.09],-16.,'#9c8b69','#6b7169','shed',.41),
                 house('serambi_lintasan',[-4.48,12.26],[3.49,2.67,2.25],18.,'#a08268','#67615f','gable',.58),
                 house('rumah_lereng',[8.90,20.60],[3.52,3.39,2.51],11.,'#918571','#646969','hip',.57)],
        paths=[dict(id='jalur_depot',points=[[3.54,-5.0],[2.73,4.17],[1.61,7.89],[3.06,10.6],[8.94,12.94]],
            width=1.04,rise=.010,worn=True,color='#a48a65',
            endings=dict(end=dict(kind='continue',via=[[15.40,13.65],[24.50,14.74]],why='Delivery and public route continue around the adjacent grove.')))],
        instances=props,signage=[sign('depot','ISI ULANG AIR','nama_depot','face')],
        set_activity=dict(use='Workers prepare an open-front water refill bay: empty returns stay beside the station, off the lane.',
          groups=[group('prepare','Line up the empty jug beside the countertop pump.',('isi_ulang','top'),('galon_siap','cap')),
                  group('landmark','Identify the covered service point from its front sign.',('nama_depot','face')),
                  group('return','Keep returned empties beside the work bay and not on the approach.','galon_2')],
          keep_clear=['jalur_depot'],
          life=dict(condition='Early preparation before the first customer',
                    why='Show the actual station being readied before introducing a customer, not a generic idle crowd.')))
    cast,_=compile_blueprints(dict(schema_version=1,people=[{**BLUEPRINT['people'][0],
        'id':'yadi','name':'Yadi','role':'Pekerja depot yang merapikan galon sebelum buka.',
        'colors':dict(shirt='#a3816d',bottom='#55686c'),'height':1.69}]),modern=True)
    if active:
        world['set_activity']['life']['residents']=[dict(id='yadi',group='prepare',
            routine='Sorts an empty return gallon onto the prep side before the first customer.',heading=180.,
            path=[pos(0,.014,7.90)],acting=[behaviour(0.,'look','front')],
            gestures=[dict(hand='right',start=.42,touch=1.03,hold=2.75,end=3.23,
                           socket=dict(object='galon_siap',socket='rim'))])]
    scenes=[
        view(w,'depot_dari_jalan','Persiapan sebelum pelanggan','establish',1.9,
             [-1.97,1.72,2.73],[.25,1.50,7.31],.412,['landmark','prepare'],
             'The yard leads to the named depot; keep sorting visible behind the front roof edge.',
             [(0.,'Galon kosong sudah di meja; pekerja sudah di tempat.'),
              (1.70,'Pergeseran galon mulai setelah tangan sampai ke tutup.')]),
        view(w,'sisi_meja','Galon digeser dari sudut lain','medium',1.8,
             [2.05,1.56,6.23],[-.09,1.28,7.68],.532,['prepare'],
             'From the other front corner, verify the same working hand, jug and surface over the cut.',
             [(0.,'Sudut berbeda; tangan tetap di galon yang sama.'),
              (.78,'Galon sudah sampai di sisi meja tanpa terangkat.')]),
    ]
    scenes[0]['activity_view']['sample']=0.
    scenes[1]['activity_view']['sample']=.423
    return cast,world,scenes,[shape,fill,old,signboard],'Depot Sebelum Buka','Yadi merapikan galon kosong sebelum pelanggan pertama datang. Jalur di samping tidak dipakai untuk menyimpan galon.'


def author(ep, setting, *, plain=False):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    cast,w,shots,defs,title,story=(reading if setting=='reading' else depot)(not plain)
    p={**json_read(ep/'project.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    for key,value in [('project',p),('cast',cast),('worlds',[w]),('treatment',dict(shots=shots,audio=[])),
                      ('components',dict(schema_version=1,components=defs))]:
        write(ep/(key+'.json'),value)
    (ep/'story.md').write_text(f'# {title}\n\n{story}\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',required=True)
    parser.add_argument('--setting',required=True,choices=('reading','depot'))
    parser.add_argument('--plain',action='store_true',help='Matched comparison without the selected occupancy/dressing choices')
    a=parser.parse_args()
    author(episode(a.episode),a.setting,plain=a.plain)
