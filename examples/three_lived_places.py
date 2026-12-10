"""Original matched before/after stills: market exchange and a repair workflow."""
import argparse
from math import cos,pi,sin

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .ground_cover_story import rect
from .three_component_workshop import box,plate,library as workshops
from .three_hamlet_story import house
from .three_signage_story import line
from .timber_story import tree
from .pov_story import setup


def component(id,description,materials,parts):
    return dict(id=id,description=description,materials=materials,parts=parts)


def table(id,m,x0,x1,z0,z1,h):
    return [box(id,m,[x0,h-.095,z0],[x1,h,z1]),
        *[box(f'{id}_leg_{i}',m,[x-.039,0.,z-.039],[x+.039,h-.07,z+.039])
          for i,(x,z) in enumerate((a,b) for a in (x0+.09,x1-.09) for b in (z0+.075,z1-.075))]]


def crate(id,m,slat,x,y,z,size=.34):
    w,d=size*.5,size*.39
    return [box(id,m,[x-w,y,z-d],[x+w,y+.145,z+d]),
        *[box(f'{id}_line_{i}',slat,[x-w+.018,y+dy,z-d-.012],[x+w-.018,y+dy+.017,z-d+.007])
        for i,dy in enumerate((.038,.084))]]


def stall(id,fabric,counter,goods):
    """Same pieces are reusable; service side and exact goods are authored."""
    hue={'frame':'#796250','trim':'#5b4b41','canvas':fabric,'counter':counter,'box':'#947155',
         'sign':'#645148','goods':goods,'light':'#b3a472','cover':'#ceb88a'}
    pieces=[
        *[box(f'p{i}','frame',[x-.041,0.,z-.041],[x+.041,h,z+.041])
          for i,(x,z,h) in enumerate(((-1.05,-.66,2.04),(1.05,-.66,2.04),(-1.05,.64,2.32),(1.05,.64,2.32)))],
        box('front_beam','trim',[-1.13,1.974,-.714],[1.13,2.046,-.629]),
        plate('awning','canvas',[-1.30,2.11,-.825],[1.30,2.11,-.825],[1.30,2.36,.80],[-1.30,2.36,.80]),
        box('cloth_edge','canvas',[-1.28,1.975,-.855],[1.28,2.109,-.822]),
        box('back_rail','trim',[-1.11,1.42,.617],[1.11,1.498,.668]),
        box('letter_board','sign',[-.95,1.63,-.693],[.95,1.895,-.625]),
        *table('counter','counter',-.91,.91,-.62,.06,.82),
        plate('counter_apron','canvas',[-.83,.754,-.628],[.83,.754,-.628],[.83,.42,-.628],[-.83,.42,-.628]),
        *crate('stock','box','trim',-.63,.0,.37,.47),
        *crate('left_tray','box','trim',-.40,.82,-.26,.50),

    ]
    # Repeated small objects mean inventory, with distinct positions and trays.
    for i,(x,z,s) in enumerate(((-.54,-.22,.08),(-.39,-.31,.10),(-.27,-.21,.09),(-.47,-.36,.068))):
        pieces.append(box('stock_item_'+str(i),'goods',[x-s*.5,.966,z-.052],[x+s*.5,1.02+s*.48,z+.053]))
    if id=='stall_drinks':
        pieces.extend([
            box('thermos','goods',[.29,.824,-.31],[.51,1.176,-.088]),
            box('thermos_lid','light',[.31,1.17,-.30],[.49,1.221,-.106]),
            box('cup_stack','cover',[.60,.821,-.34],[.72,.967,-.214])])
    elif id=='stall_greens':
        pieces+=crate('second_stock','light','trim',.47,.821,-.25,.51)
        pieces.extend([box('leaves','cover',[.29,.955,-.31],[.56,1.018,-.18]),
                       box('bundles','goods',[.46,.982,-.39],[.62,1.083,-.20])])
    else:
        pieces.extend([
            box('order_bag','cover',[.32,.821,-.425],[.54,1.12,-.231]),
            box('order_bag_crease','light',[.35,1.045,-.432],[.508,1.084,-.414])])
    return component(id,'A serviced market stall with a real roof, table, storage and nameplate.',hue,pieces)


