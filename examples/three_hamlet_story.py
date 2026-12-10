"""A small inhabited hamlet versus one deliberately isolated house."""
import argparse

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .three_old_tree_story import setup


def house(id,xy,dims,yaw,wall,roof,shape,porch=.62,lamp=0.):
    return dict(id=id,kind='neighbor_house',at=xy,dimensions=dims,yaw=yaw,wall=wall,roof=roof,
                neighbor=dict(roof_shape=shape,roof_rise=.76 if shape=='gable' else .60,
                              porch=porch,plinth=.17,side_window=shape!='shed',porch_light=lamp))


def village(group=True):
    people,worlds,_=setup(True)
    w=worlds[0];origin=w['id'];hero=w['setting']['landmark']
    next(o for o in w['objects'] if o['id']=='nangka_tua')['at']=[-3.17,4.20]
    houses=[
      house('rumah_sela',[-4.79,7.83],[3.02,2.83,2.14],12.,'#a8896a','#69656a','hip',.49,.32),
      house('rumah_ujung_gang',[4.60,14.58],[3.73,3.48,2.48],-10.,'#8b8e81','#5b615b','gable',.76),
      house('pondok_teras',[-3.89,15.20],[3.25,3.42,2.21],-6.,'#8d7b60','#6e665f','shed',.64),
      house('rumah_balik_kebun',[4.27,22.19],[3.66,3.39,2.35],14.,'#a18870','#5f635d','hip',.36,.24),
    ]
    w['paths'][0]['points'] += [[.27,14.05],[.65,19.8],[.81,23.8]]
    if group:w['objects']+=houses
    w['setting']['settlement']=dict(intent='hamlet' if group else 'isolated',
        homes=[hero]+[o['id'] for o in houses if group],
        why='The lane and gaps between roofs suggest several occupied homes without crowding the walking route.'
            if group else 'Compare a deliberately isolated single home with no obligation to show neighbors.')
    # The individual tree is not repeated at every house. Establish the lane
    # and carry Sita's walking direction and location through the reverse.
    def walk(t,z,v):
        a=person('sita',[pos(0,-.11,z),pos(t,-.11,v,'linear')],behaviour(0.,'walk','rear'))
        a.update(heading=0.,contact='terrain',step_m=.329)
        return a
    d=2.625
    s1=dict(id='atas_gang',world=origin,type='establish',name='Memperkenalkan dusun dari ujung gang',settlement_view=True,
       focus=hero,duration=d,actors=[walk(d,3.33,5.39)],
       camera=[cam(0.,[-.11,3.76,-.70],[.18,1.66,10.78],.375,.46),
               cam(d,[.23,3.68,-.19],[.41,1.70,11.03],.375,.46,'smooth')],
       beat='See the lane between different roofs and the space between each occupied home before approaching the tree.')
    d=2.7083333
    s2=dict(id='balik_gang',world=origin,type='reverse',name='Melihat balik gang yang sama',settlement_view=True,
       focus='sita',duration=d,actors=[walk(d,5.39,7.48)],
       camera=[cam(0.,[.25,3.40,18.05],[.36,1.71,8.06],.407,.465),
               cam(d,[.12,3.29,17.51],[.42,1.72,8.02],.406,.465,'smooth')],
       beat='From the opposite side, keep depth through the same gaps; Sita advances toward the camera on the same walk.')
    # No universal house count for the hypothetical close-ups that follow.
    return people,w,dict(shots=[s1,s2],audio=[])


def author(ep,group):
    if not untouched_story(ep):raise ValueError('use a fresh episode created by main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    cast,world,t=village(group)
    for k,v in [('project',p),('cast',cast),('worlds',[world]),('treatment',t)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Gang di Antara Rumah\n\nSita melewati pohon tua dan jalan bata. Atap yang berjeda, teras dan arah bangunan menandai rumah-rumah lain yang benar-benar berada di gang yang sama.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    cmd.add_argument('--isolated',action='store_true',help='Same world core/camera, intentionally only one home.')
    q=cmd.parse_args();author(episode(q.episode),not q.isolated)
