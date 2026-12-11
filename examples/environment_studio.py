"""Two original Hybrid environments, with matched angles and no generated sound."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .bentang_alam import ridge, rock
from .demo import cam,behaviour,person,pos
from .screenplay_stories import cast
from .three_hamlet_story import house
from .three_production_places import rect

FPS=24


def grow(id,x,z,rx,rz,kind,count,height,seed):
    return dict(id=id,at=[x,z],radii=[rx,rz],count=count,species=kind,height=height,seed=seed)


def road(id,points,width=1.20):
    return dict(id=id,points=points,width=width,rise=.025,worn=True,color='#916e4d')


def fence(id,x,z,yaw=0.,length=1.42):
    def box(key,color,a,b):return dict(id=key,kind='box',color=color,points=[a,b])
    parts=[
        *[box(f'kaki_{i}','#755b3e',[a-.036,-.14,-.043],[a+.034,.98-(i%2)*.10,.046])
          for i,a in enumerate((-length*.45,length*.41))],
        *[box(f'bambu_{j}','#a28a57',[-length*.50,y,-.063],[length*.5,y+.063,.052])
          for j,y in enumerate((.30,.59,.81))],
        *[box(f'ikat_{i}','#715735',[a-.027,.80,-.066],[a+.026,.91,.063])
          for i,a in enumerate((-.44,.38))]
    ]
    return dict(id=id,at=[x,z],kind='authored',yaw=yaw,parts=parts)


def paddy():
    water=dict(id='solokan',mode='river',origin=[0,20.2],heading=87.,level=.14,flow=.46,ripple=.41,
        reflection=.26,seed=175,color='#648077',
        sections=[dict(along=x,center=c,width=w) for x,c,w in
                  ((-15,-.48,1.45),(-8,-.23,1.30),(-2,.18,1.41),(3,.72,1.52),(9,.47,1.82),(16,.22,1.76))])
    def plot(id,points,level,tone,seed,spacing=.59,heading=6.):
        return dict(id=id,outline=points,level=level,color=tone,seed=seed,spacing=spacing,heading=heading,height=.35)
    w=dict(id='lengkung_sawah',extent=56,wind=.34,
      earth_material=dict(color='#a28760',damp=.22,contrast=.34),
      atmosphere=dict(mist=.19,moon_strength=0.),
      landform=dict(water=water),
      environment=dict(seed=1772,
        sculpt=dict(bounds=[[-18,-4.],[19,29.]],level=.42,spacing=.65,channel_depth=.13,channel_bank=3.65,slope=[.005,.011],relief=.105,max_grade=.70,
          forms=[dict(at=[-7.2,26.7],radii=[8.5,6.1],rise=.72),
                 dict(at=[12.4,26.7],radii=[6.8,6.3],rise=.76),
                 dict(at=[-.84,10.6],radii=[5.,11.3],rise=.11)]),
        paddies=[
          plot('petak_kiri',[[-11.9,1.29],[-3.08,1.78],[-2.13,4.82],[-2.29,11.24],[-11.05,11.84],[-12.25,6.40]],.32,'#718778',313,.54),
          plot('petak_kanan',[[2.43,2.62],[10.9,3.28],[11.2,10.83],[9.95,14.0],[4.13,14.31],[2.10,10.87]],.36,'#638179',137,.56,-9.),
          plot('petak_ujung',[[-10.68,13.92],[-4.30,13.69],[-1.81,15.51],[-3.34,17.87],[-10.06,17.40]],.39,'#6c857d',511,.60,15.)],
        groves=[
          grow('pisang_muka',-1.93,1.89,.76,1.2,'banana',1,[2.43,3.08],40),
          grow('bambu_batas',11.98,15.9,3.2,2.8,'bamboo',5,[3.8,6.3],67),
          grow('pohon_seberang',-6.7,25.1,5.1,2.43,'broadleaf',7,[3.8,6.9],35),
          grow('rumpun_ujung',10.8,25.1,4.9,2.48,'broadleaf',6,[4.4,8.1],86),
        ],
        look=dict(yaw=-45.,elevation=32.,key=1.28,fill=1.44,warmth=.51,shadows=True,shadow_center=[.0,7.5],shadow_size=28.,
            fog=[8.8,59.],drift=.23,contact=.32,material=.34,horizon='authored')),
      objects=[
        fence('batas_petak',-2.03,2.25,-36.,1.40),
        rock('batu_bund',1.3,4.92,.53,.43,.24,98,'#7b7c65'),
        rock('batu_solokan',2.2,18.0,.66,.53,.35,31,'#727765')
      ],
      paths=[road('pematang',[[-.45,-2.50],[-.22,.25],[.16,3.55],[.20,6.40],[-.06,9.20],
                                [.31,11.85],[1.25,14.65],[3.05,16.45],[5.26,17.41]],1.28)],
      setting=dict(context='river',landmark='solokan',route=['pematang'],cues=['batas_petak','batu_bund'],
        ridges=[ridge('jauh',68,[6,8.2,10.4,10.8,15.0,16.5,14.,7.5,8.3,9.,5.4],'#788885'),
                ridge('tepi_jauh',45,[4,5.8,8.0,6.6,8.7,8.4,6.8,4.7,7.2,6.5,5.0],'#6a876f')]),
      ground_cover=dict(context='home_yard',seed=10,grass=dict(color='#758356',height=.155,clumps=[
        dict(at=[1.22,1.44],radius=.47),dict(at=[-.92,5.47],radius=.20,height=.12),
        dict(at=[1.29,6.07],radius=.25),dict(at=[-1.18,8.0],radius=.37)])))
    return w


def hamlet():
    homes=[
        house('kepala_gang',[3.47,7.55],[3.74,3.27,2.41],-13.,'#b39e78','#795845','gable',.80),
        house('rumah_tengah',[-4.57,11.43],[3.33,2.74,2.4],19.,'#a8a88a','#72685d','hip',.52),
        house('rumah_yang_tinggi',[5.31,15.82],[3.32,3.18,2.31],-22.,'#aa8b71','#685f57','shed',.55),
        house('rumah_balik',[-4.84,18.03],[2.99,2.70,2.21],6.,'#a4a795','#6b6459','gable',.48),
        house('rumah_lorong_selatan',[-5.28,-.84],[3.60,2.97,2.31],-6.,'#9f8872','#745849','hip',.48),
        house('rumah_depan_kebun',[3.62,1.72],[3.01,2.85,2.18],16.,'#ada381','#6a5950','shed',.45),
        house('rumah_puncak',[-1.86,23.84],[2.93,2.88,2.31],-18.,'#b89f7a','#886c4f','hip',.42),
    ]
    w=dict(id='dusun_lereng',extent=65,wind=.25, atmosphere=dict(mist=.17),
      earth_material=dict(color='#a3845e',damp=.09,contrast=.33),
      environment=dict(seed=5512,
        sculpt=dict(bounds=[[-16,-7.],[21,31.]],level=.11,spacing=.75,slope=[.007,.026],relief=.15,max_grade=.56,
          forms=[dict(at=[4.1,6.9],radii=[7.5,7.64],rise=.40),
                 dict(at=[-7.1,13.6],radii=[6.79,9.61],rise=.77),
                 dict(at=[10.6,20.],radii=[9.1,10.3],rise=.86),
                 dict(at=[-1.15,23.6],radii=[6.4,8.0],rise=.53)]),
        groves=[
          grow('pisang_pagar',6.03,4.03,2.01,2.13,'banana',3,[2.9,4.15],174),
          grow('bambu_tebing',-7.29,7.02,2.81,4.20,'bamboo',6,[4.96,7.1],321),
          grow('pohon_halaman',-8.57,.78,2.74,2.2,'broadleaf',3,[4.52,6.77],46),
          grow('pepohonan_belakang',9.70,22.51,4.89,5.61,'broadleaf',12,[5.2,8.3],369)],
        look=dict(yaw=-58.,elevation=34.,key=1.18,fill=1.42,warmth=.68,shadows=True,shadow_center=[.0,8.1],shadow_size=27.8,
            fog=[9.0,54.],drift=.20,material=.28,contact=.40,horizon='authored')),
      paths=[road('gang',[[-2.69,-5.],[-.30,.7],[.05,4.07],[-.05,6.49],[-.63,9.23],[-.52,12.59],
                         [.43,16.37],[1.23,20.47],[1.91,25.69]],1.67)],
      objects=[*homes,fence('pagar_kebun',-2.23,4.75,-74,1.58),fence('pagar_teras',2.39,4.62,23,1.49),
               rock('batu_teras',-1.64,4.95,.52,.39,.28,56,'#877460')],
      setting=dict(context='village',landmark='kepala_gang',route=['gang'],cues=['rumah_tengah','rumah_yang_tinggi'],
         settlement=dict(intent='hamlet',homes=[a['id'] for a in homes],
            why='The same bend connects modest staggered households on both sides of a shared worn lane.'),
         ridges=[ridge('bukit_tua',77,[8.4,12.,18.,20.,22.,17.,11.,9.,14.,10.,8.],'#78867c'),
                 ridge('pohon_bukit',54,[4.5,5.1,8.0,8.42,10.1,9.33,7.69,5.6,7.69,6.4,4.0],'#6d836d'),
                 ridge('bukit_balik',-49,[5.8,7.2,9.1,7.1,7.,6.9,9.3,10.,10.1,8.2,6.5],'#6f867b')]),
      ground_cover=dict(context='home_yard',seed=75,regions=[rect(-6.,1.69,-2.78,4.04),rect(1.66,8.7,4.91,12.5)],
        grass=dict(height=.19,color='#72834f',clumps=[
          dict(at=[-1.57,1.04],radius=.28),
          dict(at=[-1.71,3.11],radius=.50),dict(at=[-2.14,7.11],radius=.37)])))
    return w


def data(mode='enhanced'):
    stages=[paddy(),hamlet()]
    people=[cast('ika','Ika','#6e8990','tie',1.61),cast('rana','Rana','#977960','short_wave',1.69,'square')]
    def walk(id,d,start,end):
        c=person(id,[pos(0,*start),pos(d,*end)],behaviour(0.,'walk','rear'))
        c.update(contact='terrain',step_m=.36)
        return c
    def shot(id,w,name,typ,d,cam0,cam1=None,actor=None,watch=None):
        cfg=dict(id=id,world=w['id'],name=name,beat=name,type=typ,duration=d,camera=[cam0]+([cam1] if cam1 else []),actors=[actor] if actor else [])
        if watch:cfg['focus']=watch
        return cfg
    s1=shot('sawah',stages[0],'Pematang berlekuk dan petak bertingkat','establish',2.,
            cam(0.,[-.66,3.08,-.19],[.12,1.22,7.41],.435,.438),
            cam(2.,[-.25,3.03,.72],[.06,1.24,7.78],.44,.435,'smooth'),
            walk('ika',2.,(.16,3.88),(.17,5.38)))
    s2=shot('tepian',stages[0],'Daun, air petak, dan lereng bund dari rendah','medium',1.5,
            cam(0.,[1.79,1.73,4.34],[.03,1.48,6.17],.52,.47),
            cam(1.5,[1.92,1.76,4.60],[.05,1.47,6.70],.52,.47,'smooth'),
            walk('ika',1.5,(.17,5.38),(.16,6.47)),'ika')
    s3=shot('solokan',stages[0],'Aliran solokan di batas persawahan','insert',1.25,
            cam(0.,[-.68,1.60,17.64],[.92,.58,21.05],.56,.44))
    s4=shot('dusun',stages[1],'Jalan naik memperkenalkan tiga rumah berbeda','establish',2.,
            cam(0.,[-.51,2.76,.0],[.28,1.36,9.51],.39,.433),
            cam(2.,[-.12,2.73,.56],[.31,1.36,9.83],.398,.437,'smooth'),
            walk('rana',2.,(.03,4.16),(-.03,5.70)))
    s5=shot('balik_gang',stages[1],'Balik gang: rumah, pagar dan tapak yang sama','reverse',1.5,
            cam(0.,[.44,2.33,10.0],[-.14,1.34,6.01],.43,.45),
            cam(1.5,[.32,2.30,9.71],[-.24,1.39,6.23],.43,.45,'smooth'),
            walk('rana',1.5,(-.03,5.70),(-.15,6.78)),'rana')
    for w,shot0 in zip(stages,(s1,s4)):
        shot0['coverage']=dict(purpose='place',watch=dict(kind='world',id=w['id']),
                              reason='Orientation first: read the terrain, route and actual built depth on the track.')
    if mode=='unlit':
        # Identical geometry, camera, palettes, routes and rigs; comparison disables the new look.
        for w in stages:w['environment'].pop('look')
    return people,stages,dict(shots=[s1,s2,s3,s4,s5],audio=[])


def author(ep,mode):
    if not untouched_story(ep):raise ValueError('Use a fresh locally initialized episode')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':FPS,'captions':'off'}
    cast_,w,t=data(mode)
    for k,v in [('project',p),('cast',cast_),('worlds',w),('treatment',t)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Pematang dan Gang Lereng\n\nDua studi lingkungan. Ika mengikuti pematang dekat solokan; Rana berjalan di gang yang menanjak di antara rumah tetangga. Tidak ada dialog atau cerita jadi.\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',required=True)
    parser.add_argument('--mode',choices=('enhanced','unlit'),default='enhanced')
    a=parser.parse_args();author(episode(a.episode),a.mode)