def open_shop():
    return component('service_shed','Working shelter with an open entrance and a real repair wall at the rear.',
      {'timber':'#89674f','edge':'#6b5144','roof':'#62685f','rear':'#9f8266','concrete':'#9e9482','mezz':'#755c4d'},
      [
        box('slab','concrete',[-2.45,-.04,-1.66],[2.43,.004,1.88]),
        *[box(f'post_{i}','timber',[x-.087,0,z-.085],[x+.087,h,z+.086]) for i,(x,z,h)
          in enumerate(((-2.28,-1.45,2.59),(2.25,-1.45,2.59),(-2.28,1.66,2.92),(2.25,1.66,2.92)))],
        box('header','edge',[-2.38,2.47,-1.54],[2.36,2.623,-1.39]),
        box('backbeam','edge',[-2.38,2.82,1.59],[2.36,2.961,1.73]),
        plate('awning','roof',[-2.64,2.632,-1.94],[2.63,2.632,-1.94],[2.63,2.99,1.89],[-2.64,2.99,1.89]),
        box('fascia','edge',[-2.64,2.508,-1.941],[2.63,2.652,-1.893]),
        box('wall','rear',[-2.23,.0,1.64],[2.22,2.82,1.72]),
        box('toe','edge',[-2.233,.0,1.619],[2.225,.185,1.653]),
        *[box('rear_batten_'+str(i),'mezz',[x-.019,.126,1.604],[x+.019,2.83,1.664])
          for i,x in enumerate((-1.72,-1.12,-.53,.24,1.03,1.58))],
        box('west_low','edge',[-2.35,0,-1.36],[-2.23,.475,1.60]),
        box('west_rail','timber',[-2.39,.47,-1.38],[-2.21,.56,1.64]),
        box('notice','edge',[.67,1.88,-1.59],[2.08,2.20,-1.52]),
      ])


def toolwall():
    return component('active_tool_wall','A practical repair station with mounted hand tools, opened case and task vise.',
     {'frame':'#695040','bench':'#957250','back':'#655e53','iron':'#818784','dark':'#464b49',
      'oxide':'#9b5143','tape':'#a37d57','cloth':'#66786f'},
      [box('pegboard','back',[-.88,1.05,.103],[.88,1.88,.172]),
       box('rail','frame',[-.94,1.03,.085],[.94,1.116,.191]),
       *table('bench','bench',-.91,.91,-.51,.164,.81),
       # Real recognizable hanging shapes; no tiny procedural pegboard dots.
       line('wrench_head','iron',(-.65,1.66,.077),(-.61,1.74,.077),(-.56,1.70,.077),stroke=.043),
       line('wrench_shaft','iron',(-.61,1.69,.077),(-.55,1.33,.077),stroke=.038),
       line('spanner','iron',(-.42,1.40,.078),(-.32,1.75,.078),stroke=.044),
       line('spanner_end','iron',(-.36,1.741,.079),(-.306,1.777,.079),(-.279,1.716,.079),stroke=.042),
       line('hammer','tape',(-.14,1.35,.079),(-.144,1.672,.079),stroke=.049),
       box('hammerhead','iron',[-.248,1.63,.056],[-.044,1.724,.106]),
       line('driver','iron',(.13,1.38,.081),(.13,1.61,.081),stroke=.023),
       line('driver_grip','oxide',(.13,1.61,.082),(.13,1.74,.082),stroke=.057),
       box('hanging_rag','cloth',[.46,1.28,.032],[.655,1.573,.135]),
       box('vise_base','dark',[.49,.809,-.48],[.783,.859,-.211]),
       box('vise_jaw_a','oxide',[.514,.855,-.46],[.778,.978,-.366]),
       box('vise_jaw_b','oxide',[.514,.863,-.306],[.776,.965,-.226]),
       line('vise_handle','iron',(.53,.889,-.481),(.762,.83,-.5),stroke=.026),
       box('case','dark',[-.56,.813,-.483],[-.13,.884,-.19]),
       plate('case_lid','oxide',[-.56,1.015,-.146],[-.13,1.015,-.146],[-.13,.876,-.188],[-.56,.876,-.188]),
       box('task_mat','cloth',[-.032,.814,-.46],[.349,.83,-.13]),
       box('small_parts','iron',[.074,.829,-.379],[.246,.869,-.226]),
      ])


