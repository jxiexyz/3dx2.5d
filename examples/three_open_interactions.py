"""New carried lantern and two new socket-driven rideable components."""
from math import cos,sin,tau
import argparse
from kampung import model
from kampung.style import ROOT,json_read
from .pov_story import setup
from .demo import cam
from .three_hamlet_story import house
from .bentang_alam import tree

def box(id,material,lo,hi):
    return dict(id=id,kind='box',material=material,points=[lo,hi])

def line(id,material,points,stroke):
    return dict(id=id,kind='line',material=material,points=points,stroke=stroke)

def socket(id,part,at):
    return dict(id=id,part=part,at=at)

def pos(t,x,z,ease='linear'):return dict(t=t,at=[x,z],ease=ease)

def scene():
    cast,_,_=setup()
    c=cast[0]
    c.update(skin='#FBE6DC',shirt='#C9A07C',bottom='#111112',hair='crop',hair_color='#111112',
             shoe='#D2382C',illustration=dict(version='kampung_riso',model='rana'))
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_day','captions':'off'}
    w=dict(id='yard',extent=38,wind=.06,
           environment=dict(seed=319,look=dict(yaw=-60.,elevation=43.,key=1.15,fill=1.55,warmth=.44,
                            shadows=True,shadow_center=[0.,7.5],shadow_size=19.,
                            fog=[17.,55.],contact=.36,material=.22)),
           earth_material=dict(color='#9c8266',contrast=.32,damp=.09,scale=1.24,seed=392),
           ground_cover=dict(context='home_yard',seed=319,density=.55,patch_scale=1.05,
                      regions=[[[-7,0],[-1.48,0],[-1.48,20],[-7,20]],[[1.48,0],[6,0],[6,20],[1.48,20]]],
                      grass=dict(color='#657150',height=.128,lean=.66,clumps=[
                         dict(at=[-1.92,4.92],radius=.27,height=.17),
                         dict(at=[2.02,5.84],radius=.43),
                         dict(at=[-2.02,7.72],radius=.37),
                         dict(at=[2.15,9.51],radius=.48,height=.20)])),
           paths=[dict(id='lane',points=[[0,1],[0,5],[0,9],[0,18]],width=2.65,color='#a68a68',worn=True,
                       rise=.016)],
           objects=[tree('tepi_kiri',-4.8,9.1,5.6,3.2,seed=319),
                    tree('tepi_kanan',4.1,13.5,5.7,3.5,seed=127),
                    house('home_left',[-4.7,13.8],[3.7,3.0,2.5],8.,'#a5a78c','#606860','gable',.45),
                    house('home_right',[4.1,18.35],[3.56,3.03,2.45],-17.,'#ae977d','#745e58','hip',.57)])
    return p,c,w

def actor(c,track,act='idle',face='front'):
    return dict(id=c['id'],heading=0.,contact='terrain',path=track,acting=[dict(t=0.,act=act,face=face)])

def take(c,id,seconds,actor_row,eye,look,lens=.62,angle='medium'):
    return dict(id=id,world='yard',name=id.replace('_',' ').title(),type=angle,duration=seconds,
                actors=[actor_row],camera=[cam(0.,eye,look,lens,.50)],
                beat='Read the measured contact, route and the performer rather than copying a preset action.')

