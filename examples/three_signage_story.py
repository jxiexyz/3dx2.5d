"""Three world-surface lettering treatments along one village market lane."""
import argparse
from copy import deepcopy
from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .ground_cover_story import rect
from .pov_story import setup
from .three_component_workshop import box,plate
from .three_hamlet_story import house
from .timber_story import lamp,timber,tree


def line(id,m,*points,stroke=.018):
    return dict(id=id,kind='line',material=m,points=points,stroke=stroke)


def library():
    board=dict(id='warung_board',description='Weathered timber name board with a split grain edge and bolt heads fixed to a beam.',
     materials=dict(face='#4c695e',rim='#704d37',bolts='#b49369'),
     parts=[
        box('plaque','face',[-1.11,2.18,-.065],[1.11,2.64,.042]),
        box('upper','rim',[-1.168,2.632,-.085],[1.168,2.69,.053]),
        box('lower','rim',[-1.168,2.12,-.085],[1.168,2.17,.053]),
        *[box(f'peg_{i}','bolts',[x-.025,2.204,z],[x+.025,2.255,z+.034])
          for i,(x,z) in enumerate(((-1.05,-.089),(1.05,-.089)))],
     ])
    banner=dict(id='pasar_banner',description='A reversible cloth banner stretched on a light crossbar hanging from a single swivel.',
     materials=dict(cloth='#984a46',seam='#b47c68',pole='#876749',iron='#565148'),
     parts=[
        box('upright','pole',[1.04,0.,-.05],[1.17,2.62,.086]),
        box('arm','pole',[-.17,2.53,-.061],[1.21,2.63,.092]),
        line('cord','iron',(0.,2.55,0.),(0.,2.332,0.)),
        box('hanger','iron',[-.84,2.307,-.019],[.84,2.344,.029]),
        plate('cloth','cloth',[-.81,2.312,.006],[.81,2.312,.006],[.81,1.545,.006],[-.81,1.545,.006]),
        line('hem','seam',(-.786,1.579,.004),(.786,1.579,.004),stroke=.021),
     ])
    post=dict(id='laneway_post',description='One narrow shaded post in front of the shop, grounding foreground occlusion.',
     materials=dict(wood='#6c5544',foot='#766c61'),
     parts=[box('post','wood',[-.056,0.,-.067],[.056,3.82,.061]),
            box('footing','foot',[-.105,0.,-.118],[.08,.145,.111])])
    return dict(schema_version=1,components=[board,banner,post])


