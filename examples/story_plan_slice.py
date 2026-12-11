"""One selected picture slice from Kain Biru. Local still study, no audio."""
import argparse
from .demo import cam,behaviour,person,pos
from .screenplay_stories import cast
from kampung.model import episode,untouched_story,write
from kampung.story_plan import run
from kampung.style import ROOT,json_read

CASE=ROOT/'examples'/'story_plan'/'kain-biru'


def author(ep):
    if not untouched_story(ep):raise ValueError('Use a fresh episode for this authored picture slice')
    option=run(ep,str(CASE.with_suffix('.md')),str(CASE.with_suffix('.notes.json')))['scenes'][0]
    positions={
        'jalan':[-.04,5.45],
        'dengar':[.02,7.03],
    }
    i=cast('ika','Ika','#70808a','tie',1.62)
    place='pematang_ika'
    w=dict(id=place,extent=36,wind=.16,
      earth_material=dict(color='#8b785c',damp=.34,contrast=.36),
      atmosphere=dict(mist=.22,moon_strength=.10),
      fields=[
        dict(id='barat_dekat',bounds=[[-11,.15],[-.94,10.84]],spacing=[.46,.46],plant_height=.38,seed=37),
        dict(id='timur_dekat',bounds=[[.94,.65],[10.8,12.64]],spacing=[.56,.52],plant_height=.34,seed=17),
        dict(id='barat_lanjut',bounds=[[-12,11.37],[-.86,25.7]],spacing=[.59,.45],plant_height=.31,seed=146),
        dict(id='timur_lanjut',bounds=[[1.30,13.16],[12.45,26.3]],spacing=[.63,.56],plant_height=.39,seed=217),
      ],
      paths=[dict(id='jalur',points=[[-.24,-2],[-.10,3.52],[.03,8.17],[.19,12.75],[.38,17.21],[.65,29.0]],
                  width=1.24,rise=.078)],
      objects=[
        dict(id='bambu_tepi',kind='bamboo',at=[4.74,12.53],height=5.83,spread=3.04,stems=6,seed=90),
        dict(id='bambu_jauh',kind='bamboo',at=[-4.87,21.6],height=6.85,spread=3.6,stems=7,seed=25),
        dict(id='tiang_kain',kind='authored',at=[.76,9.08],parts=[
            dict(id='tiang',kind='box',color='#65553d',points=[[-.056,.008,-.055],[.056,1.057,.041]]),
            dict(id='lumpur',kind='box',color='#514133',points=[[-.058,.10,-.058],[.059,.22,.042]]),
            dict(id='kain',kind='polygon',color='#557b8d',
              points=[[-.075,.94,-.074],[.102,.946,-.073],[.098,.855,-.083],
                      [.061,.675,-.104],[-.021,.712,-.099],[-.019,.860,-.082]])
        ]),
      ])
    a=person('ika',[pos(0,*positions['jalan']),pos(2.0,*positions['dengar'],'smooth')],
             behaviour(0,'walk','rear'));a.update(contact='terrain',heading=3.)
    b=person('ika',[pos(0,*positions['dengar'])],behaviour(0,'idle','rear'),
             dict(t=.46,act='look',face='rear',glance=17.));b.update(contact='terrain',heading=3.)
    cameras={
        'jalan':[cam(0.,[-.62,2.58,.71],[.16,1.04,10.80],.415,.451)],
        'dengar':[cam(0.,[-1.37,1.69,8.31],[.10,1.33,7.19],.451,.48)],
        'kain':[cam(0.,[.20,1.06,7.94],[.76,.77,9.05],.49,.355)]
    }
    actors={'jalan':[a],'dengar':[b],'kain':[]}
    shots=[]
    for row in option['beats']:
        k=row['id'];candidate=row['picture']
        shots.append(dict(id=k,world=place,name={'jalan':'Pematang','dengar':'Ika menoleh','kain':'Kain di tiang'}[k],
                     beat=row['direction'],type=candidate['shot_type'],duration=2.0,
                     camera=cameras[k],actors=actors[k],coverage=candidate['coverage_example']))
    starter=json_read(ep/'project.json')
    if starter.get('script_gate'):raise ValueError('This silent still study is not a substitute for a managed screenplay; use init --renderer threejs without --living for the sample only')
    write(ep/'project.json',{**starter,'renderer':'threejs','palette':option['lighting']['palette'],'captions':'off','fps':24})
    write(ep/'cast.json',[i]);write(ep/'worlds.json',[w]);write(ep/'treatment.json',dict(shots=shots,audio=[]))
    (ep/'story.md').write_bytes(CASE.with_suffix('.md').read_bytes())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))
