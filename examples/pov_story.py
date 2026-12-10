"""Original Rimba night POV: establish a place, read an instruction, see what it points to."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.npc import compile_blueprints
from kampung.style import ROOT,json_read
from .dialogue_story import BLUEPRINT,create_world
from .demo import cam,person,pos,behaviour

def setup():
    cast,_=compile_blueprints(dict(schema_version=1,people=[deepcopy(BLUEPRINT['people'][0])]))
    w=create_world()
    w['handheld']=[
       dict(id='ponsel_raka',kind='phone',color='#333b43',
            screen=dict(title='Pesan dari Iwan',body=['Cari tanda kecil','di kiri pintu.'])),
       dict(id='senter_raka',kind='flashlight',color='#42504d'),
       dict(id='kertas_saku',kind='custom',color='#dbc9a2',size=[.078,.087],shapes=[
          dict(color='#dbc9a2',points=[[.06,.08],[.92,.06],[.97,.84],[.83,.96],[.08,.94]]),
          dict(color='#5e6a64',points=[[.24,.34],[.77,.32],[.77,.40],[.24,.42]])])]
    w['objects'].append(dict(id='tanda_pintu',kind='authored',at=[-1.14,10.865],
                             parts=[dict(id='cap',kind='box',color='#b7aa84',
                                         points=[[-.087,1.32,-.035],[.087,1.51,.015]]),
                                    dict(id='garis',kind='polygon',color='#4b554e',
                                         points=[[-.055,1.39,-.038],[.046,1.45,-.038],[.049,1.41,-.038],[-.057,1.36,-.038]])]))
    def actor(h=0.):
        a=person('raka',[pos(0,.16,8.17)],behaviour(0,'idle','rear'))
        a.update(heading=h,contact='terrain');return a
    def shot(id,name,sec,setup,beat,typ='wide',**other):
        return dict(id=id,world=w['id'],name=name,duration=sec,palette='rimba_night',
                    camera=setup,actors=[actor()],type=typ,beat=beat,captions=[],**other)
    a=shot('datang','Raka menghadap rumah',2.25,[cam(0,[-.56,1.57,5.18],[.16,1.33,8.17],.54,.47)],
           'Kenali jalur, arah pandang Raka, undakan, dan pintu bilik sebelum beralih ke matanya.',
           'establish',
           direction=dict(intent='Show where Raka stands and where the steps and entrance are before hiding him in his eye view.',
                          emotion='suspense',angle='rear',size='wide',movement='locked',
                          target=dict(kind='actor',id='raka'),
                          continuity='Raka stays at the foot of the steps; the opening remains directly ahead.'))
    b=shot('baca_pesan','Melihat dari mata Raka: ponsel',2.85,
          [cam(0,[.16,1.55,8.24],[.0,1.68,11.53],.59,.46)],
          'Ponsel memberi petunjuk baru: ada tanda di sisi kiri pintu. Tidak perlu caption menutupi layar.',
          'insert',pov=dict(observer='raka',
              intent='Let the audience read the same private clue Raka sees before they know where it leads.',
              hands=[dict(side='left',item='ponsel_raka',screen=[.43,.55],distance=.35,show=[.16,2.68],reveal=.40)]))
    f=shot('sorot_tanda','Melihat dari mata yang sama: senter',2.65,
           [cam(0,[.16,1.55,8.24],[-.16,1.81,11.1],.59,.46),
            cam(2.65,[.16,1.55,8.24],[-.44,1.83,11.1],.59,.46,'smooth')],
           'Turunkan ponsel, angkat senter kanan. Sisi kiri pintu yang tadi gelap baru terbaca.',
           'reveal',continuity_reason='Raka tetap di kaki undakan; ponsel sudah turun sebelum senter diangkat.',
           pov=dict(observer='raka',
              intent='Follow Raka as he tests the message and reveals only the wall near the left of the door.',
              hands=[dict(side='right',item='senter_raka',screen=[.714,.68],distance=.45,
                show=[.12,2.50],reveal=.47,
                beam=dict(building='rumah_bilik',side='front',at=[-1.14,1.43],radius=.76,strength=.77))]))
    c=shot('reaksi','Kembali ke Raka',1.70,
           [cam(0,[1.98,1.6,9.56],[.16,1.36,8.17],.65,.46)],
           'Tunjukkan Raka benar-benar melihat tanda itu, lalu tahan sejenak sebelum mengambil keputusan.',
           'medium',focus='raka',
           direction=dict(intent='Return to Raka after the reveal instead of keeping the whole scene in first person.',
                          emotion='concern',angle='three_quarter',side='right',size='medium',
                          movement='push',range=[.31,1.40],amount=.14,target=dict(kind='actor',id='raka'),
                          continuity='Same actor mark, entrance and night lighting; the right hand has lowered the torch.'))
    c['actors'][0]['acting'].append(dict(t=.36,act='look',face='rear',glance=11.))
    return cast,w,[a,b,f,c]

def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_night'
    cast,w,shots=setup()
    write(ep/'project.json',p);write(ep/'cast.json',cast)
    write(ep/'worlds.json',[w]);write(ep/'treatment.json',dict(shots=shots,audio=[]))
    (ep/'story.md').write_text("""# Tanda di Kiri Pintu
Raka berhenti di kaki undakan rumah bilik. Ia membuka ponsel: Iwan mengirim pesan untuk mencari tanda kecil di kiri pintu. Raka menurunkan ponsel dan menyalakan senter. Cahaya mengenai bilik di sisi kiri, bukan menerawang ke belakang dinding. Ia berhenti untuk memastikan tanda itu sebelum melangkah.
""",encoding='utf-8')
def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))
if __name__=='__main__':main()
