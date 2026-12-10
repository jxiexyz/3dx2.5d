"""A single original bamboo shelter across day, porch entry, and interior at night."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam,cap,pos,person,behaviour

CAST=[dict(id='sita',name='Sita',height=1.56,build=.94,skin='#b88766',shirt='#718f81',
           bottom='#75574c',hair='tie',hair_color='#39312d',garment='trousers',
           rig='illustrated',face_shape='oval')]
DECK=dict(id='rumah_bilik',kind='bilik_house',at=[0.,13.],
            dimensions=[4.8,4.18,2.40],elevation=.72,porch=1.12,
            stairs=dict(width=1.25,run=1.46,steps=4),
            wall='#af986b',roof='#625046',bilik=dict(pitch=.077,light_seep=.34,
            door='open',windows=[
                dict(side='right',center=.28,width=.86,height=.79,sill=.93,state='open'),
                dict(side='back',center=-1.19,width=.82,height=.68,sill=1.01,state='shuttered')
            ]))
def prop(id,kind,x,z,**opts):return dict(id=id,kind=kind,at=[x,z],**opts)

def world():
    plants=[(-5.2,10.6,7.4,3.1,'bamboo'),(-7.3,14.5,8.6,3.8,'bamboo'),
       (-4.6,17.6,7.8,4.8,'tree'),(5.3,15.9,8.8,4.3,'tree'),(7.8,18.7,9.9,3.4,'bamboo'),
       (-8.4,19.9,10.3,3.85,'bamboo'),(-2.8,20.7,8.5,4.6,'tree'),(4.9,23.1,10.3,5.1,'tree'),
       (10.9,17.9,8.4,4.36,'tree'),(-11.6,12.4,8.2,4.8,'tree'),
       (8.5,8.6,9.8,4.8,'tree'),(-8.8,26.,10.1,4.9,'tree')]
    return dict(id='lereng_bilik',wind=.23,extent=71,
        atmosphere=dict(mist=.35,moon_yaw=8,moon_elevation=21,moon_strength=.77),
        paths=[dict(id='jalan',points=[[-3.6,1.6],[-1.58,5.03],[-.14,7.96],[0,8.32]],
                    width=1.13,rise=.029)],
        ground=[dict(id='rumput_tepi',points=[[-12,11],[9,9.6],[13,27],[-13,28]])],
        objects=[deepcopy(DECK),
                  prop('pelita_dalam','practical',1.12,11.37,height=1.06,radius=2.29,intensity=.91),
                  prop('dipan','bed',1.22,14.21,dimensions=[1.87,.77,.45],
                       material='#826448',cloth='#84866f',yaw=17.)]+[
                    prop(f'naung_{i}',k,x,z,height=h,spread=s,seed=510+i*41,stems=8 if k=='bamboo' else 2)
                    for i,(x,z,h,s,k) in enumerate(plants)],
        dressing=[dict(id='ruang',context='room',building='rumah_bilik',use='sleep',finish='modest',
                       reason='Tikar dan gantungan kain dipisah dari dipan; jalan ke pintu tetap lapang.',
                       items=[{'kind':'woven_mat','offset':[.08,-.29]},{'kind':'cloth_peg'}]),
                  dict(id='teras',context='porch',building='rumah_bilik',use='entry',finish='modest',
                       reason='Kendi kecil dan tampah ditempatkan masing-masing di tepi teras.',
                       items=[{'kind':'water_jar'},{'kind':'reed_tray'}])])

def shot(id,typ,d,cams,p,note,actors=(),captions=(),focus=None,why=None):
    s=dict(id=id,name=id.replace('_',' ').capitalize(),world='lereng_bilik',type=typ,duration=d,
           palette=p,camera=cams,beat=note,actors=list(actors),captions=list(captions))
    if focus:s['focus']=focus
    if why:s['continuity_reason']=why
    return s

def plots():
    exterior=[cam(0,[4.47,2.20,5.33],[.25,1.52,12.30],.63,.47),
              cam(2.17,[4.16,2.17,5.40],[.25,1.53,12.30],.63,.47,'smooth')]
    entry=person('sita',[pos(0,.03,8.63),pos(.42,.03,8.92,'smooth'),pos(2.77,.031,10.89,'smooth'),
                       pos(3.35,.024,11.43,'smooth')],behaviour(0,'walk','rear'))
    entry.update(contact='terrain',step_m=.302)
    arrive=person('sita',[pos(0,.024,11.43),pos(1.39,.028,12.55,'smooth')],
                 behaviour(0,'walk','front'),
                 dict(t=1.60,act='look',face='front',glance=19))
    arrive.update(contact='terrain',step_m=.302)
    return [
       shot('rumah_sore','establish',2.17,exterior,'rimba_day',
            'Dari kebun, tampak rumah bilik, lantai terangkat, jendela dan arah tangga.',
            captions=[cap(.45,2.05,'Sore belum benar-benar habis.')],focus='rumah_bilik'),
       shot('pelita_malam','wide',1.97,
            [cam(0,exterior[0]['eye'],exterior[0]['look'],.63,.47)],
            'rimba_night','Di sudut dinding yang sama, pelita menimbulkan hangat setempat, bukan lubang.',
            focus='rumah_bilik'),
       shot('ambang','medium',3.52,
            [cam(0,[-2.95,1.55,7.02],[.14,1.29,10.21],.535,.47),
             cam(3.52,[-2.75,1.64,7.41],[.14,1.48,10.69],.54,.47,'smooth')],
            'rimba_night','Sita menaiki empat injakan lalu melewati pintu yang sama.',
            [entry],[cap(.88,2.85,'Sita naik saat pelita menyala.')],focus='sita'),
       shot('di_dalam','medium',2.27,
            [cam(0,[-.87,1.97,14.65],[.06,1.75,12.39],.48,.465)],
            'rimba_night','Balik sudut: Sita tiba, dari arah pintu yang tadi dinaiki. Dipan dan kisi anyaman tertutup.',
            [arrive],focus='sita'),
       shot('anyaman_pagi','medium',1.97,
            [cam(0,[-1.39,1.89,11.52],[.22,1.73,14.29],.49,.46)],
            'rimba_day','Siang menunjukkan dinding rapat yang sama, dipan, dan penutup jendela.',
            focus=None,why='Lompatan waktu ke pagi.' )
    ]

def author(ep):
    if not untouched_story(ep):
        raise ValueError('start with main.py init')
    project=json_read(ROOT/'configs/campaign.json');project['palette']='rimba_day'
    write(ep/'project.json',project);write(ep/'cast.json',CAST);write(ep/'worlds.json',[world()])
    write(ep/'treatment.json',dict(shots=plots(),audio=[]))
    (ep/'story.md').write_text('''# Pelita di Dinding Bilik
Sita hafal jalan pulang dari kebun. Ketika malam, rumah itu hanya memberi sedikit warna hangat pada anyaman di dekat pelita. Sita menaiki undakan, melangkah melewati ambang, dan baru berhenti di dalam. Pagi terlihat bahwa temaram tadi bukan lubang: bambunya rapat, dan penutup belakang tetap tertutup.
''',encoding='utf-8')

def main():
    cli=argparse.ArgumentParser();cli.add_argument('--episode',required=True)
    author(episode(cli.parse_args().episode))
if __name__=='__main__':main()