def carry():
    p,c,w=scene()
    a=[.34,5.42];b=[.34,6.55]
    def table(id,at,tone):
        legs=[box('leg_'+str(i),'dark',[x-.029,0,z-.029],[x+.029,.80,z+.029])
              for i,(x,z) in enumerate([(-.23,-.19),(.23,-.19),(-.23,.19),(.23,.19)])]
        pieces=[{**box('top','grain',[-.29,.80,-.24],[.29,.865,.24]),'color':tone},
                *[{**q,'color':'#574d40'} for q in legs]]
        for part in pieces:part.pop('material')
        return dict(kind='authored',id=id,at=at,parts=pieces)
    w['objects'] += [table('bench_a',a,'#947a61'),table('bench_b',b,'#9e8366')]
    w['instances']=[dict(id='lantern_a',component='squared_lantern',at=a)]
    lantern=dict(id='squared_lantern',description='A new portable square field lamp with a real top handle and broad base.',
          materials=dict(brass='#bc9561',frame='#4b665f',lens='#dbc997',ink='#3a4643'),
          parts=[box('base','ink',[-.115,0,-.091],[.115,.04,.091]),
                 box('lens','lens',[-.092,.035,-.068],[.092,.19,.068]),
                 *[box('rib_'+str(i),'frame',[x-.017,.02,z-.017],[x+.017,.22,z+.017])
                         for i,(x,z) in enumerate([(-.096,-.071),(.096,-.071),(-.096,.071),(.096,.071)])],
                 box('top','frame',[-.114,.191,-.085],[.114,.225,.085]),
                 box('left','brass',[-.094,.21,-.025],[-.065,.302,.025]),
                 box('right','brass',[.065,.21,-.025],[.094,.302,.025]),
                 box('grip','brass',[-.094,.288,-.022],[.094,.316,.022])],
          sockets=[socket('handle','grip',[0.,.303,0.])])
    times=(1.5,1.5)
    a0=actor(c,[pos(0,-.10,5.11),pos(.68,-.10,5.11),pos(1.5,-.10,5.73)],'walk')
    a1=actor(c,[pos(0,-.10,5.73),pos(.68,-.10,6.27),pos(1.5,-.10,6.27)],'walk')
    # A walking hold uses the real travel rig; contact state comes from the named handle.
    a0['acting']=[dict(t=0.,act='idle',face='front'),dict(t=.68,act='walk',face='front')]
    a1['acting']=[dict(t=0.,act='walk',face='front'),dict(t=.68,act='idle',face='front')]
    shots=[take(c,'take_lantern',times[0],a0,[2.65,1.61,3.81],[.0,1.06,5.56],.63),
           take(c,'set_lantern_down',times[1],a1,[-2.45,1.51,7.64],[.08,1.04,6.18],.63)]
    keys=[dict(shot='take_lantern',t=0.,at=[a[0],.881,a[1]],rest=dict(kind='box',id='bench_a',part='top')),
          dict(shot='take_lantern',t=14/24,at=[a[0],.881,a[1]],holder=dict(actor=c['id'],hand='right',grip='handle')),
          dict(shot='set_lantern_down',t=28/24,at=[b[0],.881,b[1]],rest=dict(kind='box',id='bench_b',part='top'))]
    t=dict(shots=shots,audio=[],continuity=dict(props=[
        dict(world='yard',prop='lantern_a',driver='hand',carry_height=.063,keys=keys,grips=[dict(id='handle',socket='handle')])]))
    return p,[c],[w],t,[lantern]

def wheel(parts,z,r,wid):
    width=.049;pieces=[]
    def pt(x,u,radius):return [x,r+radius*cos(u),z+radius*sin(u)]
    def poly(suffix,mat,xyz):
        name=f'{wid}_{suffix}'
        parts.append(dict(id=name,kind='polygon',material=mat,points=xyz))
        pieces.append(name)
    for j,x in enumerate((-width,width)):
        poly(f'disc_{j}','rubber',[pt(x,tau*i/24,r) for i in range(24)])
        poly(f'hub_{j}','dark',[pt(x*1.085,tau*i/14,.074) for i in range(14)])
        for i,u in enumerate((0.,tau*.42)):
            name=f'{wid}_spoke_{j}_{i}'
            parts.append(line(name,'rim',[pt(x*1.075,u+tau*.5,r*.68),[x*1.075,r,z],pt(x*1.075,u,r*.68)],.017))
            pieces.append(name)
    for j in range(8):
        a=tau*j/8;b=tau*(j+1)/8
        poly(f'tread_{j}','rubber',[pt(-width,a,r),pt(width,a,r),pt(width,b,r),pt(-width,b,r)])
    return pieces,socket(wid+'_ground',wid+'_disc_0',[-width,0.,z])

