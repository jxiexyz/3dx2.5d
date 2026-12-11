"""Native V3 acting study: recognizable adults, same real rig, no voice."""
import argparse
from copy import deepcopy
from .character_studio import data,orbit
from .demo import cam,pos,cap
from .dialogue_story import dialect
from kampung import model
from kampung.style import ROOT,json_read


def convert(cast):
    c=deepcopy(cast)
    for a in c:
        if a['id'] not in ('rana','ika'):continue
        ika=a['id']=='ika'
        a.update(hair='long' if ika else 'short_part',skin='#e8b89a',hair_color='#302a32',
                 shirt='#8daab5' if ika else '#bfa188',bottom='#47505f',shoe='#51454a',
                 garment='trousers',pattern='plain',face_shape='oval')
        if ika:a['brow_shape']='arched'
        a['illustration'].update(version='manhwa_v3',model=a['id'])
        if ika:a['illustration']['shirt_fit']='tailored'
    return c


def initial(actor,x,z,actions,**extra):
    return dict(id=actor,path=[pos(0.,x,z)],acting=actions,contact='terrain',heading=0.,**extra)


def native_data():
    p,prior,worlds,t,words=data()
    cast=convert(prior)
    p.update(captions='burn',caption_style='karaoke_3')
    shots=t['shots']
    base={s['id']:s for s in shots}
    base['jawab']['name']='Rana berbicara; perhatikan kelopak, iris dan artikulasi bibir.'
    base['jawab']['captions']=[cap(.16,1.17,'Udah sampai.',speaker='Rana')]
    # The face selection stays anchored to a real object plane if a production
    # chooses DOF. This study deliberately verifies V3 and P24 together.
    base['jawab']['focus_depth']=dict(profile='close',target=dict(kind='actor',id='rana'),
                                    range_m=.68,intensity=.63,quality='preview')
    stage=deepcopy(worlds[-1]);stage['id']='angin_di_kebun'
    stage['objects']=[dict(id='pohon_angin',kind='tree',at=[-1.8,8.8],height=4.6,seed=35,stems=2,spread=3.1),
        dict(id='sisi_bambu',kind='bamboo',at=[1.5,8.1],height=4.2,stems=5,spread=1.6,seed=309)]
    stage['atmosphere']=dict(mist=.04,moon_strength=0.)
    stage['weather']=dict(profile='wind',direction=76.,strength=.96,seed=307)
    stage['earth_material']=dict(color='#8e7e63',contrast=.12)
    worlds.append(stage)
    # Reuse the documented locomotion demo paths and room support staging.
    # Only the two additional proof shots are newly staged here.
    turnaround=dict(id='hadapi_angin',world=stage['id'],type='medium',
      name='Ika menengok lalu memutar badan di bawah angin, bukan berputar di layar.',
      beat='Rambut panjang tertahan dekat kulit kepala dan mengejar putaran; helaian depan dan belakang tidak bergerak serempak.',
      duration=2.25,camera=[orbit(0.,0,5.8,1.45,-9.5,distance=2.42,lens=.78,aim=1.10)],
      actors=[initial('ika',0.,5.8,[dict(t=0.,act='idle',face='front'),
          dict(t=.36,act='turn',face='front',turn_to=-143.,turn_seconds=1.27),dict(t=1.74,act='idle',face='front')],
          expression_keys=[dict(t=0,mood='neutral'),dict(t=.30,mood='concerned',strength=.48,gaze=.21),
                           dict(t=2.21,mood='neutral',strength=.35)])],
      continuity_reason='This is the independent turn/wind study, not a geographic continuation of the conversation.')
    calm=dict(id='jeda_ika',world=stage['id'],type='medium',
      name='Ika menatap dari dekat; ombak rambut merespons hembusan yang sama dengan pohon.',
      beat='Kamera stabil; bidang muka tetap tajam, ujung gelombang rambut bergeser pelan.',
      duration=1.42,camera=[orbit(0.,0,5.8,1.56,22.,distance=1.70,lens=.94,aim=1.44)],
      actors=[initial('ika',0.,5.8,[dict(t=0.,act='idle',face='front')],
         expression_keys=[dict(t=0,mood='focused',strength=.20,gaze=.27),
                          dict(t=1.38,mood='relieved',strength=.37,gaze=-.22)])],
      continuity_reason='Separate a fixed chest-up wind and facial sample from the body turn.')
    shots.extend((turnaround,calm))
    return p,cast,worlds,t,words


def author(ep):
    if not model.untouched_story(ep):raise ValueError('Use a freshly initialized local episode.')
    for k,v in zip(('project','cast','worlds','treatment','dialogue'),native_data()):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# V3 · Jalan Sore\n\nRana lewat gang dengan keranjang, lalu menyapa. Ika melihat perubahan angin. Seri uji mencakup langkah, lari, putaran, pose beralas, dan detail muka. Tidak ada rekaman suara; dialog adalah naskah dan viseme terarah.\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--episode',required=True)
    args=parser.parse_args()
    author(model.episode(args.episode))
