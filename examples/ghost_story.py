"""Original Rimba short: distinguish threats by movement, reveal and reaction."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam,pos,person,behaviour
from .dialogue_story import BLUEPRINT
from .dressing_story import forest,k

BLUEPRINT_GHOST=dict(schema_version=1,ghosts=[
    dict(id='pocong_jalur', name='Pocong Penunggu Jalur',preset='pocong',
         role='Sosok terikat menjaga satu batas; tatapannya tidak mengikuti Raka setelah ia mundur.',
         height=1.77,face=dict(eyes='sunken',jaw='angular',mouth='sealed',hollows=.72),
         colors=dict(shirt='#bdb4a0',accent='#837153')),
    dict(id='bayang_bambu', name='Bayang Rambut Panjang',preset='rambut_panjang',
         role='Sosok melintas mendahului Raka dan berhenti menghadap hutan, bukan mengejarnya.',
         height=1.65,face=dict(eyes='milky',jaw='long',mouth='hollow',cover='half',hollows=.62),
         colors=dict(shirt='#899795',bottom='#3b5351',skin='#b9b3a8',accent='#c4beb0')),
])


def apparition(ident,heading,path,beats):
    return dict(id=ident,heading=heading,path=path,acting=[
        dict(t=t,act=a,face='front',expression=e) for t,a,e in beats])


def setup():
    w=forest()
    w['atmosphere'].update(mist=.19,moon_strength=.49,moon_yaw=-18.)
    w['ground'][0]['color']='#3c4233'
    w['objects'].append(k('tiang_pelita','authored',1.72,10.54,parts=[
         dict(id='batang',kind='box',color='#615140',points=[[-.035,0.,-.027],[.035,1.54,.027]]),
         dict(id='lengan',kind='box',color='#73604b',points=[[-.33,1.46,-.027],[.035,1.52,.027]]),
         dict(id='gantungan',kind='box',color='#4d4540',points=[[-.33,1.19,-.019],[-.31,1.48,.019]])]))
    w['objects'].append(k('pelita_batas','practical',1.405,10.54,height=1.15,radius=1.13,intensity=.59))
    def human(x,z,heading,look=None):
        a=person('raka',[pos(0,x,z)],behaviour(0,'idle','rear'))
        a.update(heading=heading,contact='terrain')
        if look:a['acting'].append(dict(t=look,act='look',face='rear',glance=7.))
        return a
    def shot(ident,name,length,kind,camera,cast,reason,**options):
        return dict(id=ident,world=w['id'],name=name,duration=length,type=kind,
                    camera=camera,actors=cast,beat=reason,captions=[],**options)
    opening=shot('batas','Setapak di bawah pelita',2.10,'establish',
        [cam(0,[-.72,1.48,5.83],[.17,1.16,10.17],.524,.44),
         cam(2.1,[-.45,1.49,5.94],[.16,1.16,10.17],.524,.44,'smooth')],
        [human(-.43,8.25,8.,.82)],
        'Lihat batas jalur, pelita, dan arah lihat Raka sebelum melihat siapa yang bergerak.')
    p=apparition('pocong_jalur',168.,[
        pos(0,.16,10.68),pos(.45,.16,10.68),pos(1.02,.17,10.29,'smooth'),
        pos(1.56,.17,10.29),pos(2.06,.20,9.97,'smooth'),
        pos(2.74,.20,9.97)],[(0,'idle','still'),(.45,'haunt','still'),
        (1.10,'idle','still'),(1.56,'haunt','menace'),(2.10,'idle','menace')])
    reveal=shot('langkah_terikat','Lompatan pendek di batas jalur',2.74,'reveal',
        [cam(0,[1.89,1.34,7.84],[.15,.96,10.25],.63,.48)],
        [p], 'Dari sudut lebih dekat terlihat simpul dan kaki terikat; tahan pendaratan sebelum cut.',focus=p['id'])
    close_p=deepcopy(p);close_p['path']=[pos(0,.20,9.97)]
    close_p['acting']=[dict(t=0,act='idle',face='front',expression='menace'),
                       dict(t=.75,act='look',face='front',expression='hushed')]
    portrait=shot('mata_diam','Lubang mata di balik kain',1.9,'reveal',
        [cam(0,[-.18,1.58,8.48],[.20,1.60,9.97],.58,.46)], [close_p],
        'Mata tidak menyala; cahaya redup hanya memisahkan bagian wajah dari kain.',
        focus=p['id'],zoom=dict(target=dict(kind='actor',id=p['id'],anchor='head'),
                                  start=.24,end=1.52,to_lens=.68,screen=[.50,.41]))
    loose=apparition('bayang_bambu',-146.,[
        pos(0,1.13,11.24),pos(.35,1.13,11.24),pos(2.31,.35,10.68,'smooth'),pos(2.75,.35,10.68)],
        [(0,'idle','sorrow'),(.35,'haunt','sorrow'),(2.36,'idle','hushed')])
    crossing=shot('melintas','Kain lain bergerak tanpa menapak',2.75,'reveal',
        [cam(0,[.87,1.48,7.49],[.63,1.04,10.82],.71,.48)],
        [loose], 'Alihkan perhatian ke sosok kedua; rambut dan kain bergerak pelan di atas tanah.',
        focus=loose['id'])
    face=deepcopy(loose);face['path']=[pos(0,.35,10.68)]
    face['acting']=[dict(t=0,act='idle',face='front',expression='hushed'),
                    dict(t=.65,act='look',face='front',expression='sorrow')]
    look=shot('wajah_sebelah','Satu mata terlihat melalui rambut',1.7,'reveal',
        [cam(0,[-.48,1.60,9.76],[.35,1.68,10.68],.63,.46)],
        [face], 'Dekat secukupnya untuk membaca mata dan tatapan; jangan menyulap bayang menjadi wajah manusia yang lain.',
        focus=loose['id'])
    ending=shot('pulang','Masih ada jalan pulang',1.7,'wide',
        [cam(0,[-.93,1.52,5.88],[.07,1.20,10.16],.535,.45)],
        [human(-.43,8.25,8.,.37)],'Kembali ke tempat yang dikenal. Pelita tetap menyala saat pandangan Raka kembali ke jalur.')
    return w,[opening,reveal,portrait,crossing,look,ending]


def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_night'
    w,shots=setup()
    write(ep/'project.json',p);write(ep/'worlds.json',[w])
    write(ep/'treatment.json',dict(shots=shots,audio=[]))
    write(ep/'npc.json',dict(schema_version=1,people=[deepcopy(BLUEPRINT['people'][0])]))
    write(ep/'ghost.json',BLUEPRINT_GHOST)
    (ep/'story.md').write_text("""# Batas Pelita
Di setapak bambu, Raka berhenti sebelum pelita. Sosok terikat melompat dua kali dan berhenti tepat di batas. Dari sela bambu, bayang berambut panjang melintas, tapi tatapannya bukan ke Raka. Ketika pelita kembali menjadi satu-satunya hal yang ia perhatikan, Raka tahu masih ada jalan pulang. Adegan asli tanpa suara dan tanpa peragaan kekerasan.
""",encoding='utf-8')


def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))

if __name__=='__main__':main()
