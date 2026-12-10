"""Three independently authored places, one metric ground grammar."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .bilik_story import CAST
from .demo import behaviour,cam,person,pos
from .continuity_rehearsal import box
from .ground_cover_story import rect
from .timber_story import tree,timber


def _walker(id,x,a,b,d):
    actor=person(id,[pos(0.,x,a,'linear'),pos(d,x,b,'linear')],behaviour(0.,'walk','rear'))
    actor.update(heading=0.,step_m=.34,contact='terrain')
    return actor


def fence():
    return dict(id='pagar_bambu',kind='authored',at=[-2.63,5.30],parts=[
        *[box(f'tiang_{n}','#7e6b4c',[-.047,0.,z-.038],[.047,.66,z+.038]) for n,z in enumerate((-.72,.37,1.53,2.64))],
        box('bilah_atas','#8c7654',[-.035,.41,-.79],[.035,.486,2.71]),
        box('bilah_bawah','#715d42',[-.033,.23,-.79],[.033,.293,2.71])])


def _front(id,x,z,w,h,body,accent):
    return dict(id=id,kind='authored',at=[x,z],parts=[
        box('dinding',body,[-.50,0,-w/2],[.73,h,w/2]),
        box('kaki',accent,[-.54,.009,-w/2],[-.50,.24,w/2]),
        box('lis',accent,[-.70,h-.27,-w/2-.04],[.73,h-.21,w/2+.04]),
        box('kaca','#474e50',[-.536,1.04,-w*.34],[-.50,2.7,w*.30]),
        box('bingkai','#b1a99b',[-.558,1.01,-w*.34],[-.536,1.063,w*.30]),
        box('sisi_kaca','#63625d',[-.558,1.05,-.04],[-.536,2.71,.027]),
        box('kanopi','#797872',[-1.07,2.71,-w*.40],[-.50,2.79,w*.37])])


def town(detail):
    route=dict(id='trotoar',points=[[0.,-.16],[0.,10.65]],width=1.67,rise=.077,color='#85827c')
    if detail:
        route['paving']=dict(lay='crosswise',brick=[.36,.181],joint=.012,relief=.010,color='#91918b',
                 kerb=dict(side='left',width=.213,unit_length=.79,color='#b2aaa0'))
    asphalt=dict(id='aspal',points=rect(-12.1,-2.5,-.836,19.5),height=.008,color='#555656',sealed=True)
    # A single street/footpath profile, not an automatic city architecture preset.
    city=dict(id='trotoar_kota',extent=39.,
        earth_material=dict(color='#716958',contrast=.13,damp=.52,scale=1.4),
        paths=[route],ground=[asphalt,
           dict(id='bahu_belakang',points=rect(2.32,-2.5,9.60,19.5),height=.011,color='#86847b',sealed=True),
           dict(id='marka_tepi',points=rect(-2.27,-1.3,-2.229,16.5),height=.012,color='#969289',sealed=True)],
        setting=dict(context='custom',landmark='trotoar',cues=['aspal','toko_timur']),
        objects=[_front('toko_timur',3.65,5.9,4.01,4.06,'#8f8275','#696863'),
                 _front('toko_ujung',3.96,10.7,4.75,4.73,'#787e7b','#86847c'),
                 _front('dinding_kedua',4.62,16.16,5.02,5.70,'#7c7772','#70706d'),
                 tree('kerai_kota',1.80,8.86,4.52,2.95,88),
                 dict(id='tiang_lampu',kind='authored',at=[-1.00,7.90],parts=[
                     box('batang','#64686b',[-.032,0.,-.029],[.032,3.75,.029]),
                     box('lengan','#686b6c',[-.52,3.722,-.036],[.04,3.79,.036]),
                     box('rumahan','#666c6f',[-.56,3.68,-.081],[-.20,3.79,.081])])])
    if detail:
        city['ground_cover']=dict(context='street_verge',seed=508,density=.72,patch_scale=.69,
            grass=dict(height=.105,color='#687048',lean=.54),
            regions=[rect(1.03,.4,2.28,10.27)],
            exclude=[rect(1.06,6.04,2.27,7.03)])
    d=2.33333333
    shot=dict(id='ambang_trotoar',world=city['id'],type='wide',name='Batas antara trotoar dan aspal',duration=d,
        actors=[_walker('sita',.063,4.60,6.25,d)],focus='sita',
        camera=[cam(0.,[-2.54,1.31,2.28],[.19,1.02,6.6],.56,.45),
                cam(d,[-2.23,1.37,2.68],[.20,1.02,7.35],.56,.45,'smooth')],
        beat='The concrete kerb reads as a height change on the asphalt, while a real planting strip stays behind the footpath.')
    return city,shot


def site_data(detail=True):
    # One working paved strip bordered by soil, not a brick floor over the world.
    yard='gang_kayu'
    front=timber('rumah_papan',[4.34,9.02],False,-10.)
    front['porch']=.71
    route=dict(id='jalur_bata',points=[[0.,-.35],[0.,6.8],[.48,10.15]],width=1.61,rise=.034,color='#987759')
    if detail:route['paving']=dict(lay='lengthwise',brick=[.248,.12],joint=.013,relief=.014,color='#ad785b',seed=73)
    ground=dict(contrast=.61,color='#a58056',damp=.16,scale=1.11,seed=91)
    home=dict(id=yard,extent=38,
        earth_material=ground,paths=[route],
        setting=dict(context='village',landmark='rumah_papan',cues=['jalur_bata','nangka','pagar_bambu'],ridges=[
          dict(id='bukit_gang',color='#606862',crest=[[-13.,.3,21.],[-6.,2.05,21.],
                 [0.,2.74,22.],[4.25,2.24,23.],[11.,1.32,22.],[16.,.5,23.]])]),
        objects=[front,fence(),tree('nangka',-4.22,8.25,6.95,4.05,46),
                 tree('bambu',-4.92,10.88,7.3,3.8,38,'bamboo'),
                 tree('sukun',5.55,12.28,7.45,4.6,71),tree('rindang',-6.19,3.71,7.,4.6,28),
                 tree('rimbun',7.44,10.13,7.9,4.5,57)])
    if detail:
        home['ground_cover']=dict(context='home_yard',seed=91,density=.76,patch_scale=.79,
            grass=dict(color='#646f43',height=.206,lean=.68),
            regions=[rect(1.11,-.45,3.80,9.7),rect(-3.57,3.40,-1.10,8.94),rect(-3.84,10.08,3.0,12.46)],
            exclude=[rect(2.63,4.24,4.5,8.06),rect(-3.40,3.42,-2.20,4.20)])
    d=2.50
    one=dict(id='bata_dari_gang',world=yard,type='wide',name='Jalur ke rumah papan',duration=d,
        actors=[_walker('sita',-.11,3.84,5.72,d)],focus='sita',
        camera=[cam(0.,[-1.64,1.17,1.72],[.36,.71,6.37],.50,.44),
                cam(d,[-1.52,1.20,2.25],[.53,.76,7.10],.50,.44,'smooth')],
        beat='From near the soil the pavers lead the eye. Sita walks past the worn verge.')
    d=1.75
    two=dict(id='bata_sisi_seberang',world=yard,type='medium',name='Sambungan bata dari samping',duration=d,
        actors=[_walker('sita',-.11,5.72,7.03,d)],focus='sita',
        camera=[cam(0.,[2.63,1.62,5.92],[-.31,.81,6.63],.55,.47),
                cam(d,[2.38,1.68,6.28],[-.35,.83,7.12],.55,.47,'smooth')],
        beat='Same path from its other edge; Sita has kept walking and leaves a bare used strip.')

    slope='tanjakan_hutan'
    xs=[-17.,-9.,-4.,0.,5.,10.,17.]
    zs=[-4.,.4,4.,7.,10.5,15.,22.,33.]
    rise=[-.42,-.16,.18,.69,1.41,2.30,3.44,4.78]
    heights=[[round(h+.018*x+(.04 if (j%3==1 and x>3) else 0.),4) for x in xs] for j,h in enumerate(rise)]
    path=dict(id='jalan_injak',points=[[0.,.63],[-.18,4.90],[-.03,8.1],[.54,12.6]],width=1.27,rise=.025,color='#997654')
    forest=dict(id=slope,extent=40,setting=dict(context='mountain',landmark='jalan_injak',cues=['sengon'],ridges=[
          dict(id='punggung_atas',color='#535d59',crest=[[-16.,1.,25.],[-9.,4.7,25.],[-4.,6.07,29.],
               [1.,6.17,28.],[7.,4.89,27.],[15.,2.3,27.]])]),
        landform=dict(terrain=dict(x=xs,z=zs,heights=heights,max_grade=.45,color='#8f7859')),
        paths=[path],objects=[tree('sengon',-4.84,8.66,7.6,4.,80),tree('teduh',5.4,10.9,6.,3.8,62),
                              tree('baris',5.62,15.30,8.4,4.1,210),tree('rumpun',-5.85,14.3,8.4,4.6,91,'bamboo'),
                              tree('dekat',4.9,3.92,6.0,3.1,15),
                              dict(id='batu_sisi',kind='outcrop',at=[-1.83,8.0],dimensions=[1.08,.87,.55],color='#6c6858'),
                              dict(id='batu_atas',kind='outcrop',at=[2.39,9.7],dimensions=[1.33,.96,.79],color='#797360')])
    if detail:
        # Also test loam on a triangulated incline, not a plane at y=0.
        path['worn']=True
        path['color']='#aa855e'
        forest['earth_material']=dict(color='#9d7953',contrast=.71,damp=.30,scale=1.02,seed=17)
        forest['ground_cover']=dict(context='trail',seed=73,density=.76,patch_scale=.87,
              regions=[rect(-5.51,.8,-.82,13.8),rect(.77,1.30,4.61,14.2)],
              exclude=[rect(.84,4.61,2.28,6.25)],grass=dict(height=.147,lean=.69,color='#68754c'))
    d=2.75
    three=dict(id='tanah_mendaki',world=slope,type='wide',name='Pematang kaki bukit',duration=d,
        actors=[_walker('sita',-.10,5.66,7.71,d)],focus='sita',
        camera=[cam(0.,[-2.77,1.58,3.81],[.01,1.58,7.82],.56,.455),
                cam(d,[-2.59,1.74,4.72],[.19,1.84,8.85],.56,.455,'smooth')],
        beat='Instead of paving the mountain, leave the trampled rising trail bare and grass in plausible low verges.')
    city,four=town(detail)
    return deepcopy(CAST),[home,forest,city],dict(shots=[one,two,three,four],audio=[])


def author(ep,detail):
    if not untouched_story(ep):raise ValueError('start with main.py init')
    cast,worlds,shots=site_data(detail)
    project=json_read(ROOT/'configs/campaign.json')
    project.update(renderer='threejs',palette='rimba_day',captions='off',fps=24)
    for name,val in [('project',project),('cast',cast),('worlds',worlds),('treatment',shots)]:
        write(ep/(name+'.json'),val)
    (ep/'story.md').write_text('# Dari Gang ke Tanjakan\n\nSita lewat jalur bata menuju jalan tanah yang mulai menanjak. Di kota, blok beton dan kerb memisahkan pejalan kaki dari aspal. Rumput tumbuh di bagian yang memang disediakan.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    cmd.add_argument('--bare',action='store_true',help='Same camera, landmarks, actor and clock, without paving or new ground treatment.')
    a=cmd.parse_args()
    author(episode(a.episode),not a.bare)