def rack():
    return component('parts_shelf','Deep stock shelf with labelled bins, spare parts and folded stock kept off the floor.',
      {'wood':'#86634b','dark':'#5b4e43','oxide':'#9f6048','paper':'#c4ac7d','stock':'#696f68','steel':'#8c8d80'},
      [
        *[box('rail_'+str(i),'dark',[x-.051,0,z-.052],[x+.051,1.98,z+.052]) for i,(x,z)
          in enumerate((a,b) for a in (-.52,.52) for b in (-.24,.24))],
        *[box('shelf_'+str(i),'wood',[-.58,y-.067,-.274],[.58,y,.274]) for i,y in enumerate((.30,.82,1.34,1.92))],
        *crate('low_box','oxide','dark',-.23,.30,-.025,.59),
        *crate('stock_parts','stock','dark',.19,.82,-.038,.63),
        box('left_oil','oxide',[-.43,1.341,-.209],[-.27,1.62,.015]),
        box('left_cap','dark',[-.415,1.619,-.154],[-.287,1.672,-.047]),
        box('right_oil','stock',[-.18,1.341,-.212],[-.02,1.545,.015]),
        box('right_cap','dark',[-.159,1.543,-.156],[-.044,1.583,-.055]),
        box('tin','steel',[.086,1.342,-.155],[.38,1.578,.135]),
        box('upper_box','paper',[-.482,1.925,-.172],[.213,2.192,.191]),
      ])


def motorbike():
    """A real parked 1.91 m civilian motorbike, composed from local geometry."""
    material={'tire':'#363a39','metal':'#858b82','hub':'#666c68','body':'#587478','dark':'#424d4d',
              'seat':'#534d46','light':'#c7b78e','red':'#9f544d'}
    parts=[]
    def ring(x,r,z):
        return [(x+cos(i*pi/6)*r,.263+sin(i*pi/6)*r,z) for i in range(12)]
    for i,x in enumerate((-.645,.666)):
        near,far=ring(x,.263,-.052),ring(x,.263,.052)
        for k,r in enumerate((near,far)):
            parts.append(plate(f'tire_{i}_{k}','tire',*r))
            parts.append(plate(f'hub_{i}_{k}','hub',*ring(x,.158,(-1 if k==0 else 1)*.055)))
        for j in range(12):
            k=(j+1)%12
            parts.append(plate(f'tread_{i}_{j}','tire',near[j],near[k],far[k],far[j]))
    parts.extend([
      plate('left_cowl','body',[-.76,.62,-.138],[-.28,.715,-.177],[.16,.710,-.138],
                 [.443,.548,-.12],[.222,.373,-.129],[-.45,.372,-.137]),
      plate('right_cowl','body',[-.76,.62,.138],[-.28,.715,.177],[.16,.710,.138],
                 [.443,.548,.12],[.222,.373,.129],[-.45,.372,.137]),
      box('belt','dark',[-.79,.329,-.134],[-.14,.403,.136]),
      box('seat','seat',[-.74,.707,-.127],[.179,.802,.127]),
      box('footboard','dark',[-.20,.353,-.18],[.31,.393,.184]),
      plate('front_fairing','body',[.33,.482,-.10],[.586,.532,-.14],[.66,.94,-.101],[.471,.929,-.151]),
      box('headlight','light',[.588,.868,-.095],[.722,.989,.094]),
      box('rear_lamp','red',[-.866,.645,-.119],[-.766,.714,.119]),
      line('front_fork','metal',(.664,.263,-.061),(.547,.728,-.061),stroke=.062),
      line('stem','dark',(.523,.718,0),(.54,1.08,0),stroke=.064),
      line('handlebars','dark',(.556,1.062,-.205),(.539,1.087,0.),(.509,1.046,.225),stroke=.044),
      line('stand','metal',(-.13,.41,-.063),(-.22,.018,-.176),stroke=.039),
      plate('fender','body',[.424,.449,-.077],[.545,.523,-.083],[.72,.527,-.081],
          [.85,.479,-.078],[.83,.444,-.089],[.696,.48,-.094],[.555,.475,-.093]),
    ])
    return component('parked_motor','A human-scale parked civilian motorbike with grounded tires, brake hubs, kickstand, seat and lights.',material,parts)


def placed(id,comp,x,z,angle=0.,scale=1.):
    return dict(id=id,component=comp,at=[x,z],yaw=angle,scale=scale)


def sign(id,text,obj,part,ink='#f5e2b7'):
    return dict(id=id,text=text,ink=ink,size=.60,tracking=.035,
                target=dict(object=obj,part=part,face='front',uv=[.045,.065,.955,.935]))


def group(id,function,*evidence):
    return dict(id=id,function=function,
           evidence=[dict(object=e) if isinstance(e,str) else dict(object=e[0],part=e[1]) for e in evidence])


def show(id,world,name,d,focus,eyes,actors,beat,groups=()):
    out=dict(id=id,world=world,name=name,duration=d,type='wide',focus=focus,actors=actors,beat=beat,camera=eyes)
    if groups:out['activity_view']=dict(expects=list(groups),why=beat)
    return out


