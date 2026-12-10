"""Build an original riverbank stamp bench once, then reuse it in a village workroom."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .bentang_alam import lake
from .demo import behaviour,cam,person,pos
from .pov_story import setup
from .three_crowd_story import stage as town


def box(id,material,lo,hi,**opts):
    return dict(id=id,material=material,kind='box',points=[lo,hi],**opts)


def plate(id,material,*points):
    return dict(id=id,material=material,kind='polygon',points=points)


def library():
    press=dict(id='letter_stamp',description='Small manually operated padded stamp for an envelope at a civilian workbench.',
        materials=dict(wood='#856146',edge='#553e38',iron='#737d7c',handle='#ab5c49',paper='#d6bd94'),
        parts=[
            box('desk','wood',[-.54,.731,-.25],[.54,.826,.27]),
            box('front_rail','edge',[-.5,.622,-.22],[.5,.738,-.145]),
            *[box('leg_'+str(i),'wood',[x-.037,.0,z-.041],[x+.041,.745,z+.042])
              for i,(x,z) in enumerate(((-.442,-.183),(.44,-.183),(-.442,.192),(.44,.192)))],
            box('bed','edge',[-.24,.825,-.14],[.275,.88,.154]),
            box('backpost','iron',[-.22,.86,.075],[-.124,1.264,.172]),
            box('bridge','iron',[-.214,1.21,-.167],[.108,1.276,.170]),
            box('pad','iron',[-.061,.937,-.153],[.078,.979,-.013]),
            box('guide','edge',[-.01,.957,-.078],[.038,1.19,-.034]),
            box('shim','paper',[-.107,.879,-.135],[.154,.896,.063]),
            box('lever','handle',[-.158,1.082,-.221],[.365,1.136,-.132],anchor=[.318,1.11,-.176]),
            box('pivot_cap','iron',[-.182,1.084,-.246],[-.113,1.14,-.160]),
        ],
        sockets=[dict(id='handle_contact',part='lever',at=[.318,1.11,-.198])])
    canopy=dict(id='lean_to',description='Open four-post workshop with an angled canvas roof and raised supply rack.',
        materials=dict(wood='#816751',roof='#697462',trim='#b39974'),
        parts=[
            *[box('post_'+str(i),'wood',[x-.04,0.,z-.04],[x+.044,y,z+.043])
              for i,(x,z,y) in enumerate(((-1.38,-.84,2.27),(1.38,-.84,2.27),(-1.38,.84,2.56),(1.38,.84,2.56)))],
            box('lintel','trim',[-1.42,2.184,-.902],[1.42,2.276,-.795]),
            box('back_beam','wood',[-1.42,2.456,.79],[1.42,2.553,.904]),
            plate('roof','roof',[-1.58,2.275,-1.06],[1.58,2.275,-1.06],[1.58,2.564,1.08],[-1.58,2.564,1.08]),
            box('rack','wood',[-1.33,.44,.44],[-.67,.52,.86]),
            box('lower_rack','wood',[.68,.29,.50],[1.34,.365,.87]),
            box('rack_side_l','trim',[-1.314,.0,.511],[-1.238,.494,.85]),
            box('rack_side_r','trim',[-.749,.0,.533],[-.666,.487,.85]),
        ])
    return dict(schema_version=1,components=[press,canopy])


def stage():
    cast,_,_=setup();aid=cast[0]['id']
    bank=lake()
    bank['id']='tepian_cap'
    bank.pop('setting',None)
    bank['objects']=[x for x in bank['objects'] if x['id'] not in ('batu_tepi','batu_kiri')]
    bank['paths']=[]
    bank['instances']=[
        dict(id='bangku_cap',component='letter_stamp',at=[.2,3.37],motion={
            'lever':dict(axis='z',pivot=[-.143,1.107,-.174],
              turn=[dict(t=0,deg=0),dict(t=1.05,deg=0),dict(t=1.68,deg=-19,ease='smooth'),
                    dict(t=2.12,deg=-19),dict(t=2.63,deg=0,ease='smooth')]),
            'pad':dict(offset_keys=[dict(t=0,at=[0,0,0]),dict(t=1.05,at=[0,0,0]),
                  dict(t=1.68,at=[0,-.047,0],ease='smooth'),dict(t=2.12,at=[0,-.047,0]),
                  dict(t=2.63,at=[0,0,0],ease='smooth')])}),
        dict(id='naungan_tepian',component='lean_to',at=[.45,3.36],scale=.94),
    ]
    _,towns,_=town()
    yard=deepcopy(towns[0]);yard['id']='halaman_pahat'
    yard['instances']=[
        dict(id='cap_kedua',component='letter_stamp',at=[-.16,8.08],yaw=-34,scale=.82,
             materials=dict(wood='#6d7063',handle='#b08b55',paper='#bdb798')),
        dict(id='naungan_baru',component='lean_to',at=[-.09,8.36],yaw=-23,scale=.80,
             materials=dict(roof='#8b7567',trim='#b4aa94')),
    ]
    a=person(aid,[pos(0.,.345,2.912)],behaviour(0.,'idle','rear'))
    a.update(contact='terrain',heading=0.,
        gestures=[dict(hand='right',start=.38,touch=1.04,hold=2.68,end=3.18,
             socket=dict(object='bangku_cap',socket='handle_contact'))])
    one=dict(id='menekan_cap',world=bank['id'],name='Menekan cap di tepian',duration=3.375,type='wide',
       actors=[a],focus='bangku_cap',focus_part='lever',
       camera=[cam(0.,[2.43,1.55,.89],[.22,1.07,3.44],.57,.449),
               cam(3.375,[2.08,1.55,1.16],[.22,1.06,3.43],.62,.452,'smooth')],
       beat='Show the clamp on its bench by the water. Raka reaches for its actual handle and presses the envelope, then releases.')
    b=person(aid,[pos(0.,.78,7.24),pos(2.872,.90,8.77)],behaviour(0.,'walk','rear'))
    b.update(contact='terrain',heading=0.,step_m=.34)
    two=dict(id='cap_di_halaman',world=yard['id'],name='Bentuk yang sama di halaman',duration=2.875,type='wide',
       actors=[b],focus='cap_kedua',
       camera=[cam(0.,[2.61,1.64,4.93],[-.02,.96,8.09],.56,.455),
               cam(2.875,[2.36,1.67,5.16],[-.01,.97,8.11],.57,.455,'smooth')],
       beat='A second example, a different location and angle. A smaller weathered stamp and canopy share the same data definitions.')
    return cast,[bank,yard],dict(shots=[one,two],audio=[])


def author(ep):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,'palette':'rimba_day','captions':'off'}
    c,w,t=stage()
    for label,value in [('project',p),('cast',c),('worlds',w),('treatment',t),('components',library())]:
        write(ep/(label+'.json'),value)
    (ep/'story.md').write_text('# Bengkel Cap di Tepian\n\nRaka menekan cap surat di bawah naungan kecil dekat telaga. Contoh kedua memakai rancangan yang sama dengan warna, ukuran, sudut dan letak berbeda di halaman kampung.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    q=cmd.parse_args();author(episode(q.episode))
