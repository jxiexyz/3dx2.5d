"""Two independent scene studies: measured reusable geometry, not film templates."""
import argparse
from math import cos,pi,sin

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .ground_cover_story import rect
from .pov_story import setup
from .three_component_workshop import box,plate
from .three_hamlet_story import house
from .three_lived_places import component,group,placed,sign
from .three_signage_story import line
from .timber_story import timber,tree


def bench():
    return component('bench_wood','A usable timber bench against a sheltered public waiting edge.',
        {'stain':'#8c6d51','end':'#695346'},
        [box('seat','stain',[-.81,.43,-.222],[.81,.501,.225]),
         box('back','stain',[-.81,.781,.152],[.81,.89,.223]),
         *[box(f'leg_{i}','end',[x-.044,0,z-.039],[x+.041,.448,z+.044]) for i,(x,z)
           in enumerate((a,b) for a in (-.69,.69) for b in (-.152,.166))],
         box('back_l','end',[-.746,.448,.159],[-.644,.921,.222]),
         box('back_r','end',[.644,.448,.159],[.745,.921,.222])])


def clinic_counter():
    return component('listing_counter','Small registration desk, protected visitor log and stacked forms.',
        {'paint':'#aabb9c','trim':'#7d876f','paper':'#cabc9b','book':'#89745f'},
        [
         box('countertop','paint',[-.64,.812,-.31],[.64,.897,.233]),
         box('left_end','trim',[-.639,0,-.269],[-.535,.829,.229]),
         box('right_end','trim',[.535,0,-.269],[.639,.829,.229]),
         box('face','paint',[-.58,.265,-.275],[.58,.827,-.21]),
         box('inbox','book',[-.48,.894,-.209],[-.094,.956,.045]),
         box('forms','paper',[-.438,.955,-.175],[-.125,.979,.014]),
         plate('registry','paper',[.08,.903,-.204],[.388,.903,-.201],[.392,.903,.038],[.083,.903,.035]),
        ])


def clinic_board():
    return component('public_info','Open porch notice with real feet and a hinged-looking timber panel.',
       {'post':'#775d49','face':'#536f67','trim':'#b0a27f','issue':'#d2c5a3'},
       [box('post_l','post',[-.57,0,-.055],[-.49,1.78,.06]),
        box('post_r','post',[.49,0,-.055],[.57,1.78,.06]),
        box('head','face',[-.61,1.408,-.082],[.61,1.722,-.012]),
        box('panel','trim',[-.499,1.00,-.069],[.50,1.406,-.017]),
        box('paper','issue',[-.427,1.072,-.082],[.447,1.335,-.066])])


def public_shelter():
    return component('city_shelter','Urban purpose-built roof, curb-connected waiting bench, timetable and access opening.',
      {'post':'#576365','canopy':'#666c6e','beam':'#7f8985','seat':'#9e815d','notice':'#3d6267','concrete':'#95918a','paper':'#c9c0a3'},
      [box('slab','concrete',[-1.94,0,-.91],[1.94,.115,.89]),
       *[box('post_'+str(i),'post',[x-.038,.09,z-.04],[x+.038,2.37,z+.04])
        for i,(x,z) in enumerate(((-1.72,-.69),(1.72,-.69),(-1.72,.69),(1.72,.69)))],
       box('roof','canopy',[-2.04,2.345,-.99],[2.04,2.483,.91]),
       box('fascia','notice',[-1.99,2.176,-1.008],[1.99,2.461,-.974]),
       box('back_board','beam',[-1.65,1.05,.671],[1.65,2.27,.716]),
       box('timetable','paper',[.48,1.34,.648],[1.42,2.08,.680]),
       box('seat','seat',[-1.59,.53,.275],[.13,.615,.646]),
       box('seat_l','post',[-1.48,.112,.389],[-1.38,.555,.562]),
       box('seat_r','post',[-.078,.112,.413],[.02,.556,.56]),
       box('queue_plate','beam',[-.096,1.173,-.664],[.087,1.285,-.59]),
       box('queue_pole','post',[-.035,.112,-.642],[.031,1.256,-.606]),
       ])