def build(active):
    cast,_,_=setup();first=cast[0]['id']
    cast=[*cast,{**cast[0],'id':'pedagang','name':'Ima','skin':'#ad775d','shirt':'#947057','hair':'tie','garment':'skirt','face_shape':'oval','height':1.58}]
    cast.append({**cast[0],'id':'juru_minum','name':'Yayan','shirt':'#768383','skin':'#a77754',
                 'height':1.64,'hair':'crop','wardrobe':{'outer':{'kind':'apron','color':'#a97658'}}})
    # Still generation checks the same location, cast and camera on both versions.
    def walk(id,d,x,z,a,b,face='rear'):
        q=person(id,[pos(0.,x,z),pos(d,a,b)],behaviour(0.,'walk',face))
        q.update(contact='terrain',step_m=.36)
        return q
    def idle(id,x,z,face='side'):
        return person(id,[pos(0.,x,z)],behaviour(0.,'idle','left' if face=='side' else face))
    g='pasar_pinggir';b='bengkel_gang'
    market=dict(id=g,extent=52,wind=.3,earth_material=dict(color='#ad8b63',contrast=.45,damp=.20),
                atmosphere=dict(mist=.19),
                paths=[dict(id='gang_umum',points=[[.06,-4],[.09,2.2],[.31,5.55],[.13,8.32],[-.76,13.0],[-.52,20.]],
                            worn=True,rise=.017,width=1.33,color='#bfa27b')],
                objects=[house('warung_tetap',[2.88,12.40],[3.05,2.9,2.23],-17.,'#ae8666','#6b655e','gable')],
                ground_cover=dict(context='home_yard',regions=[rect(-7.1,3.62,-3.67,15.9),rect(3.75,4.00,7.32,15.6)],
                   density=.4,patch_scale=.94,seed=31,grass=dict(height=.15)))
    market['objects']+= [tree(f'tepi_{i}',x,z,h,k,413+i) for i,(x,z,h,k) in enumerate((
       (-4.17,7.95,6.6,3.8),(4.76,6.94,7.9,4.2),(-6.0,11.4,9.4,4.6),
       (5.15,13.7,8.5,4.0),(-1.5,16.4,8.45,4.7),(4.92,19.46,10.,4.8)))]
    market['instances']=[placed('lapak_beras','stall_grain',-2.06,7.38,14.)]
    market['signage']=[sign('padi','BERAS', 'lapak_beras','letter_board')]
    if active:
        market['objects'] += [
           house('tokoh_jauh',[-4.48,13.77],[2.75,2.56,2.08],19.,'#a98472','#5d646a','hip',.45),
           house('rumah_ujung',[4.37,16.77],[2.95,3.02,2.11],-11.,'#85907e','#807166','shed',.41)]
        market['instances'] += [placed('lapak_teh','stall_drinks',2.56,7.84,-25.,.98),
                                placed('lapak_sayur','stall_greens',1.58,10.76,5.,.84)]
        market['signage'] += [sign('teh','ES TEH', 'lapak_teh','letter_board'),
                              sign('sayur','SAYUR', 'lapak_sayur','letter_board')]
    market['set_activity']=dict(use='A morning roadside market: customers exchange at counters, and stocks wait off the public aisle.',
               groups=[group('grain','Measure and sell dry stock under cover.',('lapak_beras','counter')),
                       *( [group('drinks','Prepare drinks for people arriving from the other side.',('lapak_teh','counter')),
                           group('greens','A smaller vegetable stall further along the lane.','lapak_sayur')] if active else [])],
               keep_clear=['gang_umum'])
    # Workshop: a separate, repeatable workflow. The machine is low and the
    # foreground motorcycle uses the same measuring system as the character.
    workshop=dict(id=b,extent=42,wind=.24,earth_material=dict(color='#947756',contrast=.42,damp=.20),
           atmosphere=dict(mist=.25),
           paths=[dict(id='jalur_servis',points=[[.37,-2.0],[.44,3.1],[.48,5.79],[.45,6.69]],width=.9,worn=True,
                       rise=.008,color='#a38662')],
           objects=[tree('mangga',-3.82,8.39,7.15,4.21,70),tree('jati',-5.6,10.35,8.2,4.4,33),
                    tree('belakang',3.57,12.83,8.73,3.95,144),tree('bambu',5.36,9.,6.8,3.4,331,'bamboo')],
           ground_cover=dict(context='home_yard',regions=[rect(-6.,4.48,-3.3,12.55),rect(3.38,5.02,5.97,10.50)],
                             density=.33,patch_scale=.92,seed=71,grass=dict(height=.155)))
    workshop['instances']=[placed('atap_servis','service_shed',0.,8.35,0.),placed('mesin_cap','bearing_press',-1.23,8.89,0.)]
    workshop['signage']=[sign('papan_bengkel','BENGKEL', 'atap_servis','notice')]
    if active:
        workshop['instances'] += [
            placed('dinding_alat','active_tool_wall',-1.30,9.63,-1.7,.98),
            placed('rak_cadangan','parts_shelf',1.45,9.22,-8.),
            placed('motor_pelanggan','parked_motor',2.10,6.63,12.)]
    workshop['set_activity']=dict(use='A village repair shed: arrival out front, small parts clamped on a machine, hand tools and stocks behind.',
        groups=[group('bench','Service a small part on a dedicated bench machine.',('mesin_cap','desk')),
                *( [group('tools','Hang and select everyday tools behind the working bench.',('dinding_alat','pegboard')),
                    group('stock','Store parts by the work side without blocking the arrival lane.','rak_cadangan'),
                    group('waiting','Park a customer bike to the side before moving it in.','motor_pelanggan')] if active else [])],
        keep_clear=['jalur_servis'])
    defs=[stall('stall_grain','#827e55','#967551','#b19b72'),
          stall('stall_drinks','#9b6052','#8c684a','#8e7a44'),
          stall('stall_greens','#6c7e72','#83725b','#77844c'),
          open_shop(),toolwall(),rack(),motorbike()]
    press=workshops()['components'][0]
    press.update(id='bearing_press',description='Small hand press on a freestanding bench; remove or reposition at another kind of work bay.')
    press['materials'].update(paper='#6e756c',wood='#8c7050',edge='#645043',iron='#78817c',handle='#a75e4a')
    defs.append(press)
    d=2.
    a=walk(first,d,.18,3.31,.24,5.18)
    m_camera=[cam(0.,[.30,2.02,1.36],[.04,1.51,8.9],.375,.421),
              cam(d,[.15,1.94,1.67],[.26,1.48,8.9],.397,.427,'smooth')]
    crowd=[idle('pedagang',-2.09,7.50,'front'),idle('juru_minum',2.57,7.95,'front')] if active else []
    m=show('masuk_pasar',g,'Lapak dan jalur belanja',d,'lapak_beras',m_camera,[a,*crowd],
           'Read distinct exchange stations along one uninterrupted market lane.',
           ('grain','drinks','greens') if active else ('grain',))
    d=2.
    w_camera=[cam(0.,[-.62,1.82,3.04],[.65,1.21,8.15],.355,.43),
              cam(d,[-.39,1.80,3.21],[.76,1.27,8.13],.365,.43,'smooth')]
    man=walk(first,d,-.40,5.85,-.76,7.46)
    w=show('masuk_bengkel',b,'Masuk di sisi motor pelanggan',d,'mesin_cap',w_camera,[man],
           'Read the parked bike, real work surfaces and storage with a clear walking route.',
           ('bench','tools','stock','waiting') if active else ('bench',))
    d=2.
    # Counter-angle from the left edge, not a new location.
    side_cam=[cam(0.,[-.81,1.55,6.40],[-.31,1.14,8.65],.387,.445),
              cam(d,[-.70,1.56,6.50],[-.31,1.17,8.60],.395,.444,'smooth')]
    x=show('sisi_alat',b,'Bukti meja, alat dan rak',d,'mesin_cap',side_cam,[],
          'Move attention from arrival to the assembled bench and tool storage, leaving parking at the edge.',
          ('bench','tools','stock') if active else ('bench',))
    return cast,[market,workshop],dict(shots=[m,w,x],audio=[]),dict(schema_version=1,components=defs)


def author(ep,active):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    c,w,t,defs=build(active)
    for key,value in [('project',p),('cast',c),('worlds',w),('treatment',t),('components',defs)]:
        write(ep/(key+'.json'),value)
    (ep/'story.md').write_text('# Pasar Pagi dan Bengkel Gang\n\nDi dekat jalan yang sama, Raka melewati penjual beras lalu melihat bengkel tempat suku cadang ditata dan motor pelanggan menunggu. Dua contoh lokasi diracik untuk fungsi yang berbeda.\n',encoding='utf-8')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--episode',required=True)
    cli.add_argument('--bare',action='store_true',help='Matched camera and basic geometry, before adding functional detail.')
    o=cli.parse_args()
    author(episode(o.episode),not o.bare)