def vehicle(small=False):
    # Different component dimensions and features; the ride adapter sees
    # only their named sockets and authored axle data.
    R=.252 if small else .287
    front=.61 if small else .69;back=-.55 if small else -.60
    seat_y=.73 if small else .765;seat_z=-.145
    peg_y=.303; peg_z=-.15 if small else -.20
    h_y=1.065 if small else 1.09; h_z=.39 if small else .405
    parts=[]
    rear,g0=wheel(parts,back,R,'rear')
    ahead,g1=wheel(parts,front,R,'front')
    mounts=[g0,g1]
    parts.extend([
       line('main_tube','dark',[[0,R,back],[0,.49,-.32],[0,.42,.13],[0,.73,.32],[0,.93,h_z+.025]],.087),
       line('fork','rim',[[0,R,front],[0,.70,h_z+.096],[0,h_y-.04,h_z+.026]],.065),
       line('bars','dark',[[-.265,h_y,h_z],[0,h_y-.045,h_z+.026],[.265,h_y,h_z]],.034),
       box('grip_l','rubber',[-.296,h_y-.026,h_z-.028],[-.217,h_y+.026,h_z+.028]),
       box('grip_r','rubber',[.217,h_y-.026,h_z-.028],[.296,h_y+.026,h_z+.028]),
       box('seat','rubber',[-.125,seat_y-.064,seat_z-.215],[.125,seat_y,seat_z+.105]),
       box('step_l','rim',[-.252,peg_y-.040,peg_z-.065],[-.124,peg_y,peg_z+.065]),
       box('step_r','rim',[.124,peg_y-.040,peg_z-.065],[.252,peg_y,peg_z+.065]),
       box('lamp','rim',[-.079,.77,h_z+.018],[.079,.881,h_z+.132]),
       box('glass','glass',[-.062,.789,h_z+.132],[.062,.862,h_z+.149]),
    ])
    if small:
       parts.extend([box('battery','panel',[-.094,.30,-.42],[.094,.495,-.11]),
                     box('stepboard','dark',[-.135,.27,-.37],[.135,.337,.24]),
                     box('basket','mesh',[-.137,.74,h_z+.105],[.137,.84,h_z+.283]),
                     box('front_guard','panel',[-.075,.355,.49],[.075,.435,.75])])
    else:
       parts.extend([box('block','rim',[-.138,.31,-.36],[.138,.499,.19]),
                     box('tank','panel',[-.134,.548,-.08],[.134,.698,.274]),
                     box('badge','glass',[-.146,.618,.04],[-.132,.644,.235]),
                     line('rear_guard','panel',[[0,.43,back-.197],[0,.58,back-.116],[0,.61,back+.042],[0,.57,back+.17]],.124),
                     line('exhaust','dark',[[.146,.33,.107],[.148,.258,-.33],[.148,.294,-.64]],.057),
                     box('pipe_tip','rim',[.120,.254,-.731],[.177,.320,-.622])])
    mounts.extend([socket('seat','seat',[0.,seat_y,seat_z]),
                   socket('hand_left','grip_l',[-.25,h_y,h_z]),socket('hand_right','grip_r',[.25,h_y,h_z]),
                   socket('foot_left','step_l',[-.199,peg_y,peg_z]),socket('foot_right','step_r',[.199,peg_y,peg_z])])
    rolls=[dict(parts=names,pivot=[0.,R,z],radius_m=R) for names,z in ((rear,back),(ahead,front))]
    return (dict(id='quiet_scooter' if small else 'field_motor',
                 description='Original measured utility scooter with fixed pegs' if small else 'Original modest motorbike with rigid seat, pegs and horn lamp',
                 materials=dict(dark='#3c4745',rubber='#2f3534',rim='#acb4a3', glass='#d7c99a',
                                panel='#849789' if small else '#864b43',mesh='#6e7e6e') if small else
                           dict(dark='#3c4745',rubber='#2f3534',rim='#acb4a3',glass='#d7c99a',panel='#864b43'),
                 parts=parts,sockets=mounts),rolls)