def city_infill(id,main,acc,offset=0.):
    return component(id,'Low-rise mixed-use frontage with a stepped parapet and a small suspended utility strip.',
     {'wall':main,'shade':'#586565','accent':acc,'glass':'#657779','base':'#86837c'},
     [box('building','wall',[-1.65,0,-1.08],[1.65,3.77,1.5]),
      box('lintel','shade',[-1.72,2.71,-1.14],[1.72,2.805,-1.014]),
      box('base','base',[-1.73,0,-1.14],[1.73,.25,1.54]),
      box('parapet','accent',[-1.73,3.70,-1.14],[1.73,3.88+offset,1.55]),
      box('entry','glass',[-.54,.252,-1.114],[.54,2.29,-1.074]),
      box('door_trim','accent',[-.059,.253,-1.132],[.053,2.306,-1.09]),
      *[box('glass_'+str(i),'glass',[x-.279,2.94,-1.106],[x+.279,3.49,-1.064])
        for i,x in enumerate((-1.16,0.,1.16))],
      *[box('sill_'+str(i),'accent',[x-.314,2.907,-1.152],[x+.314,2.953,-1.086])
        for i,x in enumerate((-1.16,0.,1.16))],
      box('parcel_slot','accent',[.76,1.25,-1.14],[1.37,1.49,-1.076]),
      ])


def minibus():
    mats={'tire':'#3c3d3c','rim':'#85887e','metal':'#67857e','lower':'#51655e','trim':'#dde0c5',
          'glass':'#738787','rubber':'#535858','lamp':'#d5c197','tail':'#9b5954'}
    width=1.58
    parts=[
        box('sill','lower',[-1.67,.30,-width*.5],[1.57,.503,width*.5]),
        box('main','metal',[-1.68,.49,-.779],[1.22,1.12,.779]),
        plate('hood','metal',[1.18,1.11,-.78],[1.62,.85,-.78],[1.62,.85,.78],[1.18,1.11,.78]),
        box('nose','metal',[1.21,.455,-.78],[1.66,.85,.78]),
        box('bumper','rubber',[1.64,.358,-.805],[1.727,.476,.806]),
        box('roof','trim',[-1.51,1.684,-.77],[1.13,1.789,.769]),
        plate('front_glass','glass',[1.13,1.709,.729],[1.13,1.709,-.729],[1.362,1.11,-.739],[1.362,1.11,.739]),
        box('tail_head','metal',[-1.687,1.088,-.777],[-1.499,1.702,.78]),
        *[box(f'wide_glass_{i}','glass',[-1.45,1.16,z-.025],[1.126,1.654,z+.025]) for i,z in enumerate((-.758,.758))],
        *[box(f'pillar_{k}_{i}','rubber',[x-.033,1.126,z-.031],[x+.036,1.688,z+.029])
          for k,z in enumerate((-.758,.758)) for i,x in enumerate((-.74,.23,1.111))],
        box('route_plate','lower',[1.675,.563,-.225],[1.703,.728,.224]),
        *[box(f'head_{i}','lamp',[1.647,.643,z-.11],[1.678,.781,z+.121]) for i,z in enumerate((-.567,.567))],
        *[box(f'tail_{i}','tail',[-1.732,.603,z-.097],[-1.681,.751,z+.096]) for i,z in enumerate((-.57,.57))],
    ]
    for i,(cx,cz) in enumerate((x,z) for x in (-1.04,1.03) for z in (-.715,.715)):
        # Outboard tire, with two semantically real side faces and tread.
        k=-1 if cz<0 else 1
        def circle(radius,plane):
            return [(cx+cos(d*pi/4)*radius,.286+sin(d*pi/4)*radius,plane) for d in range(8)]
        outer,inner=circle(.286,cz+k*.126),circle(.286,cz-k*.022)
        parts.append(plate(f'tire_{i}','tire',*outer))
        parts.append(plate(f'rim_{i}','rim',*circle(.16,cz+k*.129)))
        for j in range(4):
            a=2*j;b=(a+2)%8
            parts.append(plate(f'tread_{i}_{j}','tire',outer[a],outer[b],inner[b],inner[a]))
    return component('city_minibus','Stationary metric local minibus for a boarding bay; not a traffic simulation.',mats,parts)


def performer(p,id,x,z,u,v,*,idle=False):
    dur=2.
    a=person(id,[pos(0.,x,z)] if idle else [pos(0.,x,z),pos(dur,u,v)],behaviour(0.,'idle' if idle else 'walk','rear'))
    a['contact']='terrain'
    if not idle:a['step_m']=.349
    return a


