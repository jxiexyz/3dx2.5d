"""An original single POV walk: dirt, roots, and an unexpected trail marker."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from kampung.world import World
from .bentang_alam import area,cover,rock,tree,ridge
from .continuity_rehearsal import box,prop
from .demo import cam,pos,person,behaviour
from .pov_story import setup
from .three_take_story import mark


def fixture():
    cast,_,_=setup()
    lead=deepcopy(cast[0])
    trail=dict(id='jalan_sadap',width=1.36,rise=.022,worn=True,color='#927859',
      points=[[-.40,-2.1],[-.22,1.16],[.01,4.1],[.35,6.5],[.36,9.2],[-.20,12.40],[-1.28,16.6],[-4.07,20.3]],
      endings=dict(end=dict(kind='continue',via=[[-9.03,23.2],[-13.5,24.1]],
                            why='The tapping route continues uphill out of the playable torch range.')))
    grid=dict(x=[-17.0,-8.5,-4.,0.,4.,8.4,17.0],z=[-3.5,0.,4.,7.5,10.8,14.5,19.8,27.],
      heights=[[round((.13+.10*i+.028*i*i/5)+.007*abs(j-3)**2+(.07 if j==0 else 0.),3)
                for j in range(7)] for i in range(8)],max_grade=.59,color='#6b5c4c')
    tree0=tree('rasamala_tua',-1.90,7.22,7.10,3.60,seed=521)
    tree0['old_growth']=dict(diameter=.91,root_reach=1.04,branch_scale=1.,crown='sparse',bark='#775945')
    tree0['leaf_color']='#59634d'
    roots=[
      tree('pohon_depan',2.48,4.59,6.44,3.5,'bamboo',138),
      tree('pohon_seberang',2.88,8.25,6.7,3.61,'tree',204),
      tree('bambu_rimbun',-3.17,10.15,7.64,3.68,'bamboo',221),
      tree('teras_sadap',3.78,13.32,8.0,4.61,'tree',114),
      tree('pohon_jauh',-1.89,15.1,6.18,4.33,'tree',164),
      tree('pohon_balik',3.0,17.60,7.1,3.94,'bamboo',270),
      tree('pohon_dekat_kiri',-3.3,3.2,6.3,4.3,'tree',260),
      tree('pohon_sayap',-6.45,7.81,6.3,4.2,'bamboo',204),
    ]
    clue=prop('patok_terbalik',[1.18,10.67],[
        box('pancang','#574638',[-.071,0,-.057],[.077,1.37,.059]),
        box('papan','#655044',[-.229,.83,-.092],[.212,1.17,-.041]),
        dict(id='tanda',kind='polygon',color='#a66048',points=[
            [-.169,.985,-.101],[.018,.993,-.101],[.035,1.095,-.101],[.168,.994,-.101],
            [.036,.894,-.101],[.022,.961,-.101],[-.168,.945,-.101]]),
    ])
    w=dict(id='jalan_rasamala',extent=34.,wind=.08,paths=[trail],landform=dict(terrain=grid),
           ground_cover={**cover(318,[area(-7,.8,-.44,14.9),area(.50,.2,6.4,18.5)],.69,1.27),
             'grass':dict(height=.13,lean=.67,color='#5e6b4e')},
           earth_material=dict(color='#796353',contrast=.44,damp=.40,scale=1.26,seed=418),
           atmosphere=dict(mist=.25,moon_strength=.27,moon_yaw=17),
           setting=dict(context='forest',landmark='rasamala_tua',cues=[trail['id'],'patok_terbalik'],route=[trail['id']],
                   ridges=[ridge('bukit_jauh',26,[6.,7.4,8.2,9.3,13.,14.,12.,9.9,9.,7.8,6.2],'#505866')]),
           objects=[tree0,*roots,rock('batu_akar',-1.48,6.19,.55,.86,.29,198,'#6c665b'),
                    rock('batu_kanan',1.33,5.99,.66,.58,.19,19,'#6b6158'),
                    rock('kerikil_jejak',-.79,4.74,.34,.47,.18,44,'#756a5c'),
                    rock('pelapis_jejak',.89,5.14,.30,.43,.18,91,'#756750'),clue],
           handheld=[dict(id='senter_sadap',kind='flashlight',color='#394843')])
    world=World(w)
    def on(x,z,h=.0):return [x,world.path_support((x,z),continuous=True)+h,z]
    path=[pos(0.,-.12,2.12),pos(1.38,-.04,3.56),pos(3.37,.22,5.55),pos(5.40,.37,7.52),pos(6.05,.37,7.92)]
    a=person(lead['id'],path,behaviour(0.,'walk','rear'),behaviour(6.13,'idle','rear'))
    a.update(contact='terrain',heading=0.,step_m=.35)
    # The beam starts on more than a metre of trail, then probes the root and
    # the side of the tree before the motion settles on the painted sign.
    rays=[dict(t=0.,look=on(.12,5.08,.01)),
          dict(t=1.28,look=on(-.06,5.98,.05)),
          dict(t=2.64,look=on(-1.31,7.18,.37)),
          dict(t=3.76,look=on(-1.67,7.80,1.18)),
          dict(t=5.12,look=on(.18,10.51,.66)),
          dict(t=6.08,look=on(1.18,10.56,1.00))]
    seed=[-.12,1.92,2.12]
    s=dict(id='menyusuri_jalur',name='Senter di Jalan Rasamala',world=w['id'],type='wide',
      duration=8.0,actors=[a],
      camera=[cam(0.,seed,on(.17,6.83,.90),.47,.465),
              cam(1.65,seed,on(.12,8.3,.83),.47,.465),
              cam(3.21,seed,on(-1.20,8.67,1.17),.47,.46),
              cam(4.60,seed,on(.22,10.83,1.24),.47,.46),
              cam(6.13,seed,on(1.18,10.60,1.00),.53,.44),
              cam(7.50,seed,on(1.18,10.60,1.00),.53,.44)],
      take=dict(stages=[
             mark('track','Follow the worn uphill path, with readable night background beyond the cone.'),
             mark('track','Keep our footing readable while the flashlight starts to leave the dirt trail.'),
             mark('track','Let the viewer see the large roots and bark before turning back toward the path.'),
             mark('hold','Finish following the trunk and look ahead without waking the whole forest.'),
             mark('redirect','Settle on the small wooden marker and its odd arrow without cutting to a creature.',
                  target=dict(kind='prop',id='patok_terbalik',part='papan'),cue=dict(kind='beat',at=4.60)),
             mark('hold','The walker has stopped; keep the direction and the sign readable without artificial drift.',
                  target=dict(kind='prop',id='patok_terbalik',part='papan'))
      ]),
      pov=dict(observer=lead['id'],intent='Walk the tapping trail in one stable eye view: investigate old roots with the handheld cone; finish on the wrong-way trail marker.',
               walk=dict(wrist_sway=.43),
               hands=[dict(side='right',item='senter_sadap',screen=[.655,.665],distance=.50,
                  beam_walk=dict(strength=.80,range=8.15,half_angle=15.8,keys=rays))]),
      beat='Tanah lembap dan akar berada di jalur yang ia lalui. Papan kecil terbaca setelah cahaya tiba, tanpa hantu yang muncul mendadak.')
    return [lead], w, dict(shots=[s],audio=[])


def author(ep):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,'palette':'rimba_night','captions':'off'}
    c,w,t=fixture()
    for label,value in [('project',p),('cast',c),('worlds',[w]),('treatment',t)]:
        write(ep/(label+'.json'),value)
    (ep/'story.md').write_text('# Senter di Jalan Rasamala\n\nRaka menyorot tanah yang masih lembap dan akar di pinggir jalan. Di tanjakan berikutnya, foto arah yang ia ingat tidak sesuai dengan papan yang ia temukan. Ia berhenti sebelum memilih arah.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    q=cmd.parse_args()
    author(episode(q.episode))
