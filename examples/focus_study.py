"""Two original lens studies, generated into fresh isolated episodes; no VO."""
import argparse
from .demo import cam,person,behaviour,pos,cap
from .character_studio import data as organic
from .dialogue_story import dialect
from . import ghost_library_story
from .timber_story import tree
from kampung import model
from kampung.style import ROOT,json_read


def actor(who,x,z,yaw):
    a=person(who,[pos(0,x,z)],behaviour(0,'idle','front'))
    a.update(heading=yaw,contact='terrain')
    return a


def sight(kind,who,**extra):return dict(kind=kind,id=who,**extra)


def joint(x,y,z):
    return dict(kind='marker',point=[x,y,z])


def box(id,color,at,w,h,d):
    x,y,z=at
    return dict(id=id,kind='box',color=color,points=[[x-w/2,y-h/2,z-d/2],[x+w/2,y+h/2,z+d/2]])


def stage():
    # A working path with a small painted trail marker and the carved double
    # notch Rana is looking for. No focus demo graphics are drawn into the scene.
    objects=[
        dict(id='far_home',kind='house',at=[2.8,13.9],dimensions=[3.8,2.8,2.3],
             wall='#977358',roof='#684b4a'),
        dict(id='far_fence',kind='authored',at=[-3.4,12.6],parts=[
             box('rail','#775c50',(0,.75,0),2.82,.14,.10),
             *[box('post_'+str(j),'#564942',(x,.56,-.03),.09,1.12,.16) for j,x in enumerate((-1.2,-.48,.22,.97))]]),
        dict(id='left_post',kind='authored',at=[-.51,4.12],parts=[
             box('wood','#6b4d40',(0,1.34,0),.115,2.68,.125),
             box('lip','#9c684f',(0,1.74,-.09),.13,.12,.06)]),
        dict(id='trail_marker',kind='authored',at=[.48,7.93],parts=[
             box('stem','#584c3f',(0,.59,.030),.105,1.18,.094),
             box('sign','#937055',(.00,1.18,.017),.325,.247,.053),
             box('notch_a','#b9a989',(-.053,1.218,-.018),.049,.106,.018),
             box('notch_b','#c7b596',(.041,1.239,-.018),.035,.061,.018),
             box('shade','#634338',(0,1.319,.01),.368,.046,.081)]),
        dict(id='lamp',kind='practical',at=[1.44,8.70],height=1.25,radius=1.60,intensity=.67),
        tree('jambu',-2.44,8.85,4.6,2.8,27),
        tree('bambu_tua',2.77,9.20,5.3,2.9,971,'bamboo'),
        tree('pohon_jauh',-5.86,18.40,6.6,4.5,89),
        tree('jauh',5.2,17.70,5.4,3.9,301)]
    p=dict(kind='prop',id='trail_marker',part='sign')
    world=dict(id='jalan_pelita',extent=35.,wind=.08,objects=objects,
        earth_material=dict(color='#896c54',contrast=.22,scale=1.11,damp=.15),
        atmosphere=dict(mist=.12,moon_strength=0.),
        paths=[dict(id='gang',points=[[-.45,.4],[-.25,6.0],[.10,10.2],[.65,13.5],[.3,19.]],width=1.18,rise=.012,color='#8d735d')])
    stock=organic()[1]
    cast=[s for s in stock if s['id'] in ('rana','ika')]
    specs=[]
    def shot(id,d,type,keys,actors,beat,optics):
        s=dict(id=id,name=beat,world=world['id'],duration=d,type=type,camera=keys,
               actors=actors,beat=beat,focus_depth=optics)
        specs.append(s);return s
    shot('tempat',1.25,'establish',[cam(0.,[.22,2.43,.86],[.04,1.02,7.0],.53,.46,'smooth')],[],
         'Jalan kecil di antara jambu dan rumpun bambu.',dict(profile='establishing',target=dict(kind='distance',metres=8.3)))
    a=actor('rana',-.22,5.28,0.)
    a.pop('heading')
    a['path']+=[pos(1.87,-.11,6.27,'smooth')]
    a['acting'][0]['act']='walk'
    a['step_m']=.37
    s=shot('jalan',1.87,'medium',[cam(0.,[.36,1.52,2.90],[-.11,1.22,5.47],.73,.46),
          cam(1.87,[.68,1.57,3.55],[-.13,1.25,6.29],.70,.46,'smooth')],[a],
          'Rana menyusuri jalan. Tiang lewat di depan; kamera mengikuti langkah.',
         dict(profile='medium',auto='story',target=sight('actor','rana'),
              aperture=2.3,range_m=.66,max_radius_px=23,quality='preview'))
    s['focus']='rana'
    a=actor('rana',-.42,5.98,108.)
    b=actor('ika',.62,7.25,-138.)
    a['acting']+=[behaviour(1.33,'look','front','ika')]
    b['acting']+=[behaviour(2.60,'look','front','trail_marker')]
    d=shot('dua_orang',3.19,'medium',[cam(0.,[-.13,1.63,3.45],[.0,1.43,6.74],.73,.47),
          cam(3.19,[-.07,1.64,3.63],[.0,1.43,6.77],.75,.47,'smooth')],[a,b],
          'Rana menyebut tanda; tunggu sebelum Ika mengoreksi.',
          dict(profile='dialogue',auto='dialogue',target=sight('actor','rana'),
               aperture=2.,range_m=.37,max_radius_px=25,quality='preview'))
    d['captions']=[cap(.18,1.24,'Itu satu gores?',speaker='Rana'),cap(1.74,2.89,'Dua. Coba lihat lagi.',speaker='Ika')]
    shot('ukiran',1.22,'insert',[cam(0.,[.36,1.41,6.60],[.48,1.20,7.93],1.0,.47)],
          [],'Tanda dua gores di papan, di kedalaman yang nyata.',
          dict(profile='close',target=p,aperture=2.2,range_m=.26,max_radius_px=25))
    words=dict(schema_version=1,lines=[
        dialect('tanya','dua_orang','rana','Itu satu gores?',.18,1.24,
                [(0.,'closed'),(.12,'wide'),(.38,'open'),(.60,'round'),(.86,'rest')]),
        dialect('jawab','dua_orang','ika','Dua. Coba lihat lagi.',1.74,2.89,
                [(0.,'closed'),(.11,'round'),(.38,'rest'),(.62,'wide'),(.89,'open'),(1.08,'rest')])])
    return cast,world,dict(shots=specs,audio=[]),words