def stage():
    cast,_,_=setup()
    aid=cast[0]['id']
    store=timber('warung',[.05,10.15],False,5.)
    store['dimensions']=[5.56,3.98,2.45]
    store.update(wall='#ac855e',roof='#676360',porch=.78)
    store['timber']['wall_direction']='vertical'
    store['timber']['windows'][0]['state']='shuttered'
    store['timber']['trim']='#855e49'
    wid='gang_pasar'
    motion=dict(axis='y',pivot=[0.,2.333,.006],turn=[
        dict(t=0.,deg=-7.),dict(t=1.4,deg=8.,ease='smooth'),dict(t=2.9,deg=-5.,ease='smooth'),
        dict(t=4.7,deg=14.,ease='smooth'),dict(t=6.15,deg=6.,ease='smooth'),dict(t=7.75,deg=11.,ease='smooth')])
    objects=[store,lamp('lampu_warung',store,'front',1.86,1.64,'outside',.95,2.15),
      house('rumah_lorong',[-6.54,13.80],[3.16,3.42,2.10],15.,'#888779','#535c59','hip'),
      house('dapur_jauh',[5.82,17.22],[3.16,3.72,2.30],-12.,'#a68369','#655950','gable')]
    objects+= [tree(f'pohon_{i}',x,z,h,spread,i+19) for i,(x,z,h,spread) in enumerate([
       (-4.9,7.77,6.5,3.7),(4.2,5.98,6.5,3.7),(-5.8,10.78,8.9,4.3),
       (4.00,12.97,6.9,3.8),(-1.51,15.91,6.6,3.1),(6.91,18.4,9.,4.4)])]
    world=dict(id=wid,extent=42,objects=objects,wind=.43,atmosphere=dict(mist=.2),
        earth_material=dict(color='#a98460',contrast=.41,damp=.25),
        paths=[dict(id='jalur_pasar',points=[[-.72,-.85],[-.4,3.7],[.95,4.57],[2.1,5.42],
                 [2.56,6.39],[3.92,6.94],[5.32,8.63],[7.40,10.03]],worn=True,rise=.023,
                 color='#b79a70',width=1.44,endings=dict(
                   start=dict(kind='continue',why='The route extends past the approaching camera.',via=[[-1.,-9],[-4.7,-13.1],[-8.51,-21.],[-10.24,-30.4],[-7.12,-39.]]),
                   end=dict(kind='continue',why='Beyond the shop the lane leads under trees to nearby houses.',via=[[9.65,11.8],[14.,13.46],[20.,16.58]])))],
        ground_cover=dict(context='home_yard',regions=[rect(-7.2,4.54,-1.22,11.8),rect(3.52,5.2,7.15,12.5)],
             density=.54,patch_scale=.94,seed=74,grass=dict(height=.16)),
        instances=[
           dict(id='plang',component='warung_board',at=[.27,7.98],yaw=5,lift=.23),
           dict(id='umbul_jumat',component='pasar_banner',at=[2.17,6.39],yaw=-12,
                   motion={k:deepcopy(motion) for k in ('cloth','hanger','hem')}),
           dict(id='tiang_gang',component='laneway_post',at=[-.69,5.06],yaw=7),
        ],
        signage=[
           dict(id='nama_warung',text='WARUNG BU IMA',ink='#f5e4ae',size=.64,tracking=.038,
                target=dict(object='plang',part='plaque',face='front',uv=[.035,.065,.965,.935])),
           dict(id='cat_menu',text='KOPI  •  ES TEH',ink='#442a24',size=.55,tracking=.075,opacity=.81,
                target=dict(object='warung',wall='front',face='outside',rect=[-2.48,1.12,-.75,1.60])),
           dict(id='spanduk',text='JUMAT\nPASAR SORE',ink='#f9e6c1',size=.42,tracking=.08,opacity=.96,
                target=dict(object='umbul_jumat',part='cloth',face='front',uv=[.045,.055,.955,.905])),
           dict(id='spanduk_balik',text='PASAR\nSORE',ink='#f9e6c1',size=.46,tracking=.08,opacity=.95,
                target=dict(object='umbul_jumat',part='cloth',face='back',uv=[.045,.055,.955,.905])),
        ])
    def walk(d,x,z,u,v,heading,face='rear'):
        a=person(aid,[pos(0.,x,z),pos(d,u,v)],behaviour(0.,'walk',face))
        a.update(contact='terrain',heading=heading,step_m=.35)
        return a
    d1=2.625;d2=2.6666666667;d3=2.5
    shots=[
      dict(id='depan_warung',world=wid,name='Mendekati warung',duration=d1,type='establish',focus='plang',focus_part='plaque',
           actors=[walk(d1,-.36,3.75,.50,5.38,29)],beat='Approach the open shop along the lane. A near post passes across the wall for a moment.',
           camera=[cam(0.,[-1.18,1.78,2.2],[.41,1.87,7.78],.455,.425),
                   cam(d1,[-.30,1.73,2.77],[.73,1.86,7.60],.456,.425,'smooth')]),
      dict(id='dekat_spanduk',world=wid,name='Cat dan spanduk di pinggir jalan',duration=d2,type='medium',focus='umbul_jumat',focus_part='cloth',
           actors=[walk(d2,.50,5.38,2.02,5.82,57.)],beat='See the small wall paint and swivel banner in the same lane. Text stays on the material.',
           camera=[cam(0.,[1.14,1.65,2.70],[.83,1.92,7.18],.400,.431),
                   cam(d2,[1.33,1.65,2.73],[.85,1.92,7.18],.410,.435,'smooth')]),
      dict(id='balik_spanduk',world=wid,name='Sisi sebaliknya di lanjutan jalan',duration=d3,type='reverse',focus='umbul_jumat',focus_part='cloth',
           actors=[walk(d3,2.02,5.82,3.55,6.30,70.,'front')],beat='From the real back of the banner, read different lettering without mirroring either face.',
           camera=[cam(0.,[6.24,1.67,9.10],[2.65,1.84,6.04],.495,.43),
                   cam(d3,[6.02,1.64,8.93],[2.55,1.83,6.02],.493,.43,'smooth')]),
    ]
    return cast,world,dict(shots=shots,audio=[])


def author(ep):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_day','captions':'off'}
    c,w,t=stage()
    for label,value in [('project',p),('cast',c),('worlds',[w]),('treatment',t),('components',library())]:
        write(ep/(label+'.json'),value)
    (ep/'story.md').write_text('# Plang di Gang Pasar\n\nRaka melewati warung Bu Ima untuk melihat spanduk pasar sore yang baru digantung. Tiga jenis huruf berasal dari benda di jalur yang sama: kayu, cat dinding, dan kain.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    q=cmd.parse_args()
    author(episode(q.episode))
