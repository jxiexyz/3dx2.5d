"""An original one-shot proof: illustrated Sari passes a real path marker."""
import argparse
from copy import deepcopy
from .demo import behaviour,cam,person,pos
from .bilik_story import CAST
from .timber_story import tree,timber,lamp
from .continuity_rehearsal import box
from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read

def fixture():
    home=timber('rumah_papan',[4.1,9.7],False,-11.)
    home['porch']=.82
    objects=[home,lamp('pelita',home,'front',-.82,1.51,'outside',.79,1.8),
        {'id':'penanda_jalur','kind':'authored','at':[-1.70,7.90],'parts':[
            box('kaki','#696050',[-.16,0.,-.15],[.16,.09,.15]),
            box('tiang','#554943',[-.115,.09,-.109],[.115,2.16,.109]),
            box('pucuk','#78614d',[-.149,2.15,-.142],[.149,2.27,.142]),
            box('palang','#6b5544',[-.23,1.56,-.172],[.23,1.82,.08])]},
        tree('nangka',-5.8,9.5,6.2,3.2,43),
        tree('dekat_sumur',-4.1,2.7,5.6,3.7,33),
        tree('rumput_lapang',4.45,3.45,6.1,4.0,37),
        tree('sengon',6.5,14.4,7.9,4.3,71),
        tree('rumpun',-5.9,15.9,8.5,4.6,202,'bamboo'),
        tree('bambu_teras',7.3,6.8,7.3,3.4,140,'bamboo')]
    world=dict(id='setapak_papan',extent=52,earth_material=dict(color='#a37d57',damp=.11,contrast=.48,scale=1.1),
        setting=dict(context='home',landmark='rumah_papan',cues=['penanda_jalur'],ridges=[
          dict(id='bukit_balik',color='#38484a',crest=[[-16.,.2,-14.],[-8.,1.7,-13.],
             [-2.,2.65,-15.],[1.,2.46,-14.],[8.,3.21,-12.],[17.,.1,-15.]]),
          dict(id='bukit_depan',color='#363e46',crest=[[-17.,.05,22.],[-8.,1.79,23.],
             [-1.,2.3,25.],[4.,3.4,24.],[9.,2.72,23.],[19.,.1,25.]])]),
        atmosphere=dict(mist=.18,moon_strength=.48,moon_yaw=-16,moon_elevation=23),
        paths=[dict(id='setapak',points=[[0.,.25],[0.,4.8],[0.,12.0],[.42,15.35]],
                    width=1.19,rise=.021,color='#6b5340')],
        objects=objects)
    actor=person('sita',[pos(0,0,5.20,'linear'),pos(6.6,0,10.15,'linear')],behaviour(0,'walk','front'))
    actor.update(heading=0.,contact='terrain',step_m=.31)
    d=6.6
    shot=dict(id='ikut_setapak',name='Sita follows the porch path',world=world['id'],type='medium',
        duration=d,focus='sita',actors=[actor],
        camera=[
          cam(0,[-.31,1.56,9.75],[.04,1.19,5.63],.64,.47),
          cam(1.33,[-2.30,1.57,9.23],[.03,1.16,6.24],.61,.47,'smooth'),
          cam(2.56,[-3.05,1.58,8.63],[.05,1.16,7.15],.58,.47,'smooth'),
          cam(3.85,[-2.96,1.63,6.60],[.06,1.17,8.14],.60,.47,'smooth'),
          cam(5.17,[-2.31,1.66,6.67],[.04,1.17,9.29],.63,.47,'smooth'),
          cam(d,[-.77,1.71,6.35],[.08,1.17,10.25],.68,.47,'smooth')],
        beat='Sita sudah berjalan. Kamera mengikuti dari depan, lewat penanda di luar jalur sampai melihat punggungnya.')
    return deepcopy(CAST),[world],dict(shots=[shot],audio=[])

def main():
    cmd=argparse.ArgumentParser()
    cmd.add_argument('--episode',required=True)
    cmd.add_argument('--renderer',choices=('legacy','threejs'),default='threejs')
    q=cmd.parse_args(); ep=episode(q.episode)
    if not untouched_story(ep):raise ValueError('start with main.py init')
    people,worlds,treatment=fixture()
    p=json_read(ROOT/'configs/campaign.json')
    p.update(renderer=q.renderer,palette='rimba_night',captions='off')
    for name,value in [('project',p),('cast',people),('worlds',worlds),('treatment',treatment)]:
        write(ep/(name+'.json'),value)
    (ep/'story.md').write_text('# Lewat Tiang Setapak\n\nSita melintasi penanda dalam satu shot. Gambar tubuh tetap ilustrasi; tiang dan tempat ikut bergerak menurut perspektif.',encoding='utf-8')

if __name__=='__main__':main()