def author(ep,horror=False):
    if horror:
        ghost_library_story.author(ep)
        f=ep/'treatment.json';t=json_read(f);s=t['shots'][2]
        dani=actor('dani',-.46,8.42,18.)
        s['actors'].append(dani)
        s['camera']=[cam(0.,[-.86,1.57,6.72],[.14,1.53,9.84],.88,.47)]
        s['focus_depth']=dict(profile='horror',target=sight('actor','dani'),
            aperture=1.8,range_m=.34,intensity=1,max_radius_px=25,quality='preview',racks=[
            dict(cue=dict(kind='beat',at=.84),duration=.71,ease='smooth',target=sight('actor','simpul'))])
        s['beat']='Tatapan bergeser dari Dani yang berhenti ke kepala yang sudah sempat tampak, lalu fokus tetap tertahan ketika ruang kembali kosong.'
        model.write(f,t)
        return
    if not model.untouched_story(ep):raise ValueError('use a fresh initialized episode')
    c,w,t,words=stage()
    p=json_read(ROOT/'configs/campaign.json')
    p.update(renderer='threejs',palette='late_dusk',fps=24,captions='burn',caption_style='karaoke_3')
    for name,value in [('project',p),('cast',c),('worlds',[w]),('treatment',t),('dialogue',words)]:
        model.write(ep/(name+'.json'),value)
    (ep/'story.md').write_text('# Dua Gores di Jalan Pulang\n\nRana kira penanda di jalan pulang hanya digores sekali. Ika tahu ada dua gores. Tunggu tatapan mereka dan baca tanda di papan. Dialog dan gerak mulut memakai cue manual; gambar senyap.\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',required=True)
    parser.add_argument('--horror',action='store_true')
    args=parser.parse_args();author(model.episode(args.episode),args.horror)
