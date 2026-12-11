"""Independent adult character art, linked reverse angles, and locomotion studies."""
import argparse
from copy import deepcopy
from math import cos,sin,radians

from examples.demo import cam,pos
from examples.environment_studio import data as environment
from kampung import model
from kampung.poses import Support
from kampung.style import ROOT,json_read
from kampung.world import World


def orbit(t,x,z,y,angle,distance=3.05,lens=.71,aim=.82):
    th=radians(angle)
    return cam(t,[x+distance*sin(th),y,z+distance*cos(th)],[x,aim,z],lens,.48,'smooth')


def event(t,act,**meta):
    return dict(t=t,act=act,face='front',**meta)


def data():
    original,stages,_=environment()
    by={a['id']:a for a in original}
    cast=[]
    for id,frame,skin,shirt,pants,shoe in [
        ('rana','balanced','#dca17d','#bd9674','#555c66','#55443b'),
        ('ika','slender','#ddab88','#779ca8','#555c66','#62504a')]:
        a={**by[id],'illustration':{'version':'organic_v2','frame':frame},
           'skin':skin,'shirt':shirt,'bottom':pants,'shoe':shoe,'hair_color':'#292526'}
        cast.append(a)
    # Shape choices are independent of identity, age, hair, voice and wardrobe.
    cast.extend([
      dict(cast[0],id='ardi',name='Ardi',height=1.56,build=.89,portrait_age='teen',
           illustration={'version':'organic_v2','frame':'slender','head_size':1.03},
           shirt='#85916a',skin='#b57b5a',hair='short_part',face_shape='oval'),
      dict(cast[1],id='bu_ema',name='Bu Ema',height=1.57,build=1.10,portrait_age='older',
           illustration={'version':'organic_v2','frame':'soft'},
           shirt='#9a6656',skin='#9f6d55',hair_color='#514743',hair='long',face_shape='round'),
    ])
    studio=dict(id='studio_karakter',extent=30.,wind=0.,atmosphere=dict(mist=0.,moon_strength=0.),
        objects=[dict(id='bangku',kind='bench',at=[0.,8.1],dimensions=[1.43,.44,.43],yaw=0.,material='#83745f'),
                 dict(id='dipan',kind='bed',at=[0.,11.],dimensions=[2.25,.86,.43],yaw=0.,material='#7a6856',cloth='#708389')],
        earth_material=dict(color='#aaa390',contrast=0.))
    village=deepcopy(stages[1])
    photos=[]
    def add(id,w,d,camera,actors,name,typ='medium',focus=None):
        s=dict(id=id,world=w['id'],duration=d,camera=camera,actors=actors,name=name,beat=name,type=typ)
        if focus is not None:s['focus']=focus
        photos.append(s);return s
    def person(id,path,actions,heading=0.,**opts):
        return dict(id=id,path=path,acting=actions,heading=heading,contact='terrain',**opts)
    add('gang',village,1.08,[cam(0.,[-.82,2.41,.61],[.06,1.33,8.6],.43,.44)],
        [],'House fronts, fence and worn lane establish the place','establish')
    # Two practical angles on one continuous movement, not two walk cycles.
    # Both hands remain separate from the strongly framed face/eyeline action.
    add('sampai_gang',village,1.50,[cam(0.,[1.75,1.65,1.93],[.04,1.15,4.23],.58,.46),
        cam(1.50,[1.36,1.60,2.77],[.08,1.17,5.13],.61,.46,'smooth')],
        [person('rana',[pos(0,.04,3.98),pos(1.50,.04,5.03)],[event(0,'walk')],step_m=.37,performance='pulang',
                head_keys=[dict(t=0,yaw=0.),dict(t=1.5,yaw=17.,ease='smooth')],
                expression_keys=[dict(t=0,mood='neutral'),dict(t=1.5,mood='concerned',strength=.42,gaze=.27)])],
        'Rana brings the basket up the lane, noticing Ika off frame','medium','rana')
    add('balik_gang',village,1.62,[cam(0.,[1.03,1.68,7.33],[.05,1.19,5.40],.70,.46),
        cam(1.62,[1.06,1.77,7.93],[.05,1.17,6.12],.68,.45,'smooth')],
        [person('rana',[pos(0,.04,5.03),pos(.63,.04,5.46),pos(1.26,.03,5.69,'smooth')],
          [event(0,'walk'),event(1.29,'look')],step_m=.37,performance='pulang',
          head_keys=[dict(t=0,yaw=17.),dict(t=.63,yaw=20.,ease='smooth'),dict(t=1.52,yaw=4.,ease='smooth')],
          expression_keys=[dict(t=0,mood='concerned',strength=.42,gaze=.27),dict(t=1.48,mood='relieved',strength=.62,gaze=.4)])],
        'The look resolves while his footsteps settle against the same ground','reverse','rana')
    add('jawab',village,1.34,[cam(0.,[1.22,1.65,7.26],[.05,1.65,5.72],1.14,.46)],
        [person('rana',[pos(0,.03,5.69)],[event(0,'look')],step_m=.37,
          expression_keys=[dict(t=0,mood='relieved',strength=.62,gaze=.4),dict(t=.98,mood='neutral')],
          head_keys=[dict(t=0,yaw=4.),dict(t=.98,yaw=1.,ease='smooth')])],
        'Only the mouth and small eye reactions lead the reply; speaker cues have no voice','medium','rana')
    add('itari',studio,2.15,[orbit(0.,0.,5.25,1.26,-24.),orbit(.63,0.,5.25,1.26,30.),
          orbit(1.24,0.,5.25,1.23,82.),orbit(1.81,0.,5.25,1.30,139.),
          orbit(2.15,0.,5.25,1.29,178.)],
        [person('ika',[pos(0,0,5.25)],[event(0,'idle')])],'Orbit checks physical view and identity','medium','ika')
    add('lari',studio,2.15,[cam(0.,[-.25,1.43,1.15],[-1.02,1.01,4.11],.67,.47),
           cam(.70,[.16,1.43,1.16],[.19,1.01,4.11],.67,.47,'linear'),
           cam(1.56,[1.48,1.43,1.16],[1.54,1.01,4.11],.67,.47,'smooth'),
           cam(2.15,[1.49,1.43,1.16],[1.54,1.01,4.11],.67,.47,'smooth')],
        [person('ika',[pos(0.,-1.25,4.10),pos(.70,.21,4.10),pos(1.52,1.54,4.12,'smooth')],
                [event(0,'run'),event(1.53,'idle')],heading=90.,step_m=.49)],
        'Distance-driven run with arms and lift, then two-foot settle','medium','ika')
    add('jongkok',studio,2.51,[orbit(0.,0.,5.22,1.22,55.)],
        [person('ika',[pos(0,0,5.22)],[event(0.,'ready'),event(.28,'crouch_down',seconds=.65),
         event(1.,'crouched'),event(1.56,'crouch_up',seconds=.72),event(2.32,'ready')])],
        'Down onto planted heels and rise through the toes','medium','ika')
    mark=Support.create(studio['objects'][0],World(studio)).contact_mark
    add('duduk',studio,2.54,[orbit(0.,*mark,1.22,67.)],
        [person('ika',[pos(0,*mark)],[event(0.,'ready',target='bangku'),event(.13,'sit_down',target='bangku',seconds=.81),
              event(.99,'seated',target='bangku'),event(1.53,'stand_up',target='bangku',seconds=.86),
              event(2.42,'ready',target='bangku')])],
        'Bench supports the hips on entry, rest and exit','medium','ika')
    for shot in photos[-3:]:
        shot['continuity_reason']='Separate rehearsal trials on a neutral stage, not contiguous story time.'
    # Optional metadata is real original word timing/shape planning, no fake VO.
    dialogue=dict(schema_version=1,lines=[dict(id='sampai',speaker='rana',shot='jawab',
        text='Udah sampai.',source='timing_only',start=.16,end=1.17,
        visemes=[dict(t=t,shape=k) for t,k in ((0.,'rest'),(.10,'round'),(.25,'open'),(.46,'closed'),
                                               (.64,'open'),(.82,'wide'),(.94,'rest'))])])
    stage=[village,studio]
    t=dict(shots=photos,audio=[],carry_items=[dict(id='keranjang_rana',kind='basket',owner='rana',
           mount='right_hand',color='#ae8050',trim='#6e5545',size=[.29,.19,.23])])
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    return p,cast,stage,t,dialogue


def author(ep):
    if not model.untouched_story(ep):raise ValueError('Use a fresh locally initialized episode')
    for k,v in zip(('project','cast','worlds','treatment','dialogue'),data()):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Sampai di Gang\n\nRana kembali membawa keranjang dan melihat Ika di ujung gang. '
        'Sesudah cuplikan adegan, sesi latihan menampilkan satu orbit, lari yang melambat, jongkok dan duduk. '
        'Tidak ada rekaman suara. Ucapan di gang hanya cek viseme manual.\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--episode',required=True)
    a=p.parse_args();author(model.episode(a.episode))