def shot(i,world,name,cameras,actors,target,why,expect):
    return dict(id=i,world=world,name=name,type='wide',duration=2.,focus=target,camera=cameras,
                actors=actors,beat=why,activity_view=dict(expects=expect,why=why,sample=.50))


def study(kind,*,isolated=False,p18_ground=False):
    c,_,_=setup()
    first={**c[0]}
    id='nisa' if kind=='clinic' else 'damar'
    first.update(id=id,name=id.capitalize(),shirt='#877383' if kind=='clinic' else '#706e83')
    if kind=='clinic':
        first.update(hair='tie',height=1.61,face_shape='oval')
        w='posyandu_bukit'
        h=timber('rumah_layanan',[.15,9.17],True,4.)
        h['wall']='#a59670';h['dimensions']=[4.96,4.16,2.40];h['porch']=.98
        h['timber']['door_height']=2.02
        h['timber']['windows'][0].update(state='open',center=.48,sill=.97)
        world=dict(id=w,extent=46.,wind=.34,earth_material=dict(color='#9a8059',contrast=.36,damp=.19),
           atmosphere=dict(mist=.22),
           objects=[h,tree('ketapang',-3.77,6.35,7.77,4.48,23),tree('bambu_jauh',4.36,10.45,7.6,3.85,93,'bamboo'),
                        tree('far_tree',-.84,16.40,8.71,4.8,58),
                        house('shaded_home',[5.68,15.26],[3.13,3.29,2.26],-10.,'#9a806a','#716a63','hip')],
           paths=[dict(id='masuk_pos',points=[[.10,4.13],[.10,4.55],[.10,5.015]],width=1.14,
                       rise=.017,worn=True,color='#ad956e',endings=dict(start=dict(kind='join',route='gang_desa',
                       why='The short access begins at the full edge of the shared village lane.'))),
                  dict(id='gang_desa',points=[[-14.,6.70],[-7.68,6.23],[-3.49,4.59],[-2.60,3.42],
                       [2.89,3.42],[6.62,4.76],[9.26,6.64],[16.,10.09]],width=1.42,
                       rise=.017,worn=True,color='#a38b63')],
           ground_cover=dict(context='home_yard',regions=[rect(-6.,4.22,-1.67,11.68),rect(2.7,4.31,5.67,13.66)],
                             density=.51,patch_scale=1.03,seed=19,grass=dict(height=.125)),
           instances=[placed('petunjuk','public_info',-1.33,6.12,5.),
                      placed('tunggu','bench_wood',1.33,6.36,5.),
                      placed('daftar','listing_counter',.16,8.58,4.)],
           signage=[sign('arah','POSYANDU', 'petunjuk','head'),
               dict(id='papan_waktu',text='TUNGGU\nDI TERAS',ink='#4f5143',size=.44,
                    target=dict(object='petunjuk',part='paper',face='front',uv=[.055,.045,.95,.96]))],
           set_activity=dict(use='A small public health post: visitors read the opening board, wait under shelter and check in.',
             groups=[group('identify','Recognize the service entrance from its public notice.',('petunjuk','head')),
                     group('wait','Sit off the walking route while waiting.',('tunggu','seat')),
                     group('register','Leave registration on a fixed working surface.',('daftar','countertop'))],
             keep_clear=['masuk_pos']))
        if isolated:
            world['objects']=[o for o in world['objects'] if o['kind']!='neighbor_house']
            world['setting']=dict(context='home',landmark=h['id'],route=['masuk_pos'])
        else:
            world['objects'] += [house('teras_kiri',[-4.75,11.60],[2.82,2.67,2.02],13.,
                                       '#9f8a70','#656f64','shed',.49),
                                 house('rumah_belokan',[5.34,7.74],[2.48,2.44,2.01],-20.,
                                       '#ad8974','#666867','gable',.39),
                                 house('warung_lorong',[-5.21,1.04],[2.52,2.34,1.99],35.,
                                       '#8e8874','#6a665f','hip',.36),
                                 house('rumah_ujung_gang',[-10.32,2.36],[2.84,2.53,2.09],24.,
                                       '#947a72','#6a7462','gable',.40)]
            world['setting']=dict(context='village',landmark=h['id'],route=['gang_desa'],
                                  cues=['teras_kiri','rumah_belokan'],
                                  settlement=dict(intent='hamlet',
                                      homes=[o['id'] for o in world['objects'] if o['kind'] in ('neighbor_house','timber_house')],
                                      why='Show the clinic as a public building within inhabited lanes. Neighbor rooflines extend beyond its porch and remain distinct.'))
        if not p18_ground:
            # Draw the clean entrance and shared track before marking growth:
            # one uneven foreground edge, short tufts beside traffic, and
            # modest patches under the trees (also readable on the reverse).
            world['earth_material'].update(contrast=.52)
            world['ground_cover']['grass'].update(color='#778153',clumps=[
                dict(at=[-1.41,1.87],radius=.61,height=.195),
                dict(at=[-.27,1.63],radius=.45,height=.145),
                dict(at=[.67,1.67],radius=.48,height=.164),
                dict(at=[.83,2.27],radius=.19,height=.104),
                dict(at=[-1.67,4.62],radius=.36,height=.145),
                dict(at=[1.94,4.83],radius=.39,height=.174),
                dict(at=[-.83,5.35],radius=.28,height=.161),
                dict(at=[-3.27,6.31],radius=.69,height=.182),
                dict(at=[-2.36,1.69],radius=.48,height=.151),
                dict(at=[-2.62,5.62],radius=.37,height=.146),
                dict(at=[-1.69,1.06],radius=.27,height=.106),
                dict(at=[-.15,2.21],radius=.18,height=.082),
            ])
        # Waiting bench is on the hero porch's continuous floor surface. Push
        # the legs into the 0.46 m deck through the actual support query.
        headings=[
            shot('dari_halaman',w,'Pengunjung dan pintu posyandu',
                 [cam(0.,[-.58,2.26,.02],[.28,1.57,10.44],.355,.423),
                  cam(2.,[-.39,2.19,.36],[.31,1.56,10.41],.361,.428,'smooth')],
                 [performer(first,id,-.29,3.7,.12,5.22)],'petunjuk',
                  'Recognize the health post along a shared lane; check the useful waiting space closer.', ['identify']),
            shot('dari_teras',w,'Di mana harus menunggu dan mendaftar',
                 [cam(0.,[1.10,1.70,4.83],[.49,1.24,7.72],.458,.423),
                  cam(2.,[.99,1.72,4.97],[.45,1.27,7.76],.457,.423,'smooth')],
                 [],'daftar','Read the sheltered check-in desk and waiting furniture from the oblique entrance.', ['register','wait'])]
        headings[0]['type']='establish'
        headings[0]['beat']='Read the public entrance in its surroundings. The lane carries on between the buildings.'
        if not isolated:
            headings[0]['coverage']=dict(purpose='place',watch=dict(kind='world',id=w),
                                         reason='Locate the community post among separated houses and an ordinary shared lane.')
        rev=shot('lihat_balik_gang',w,'The shared lane from the side of the clinic',
                 [cam(0.,[2.51,1.83,4.56],[-5.21,1.51,3.21],.412,.432),
                  cam(2.,[2.28,1.81,4.62],[-5.52,1.49,3.14],.414,.436,'smooth')],
                 [],'rumah_layanan','Check where the lane continues when looking back from the clinic.', ['wait'])
        rev.pop('activity_view')
        rev['type']='reverse'
        if not isolated:
            rev['focus']='warung_lorong'
        else:rev.pop('focus')
        headings.append(rev)
        defs=[bench(),clinic_counter(),clinic_board()]
        story='# Posyandu di Bukit\n\nNisa mendatangi posyandu kecil sebelum jadwal buka. Papan menunjukkan tempat menunggu, dan meja pendaftaran ada di balik pintu.\n'
    else:
        w='halte_kota'
        world=dict(id=w,extent=43.,wind=.21,earth_material=dict(color='#878580',contrast=.29,damp=.22),
          atmosphere=dict(mist=.25),
          paths=[
            dict(id='trotoar',points=[[-2.4,-3],[-2.4,5.95],[-2.39,16.75],[-2.85,31.]],
              width=1.70,rise=.062,paving=dict(lay='crosswise',brick=[.37,.183],joint=.012,relief=.008,
                  color='#9c9a8f',kerb=dict(side='right',width=.175,unit_length=.77,color='#b4a995')))],
          ground=[dict(id='aspal',points=rect(-1.46,-8.,4.54,34.5),height=.005,color='#625f61',sealed=True)],
          setting=dict(context='custom',landmark='trotoar',route=['trotoar']),
          objects=[tree('terminal_tree',-5.74,11.72,7.16,3.22,38),
                   tree('tertiary',5.89,17.92,8.25,4.30,56)],
          instances=[placed('halte','city_shelter',-5.17,10.73,0.),
                     placed('mobil_tunggu','city_minibus',.79,10.98,18.),
                     placed('toko_kiri','city_green_facade',-5.67,16.71,10.,1.14),
                     placed('toko_tiket','city_sand_facade',-1.90,20.8,4.,1.20),
                     placed('kantor_jauh','city_green_facade',3.52,22.13,-13.,1.28)],
          signage=[sign('lokasi','TERMINAL KOTA','halte','fascia'),
                   sign('jurusan','JALUR 06','mobil_tunggu','route_plate')],
          set_activity=dict(use='A neighborhood terminal approach keeps pedestrians on a curbside walk, waiting under cover and boarding next to a van.',
              groups=[group('shelter','Stand under cover and read the route board.',('halte','fascia')),
                      group('queue','Wait separately from the road before boarding.',('halte','seat'),('halte','timetable')),
                      group('vehicle','See the parked city minibus alongside the walk.','mobil_tunggu')],
              keep_clear=['trotoar']))
        # Front-facing minibus route inset needs a right face on the X-front.
        world['signage'][1]['target']['face']='right'
        # The plate must have enough physical height/ink space; keep the
        # number sparing so it reads only in the closer camera.
        world['signage'][1]['text']='06'
        headings=[
            shot('mendekati_terminal',w,'Trotoar, tempat menunggu dan angkot',
                 [cam(0.,[-2.18,1.90,2.87],[-2.06,1.45,11.05],.357,.412),
                  cam(2.,[-2.05,1.85,3.16],[-2.10,1.45,11.08],.363,.419,'smooth')],
                 [performer(first,id,-2.27,5.78,-2.34,7.94)],'halte',
                 'Orient the viewer to a pedestrian curb, covered shelter and a vehicle, not a rural house.', ['shelter','queue','vehicle']),
            shot('sisi_angkot',w,'Posisi angkot dari jalur penumpang',
                 [cam(0.,[4.36,1.68,13.89],[1.02,1.26,10.94],.489,.433),
                  cam(2.,[4.19,1.68,13.78],[1.04,1.28,10.96],.487,.434,'smooth')],
                 [],'mobil_tunggu','Check the route card and grounded wheels from the opposite side of the bay.', ['vehicle'])]
        defs=[public_shelter(),city_infill('city_green_facade','#7b8c81','#abb298',.14),
              city_infill('city_sand_facade','#a39a7f','#8d7669',.28),minibus()]
        story='# Terminal Kecil\n\nDamar menuju halte sambil melihat angkot 06 yang menunggu keluar. Jalur orang dan jalur kendaraan tidak menyatu.\n'
    return [first],[world],dict(shots=headings,audio=[]),dict(schema_version=1,components=defs),story


def author(ep,setting,*,isolated=False,p18_ground=False):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    cast,worlds,treat,defs,story=study(setting,isolated=isolated,p18_ground=p18_ground)
    starter=json_read(ep/'project.json')
    project={**starter,'renderer':'threejs','fps':24,'palette':'rimba_day','captions':'off',
             **({'settlement_gate':True} if setting=='clinic' else {})}
    for key,value in [('project',project),('cast',cast),('worlds',worlds),('treatment',treat),('components',defs)]:
        write(ep/(key+'.json'),value)
    (ep/'story.md').write_text(story,encoding='utf-8')


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--episode',required=True)
    a.add_argument('--setting',choices=('clinic','terminal'),required=True)
    a.add_argument('--isolated-clinic',action='store_true',help='Matched layout study of an intentional stand-alone post')
    a.add_argument('--p18-ground',action='store_true',help='Use the earlier ground only in the matched clinic study')
    o=a.parse_args()
    if o.isolated_clinic and o.setting!='clinic':a.error('--isolated-clinic is for the clinic setting')
    if o.p18_ground and o.setting!='clinic':a.error('--p18-ground is for the clinic setting')
    author(episode(o.episode),o.setting,isolated=o.isolated_clinic,p18_ground=o.p18_ground)
