"""Original no-VO fixture for contact presets in Kampung Senja Kit."""
import copy
from kampung.model import write
from kampung.style import ROOT,json_read
from .demo import CAST,WORLD,cam,pos

def event(t,act,face,target=None,seconds=None):
    a={'t':t,'act':act,'face':face}
    if target:a['target']=target
    if seconds is not None:a['seconds']=seconds
    return a

def track(x,z,*states):
    return dict(id='sari',path=[pos(0,x,z)],acting=list(states))

def author():
    w=copy.deepcopy(WORLD[0]);w['id']='gardu_sawah'
    w['ground'].append(dict(id='tanah_gardu',points=[[-4.2,5.2],[1.0,5.0],[1.5,15.35],[-4.22,15.7]],color='#837254'))
    w['objects']=[q for q in w['objects'] if q['id'] not in ('marker_west','bell')]
    w['objects'] += [
        dict(id='bangku',kind='bench',at=[-1.36,9.4],dimensions=[1.62,.46,.45],yaw=0,
             material='#796154'),
        dict(id='dipan',kind='bed',at=[-1.37,12.6],dimensions=[2.28,.91,.42],yaw=0,
             material='#765741',cloth='#9c8781',head_end='negative'),
    ]
    F='left'
    beats=[
        dict(id='bangku',world=w['id'],name='Bangku tepi sawah',type='wide',duration=4.20,
             beat='Sari menurunkan pinggul ke bangku, berhenti dengan sepatu menapak, lalu berdiri.',
             camera=[cam(0,[2.62,1.55,6.42],[-1.46,.77,9.35],.67,.46)],
             actors=[track(-1.36,9.015,event(0,'ready',F,'bangku'),event(.63,'sit_down',F,'bangku',.86),
                           event(1.62,'seated',F,'bangku'),event(2.89,'stand_up',F,'bangku',.89),
                           event(3.85,'ready',F,'bangku'))],focus='sari',wind=.17,
             captions=[dict(start=.2,end=2.66,text='Duduk · berat badan pindah ke bangku'),
                       dict(start=2.91,end=4.10,text='Berdiri lagi')]),
        dict(id='dipan',world=w['id'],name='Dipan di sisi rumpun',type='wide',duration=6.73,
             beat='Kaki naik dulu sebelum tubuh rebah. Sari bernapas pelan, membuka mata, duduk dan turun.',
             camera=[cam(0,[.95,1.70,7.7],[-1.33,.82,12.53],.73,.47),
                     cam(6.73,[.79,1.68,7.86],[-1.33,.82,12.53],.74,.47,'smooth')],
             actors=[track(-1.37,11.98,event(0,'bed_sit',F,'dipan'),event(.39,'lie_down',F,'dipan',1.37),
                  event(1.87,'sleep',F,'dipan'),event(3.52,'wake',F,'dipan',.94),
                  event(4.66,'get_up',F,'dipan',1.41),event(6.23,'ready',F,'dipan'))],wind=.10,focus='sari',
             continuity_reason='Waktu meloncat setelah Sari berpindah dari bangku ke dipan.',
             captions=[dict(start=.23,end=1.85,text='Rebah di dipan'),dict(start=1.92,end=3.49,text='Tidur · napas pelan'),
                dict(start=3.61,end=4.63,text='Terbangun'),dict(start=4.75,end=6.60,text='Turunkan kaki, lalu berdiri')]),
        dict(id='tanah',world=w['id'],name='Pelataran',type='medium',duration=5.79,
             beat='Contoh perubahan tumpuan: merendah dan diam, berdiri, membungkuk, lalu kaget tanpa melompat.',
             camera=[cam(0,[2.68,1.49,7.95],[-1.25,.75,10.35],.65,.465)],
             actors=[track(-1.19,10.47,event(0,'ready',F),event(.28,'crouch_down',F,seconds=.62),
                  event(.98,'crouched',F),event(1.60,'crouch_up',F,seconds=.67),
                  event(2.45,'reach_low',F,seconds=.65),event(3.18,'reach_hold',F),
                  event(3.72,'straighten',F,seconds=.63),event(4.64,'startle',F,seconds=.80),
                  event(5.55,'ready',F))],wind=.17,focus='sari',
             continuity_reason='Beberapa langkah tidak ditayangkan; Sari pindah dari dipan ke pelataran.',
             captions=[dict(start=.22,end=2.31,text='Jongkok dan kembali berdiri'),dict(start=2.48,end=4.40,text='Bungkuk, raih rendah'),
                       dict(start=4.60,end=5.70,text='Kaget, kaki diam')])
    ]
    return [CAST[0]],[w],beats

def demo(ep):
    ep.mkdir(parents=True,exist_ok=False);(ep/'audio').mkdir()
    cast,worlds,beats=author()
    write(ep/'project.json',json_read(ROOT/'configs/campaign.json'))
    write(ep/'cast.json',cast);write(ep/'worlds.json',worlds)
    write(ep/'treatment.json',dict(shots=beats,audio=[]))
    (ep/'story.md').write_text("""# Jeda di Tepi Sawah
Sari beristirahat sendirian di sela perjalanan. Ia duduk di bangku kayu, lalu pindah ke dipan di sisi rumpun. Sore bergeser; ia terbangun, duduk, dan berdiri. Di depan gardu ia mencoba meraih sesuatu dekat tanah, lalu tersentak.

Ini contoh preset gerak di luar ruang. Teks mendeskripsikan aksi yang terlihat; tidak ada pemeran, audio atau hasil dari episode lain yang disalin dari referensi pengguna.
""",encoding='utf-8')