def ride(small):
    p,c,w=scene()
    comp,wheels=vehicle(small)
    w['instances']=[dict(id='rideable',component=comp['id'],at=[0,5.95])]
    mark=[-.43,5.805]
    a0=actor(c,[pos(0,*mark)],'idle','left')
    a1=actor(c,[pos(0,*mark)],'hold','rear')
    a2=actor(c,[pos(0,*mark)],'hold','right')
    shots=[take(c,'board_from_side',2.,a0,[-2.91,1.57,4.81],[-.08,.97,5.95],.67),
           take(c,'follow_along_lane',1.583333333333,a1,[2.81,1.58,5.69],[.0,.99,6.64],.67),
           take(c,'ride_reverse',1.50,a2,[-2.47,1.57,10.74],[.0,1.02,8.68],.69)]
    # The shot camera changes; the actor and the actual component never reset.
    route=[dict(t=0.,at=[0.,5.95],heading=0.),dict(t=1.87,at=[0.,5.95],heading=0.),
           dict(t=3.58,at=[0.,7.85],heading=0.,ease='smooth'),dict(t=5.06,at=[0.,9.85],heading=0.,ease='smooth')]
    roles=('seat','hand_left','hand_right','foot_left','foot_right')
    t=dict(shots=shots,audio=[],rides=[dict(world='yard',object='rideable',actor=c['id'],board=[.37,1.78],
          mounts={r:r for r in roles},ground=['rear_ground','front_ground'],route=route,wheels=wheels,lean=.10)])
    return p,[c],[w],t,[comp]

def surface_direction(component):
    """Scheme for these parts, not a requirement that all elements look teal."""
    cid=component['id']
    choices={
        'squared_lantern':{'frame':'blue_steel','ink':'smoked_steel','lens':'ice_glass','brass':'amber_glass'},
        'field_motor':{'dark':'smoked_steel','rubber':'graphite_rubber','rim':'dull_steel','glass':'ice_glass',
                       'panel':'lagoon_enamel'},
        'quiet_scooter':{'dark':'blue_steel','rubber':'graphite_rubber','rim':'dull_steel','glass':'ice_glass',
                         'panel':'indigo_enamel','mesh':'dull_steel'}
    }
    materials={key:dict(swatch=swatch) for key,swatch in choices[cid].items()}
    # The visible lantern handle is painted metal, not colored glass.
    if cid=='squared_lantern':
        materials['brass']=dict(swatch='oxide_enamel',color='#b69060',strength=.33)
    return {**component,'materials':materials}


def author(ep,variant,materials=True):
    if not model.untouched_story(ep):raise ValueError('use a fresh episode')
    p,c,w,t,catalog=carry() if variant=='carry' else ride(variant=='scooter')
    if materials:catalog=[surface_direction(o) for o in catalog]
    for k,v in zip(('project','cast','worlds','treatment','components'),(p,c,w,t,dict(schema_version=1,components=catalog))):
        model.write(ep/(k+'.json'),v)
    prose=('Raka mengangkat lentera berkotak, membawanya, lalu meletakkannya di meja lain.'
           if variant=='carry' else 'Raka naik ketika kendaraan diam, lalu bergerak di jalan ketika kedua pijakan sudah terpasang.')
    (ep/'story.md').write_text('# Coba Interaksi\n\n'+prose+'\n',encoding='utf-8')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--episode',required=True)
    a.add_argument('--variant',choices=('carry','motor','scooter'),default='carry')
    a.add_argument('--previous-paint',action='store_true',help='keep earlier explicit paints for a matched comparison')
    p=a.parse_args();author(model.episode(p.episode),p.variant,not p.previous_paint)
