from copy import deepcopy
from pathlib import Path
import json
import math
import shutil
import wave
import numpy as np
from kampung.model import write
from kampung.style import ROOT,json_read

def pos(t,x,z,ease='linear'):return dict(t=t,at=[x,z],ease=ease)
def behaviour(t,act,face,target=None):return dict(t=t,act=act,face=face,**({'target':target} if target else {}))
def person(id,path,*acting):return dict(id=id,path=path,acting=list(acting))
def cam(t,eye,look,lens=.66,anchor=.47,ease='linear'):
    return dict(t=t,eye=eye,look=look,lens=lens,anchor=anchor,ease=ease)
def cap(start,end,text,speaker=None,word_ts=None):
    d=dict(start=start,end=end,text=text)
    if speaker:d['speaker']=speaker
    if word_ts:
        assert len(word_ts)==len(text.split())
        d['words']=[{'t':t,'text':w} for t,w in zip(word_ts,text.split())]
    return d

CAST=[
 dict(id='sari',name='Sari',height=1.61,build=.92,skin='#bc9073',shirt='#aa767e',bottom='#886672',
      hair_color='#382c32',shoe='#58483c',garment='skirt',hair='long',pattern='dots',blink_offset=66),
 dict(id='bayu',name='Bayu',height=1.29,build=.83,skin='#be8e6c',shirt='#b5a883',bottom='#6d696c',
      hair_color='#412f33',shoe='#5b5349',garment='shorts',hair='crop',pattern='plain',blink_offset=110),
]

def objects():
    a=[]
    def th(id,x,z,h,seed,kind='bamboo',**props):
        a.append(dict(id=id,kind=kind,at=[x,z],height=h,seed=seed,**props))
    for i,(x,z,h) in enumerate([
      (-5,13,6.8),(-7.1,17.5,8.1),(-5.1,22,8.4),(-2.8,25,7.2),
      (5.0,18.8,7.6),(7.7,23.8,7.9),(3.6,30,6.5),(6.3,35,6.7),
      (-12,28,7.9),(12.1,35,6.8),(10,39,6.6),(-9,36,8.9),
      (-7,-.8,5.0),(8.4,-4.1,6.1),
    ]):th('bamboo_'+str(i),x,z,h,400+i,stems=6+(i%3),spread=h*.5)
    for i,(x,z,h) in enumerate([(-14,10,8.1),(10,12,7.4),(15,27,9.4),
       (-8,-9,5.1),(6,-9,6.6),(3,-12,8.3),(-19,49,7.6),(17,55,8.2)]):
        th('tree_'+str(i),x,z,h,220+i,'tree',stems=2,spread=h*.64)
    for i,(x,z,w,h,wall,roof) in enumerate([
      (8,28,3.6,2.17,'#ae8869','#7f5348'),(9.9,32,3.2,2.12,'#c29983','#87534a'),
      (12,38,3.8,2.42,'#a78474','#726057'),(-6.9,-12.3,3.4,2.28,'#aa846b','#745544'),
      (4.8,-12.1,3.1,2.30,'#ba917e','#7b5652'),(-1.2,-15,3.8,2.22,'#b49b7c','#85554b'),
      (9,-15,3.5,2.25,'#a67f6d','#715258'),(-4.6,-16,3.6,2.42,'#a78370','#786153')
    ]):
        a.append(dict(id='house_'+str(i),kind='house',at=[x,z],
                      dimensions=[w,2.7+(i%2)*.4,h],wall=wall,roof=roof))
    a.extend([dict(id='marker_west',kind='marker',at=[-1.08,7.4],height=.84,span=.47),
              dict(id='bell',kind='bell',at=[.90,19.1],height=1.84,color='#b68a5c',
                   ribbon='#628087',swing=.205,rate=.89,ring_on=8.35)])
    return a

WORLD=[dict(id='dusun',extent=73,wind=.0,objects=objects(),paths=[
    dict(id='pematang_main',points=[[-3.7,-11],[-2,-4],[-.36,4],[.10,9.4],[.42,14.2],
                                  [.44,21],[.14,26],[.41,32],[.98,41]],width=1.28,rise=.083),
    dict(id='pematang_cross',points=[[-20,17.4],[-6,17.2],[.42,17.9],[6.9,18.8],[21,19.3]],width=.87,rise=.075),
    dict(id='kampung_lane',points=[[-17,-5],[-8,-4.1],[-2,-4],[6,-5.3],[19,-6.1]],width=1.7,rise=.035)
],fields=[
    dict(id='paddy_southwest',bounds=[[-19,-2],[-1.29,16.8]],spacing=[.46,.57],plant_height=.23,seed=1212),
    dict(id='paddy_southeast',bounds=[[1.21,-1],[20,18.3]],spacing=[.44,.59],plant_height=.24,seed=322),
    dict(id='paddy_northwest',bounds=[[-19,18.6],[-.50,38]],spacing=[.66,.74],plant_height=.26,seed=331),
    dict(id='paddy_northeast',bounds=[[1.23,19.7],[19,43]],spacing=[.56,.76],plant_height=.26,seed=492),
],ground=[
    dict(id='ridge_lawn',points=[[-20,-3],[-20,-17],[20,-19],[20,-5]],color='#72705a'),
    dict(id='west_bank',points=[[-30,17.4],[-19.1,17.4],[-19.1,37],[-30,40]],color='#6b634e'),
])]

S=[dict(id='opening',name='Sawah selepas hujan',world='dusun',duration=3.8,type='establish',
       beat='Tanah basah dan jajaran rumpun menanamkan posisi pematang sebelum Sari menyusul.',
       camera=[cam(0,[-4.80,2.70,-7.0],[.42,.86,15.1],.64,.493),
               cam(3.8,[-3.66,2.66,-6.86],[.42,.86,15.1],.64,.493,'smooth')],
       actors=[person('sari',[pos(0,-.16,6.92),pos(.55,-.16,6.92),pos(3.65,.02,9.15,'smooth')],
                behaviour(0,'walk','rear')),
               person('bayu',[pos(0,.36,14.20)],behaviour(0,'idle','rear'))],wind=.21,
       captions=[cap(.68,3.63,'Habis hujan, pematang jadi licin.',word_ts=[.68,.93,1.38,1.90,2.29])]),
    dict(id='shoulder',name='Dari balik bahu Sari',world='dusun',duration=3.0,type='ots',
       beat='Sari memperingatkan Bayu. Arah pematang dan lonceng terbaca di belakangnya.',
       camera=[cam(0,[.59,1.62,7.72],[.41,.98,14.75],.64,.475),
               cam(3.,[.55,1.62,7.93],[.44,.98,14.75],.66,.475,'smooth')],
       actors=[person('sari',[pos(0,.02,9.15)],behaviour(0,'idle','rear'),
                behaviour(.34,'call','rear','bayu'),behaviour(2.58,'idle','rear')),
               person('bayu',[pos(0,.36,14.2)],behaviour(0,'idle','rear'),behaviour(1.94,'look','right'))],
       focus='bayu',wind=.10,
       captions=[cap(.29,2.63,'Bayu, lewat sini. Jangan turun.',speaker='Sari',word_ts=[.29,.60,.91,1.52,1.89])]),
    dict(id='reverse',name='Bayu mendengar bunyi',world='dusun',duration=2.7,type='reverse',
       beat='Sudut balik melihat wajah Bayu. Ia menoleh setelah bunyi pertama, bukan sebelum.',
       camera=[cam(0,[1.80,1.61,17.11],[.37,.87,13.94],.69,.481),
               cam(2.7,[1.71,1.60,17.04],[.39,.87,14.01],.70,.481,'smooth')],
       actors=[person('sari',[pos(0,.02,9.15)],behaviour(0,'idle','front')),
               person('bayu',[pos(0,.36,14.2)],behaviour(0,'idle','front'),behaviour(1.17,'look','right'))],
       focus='bayu',wind=0.,captions=[cap(1.30,2.61,'Teh… itu bunyi apa?',speaker='Bayu')]),
    dict(id='bell_insert',name='Pita tetap diam',world='dusun',duration=3.35,type='insert',
       beat='Lonceng bergerak tanpa angin; pita biru pada tiang tetap diam sebagai bukti visual.',
       camera=[cam(0,[1.91,1.54,17.56],[1.19,1.53,19.1],.80,.464),
               cam(3.35,[1.78,1.55,17.64],[1.22,1.53,19.1],.83,.464,'smooth')],
       actors=[],focus='bell',wind=0.,cut='fade_to_black',
       captions=[cap(.57,2.80,'Pita itu tidak bergerak.')]),
]

def score_probe(dir):
    """Original illustrative insect bed and struck-metal fixture; never produces voices."""
    sf=24000; rng=np.random.default_rng(56804)
    def file(name,signal):
        q=np.clip(signal,-.99,.99)
        with wave.open(str(dir/name),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(sf);w.writeframes((q*32767).astype('<i2').tobytes())
    t=np.arange(round(12.85*sf))/sf
    base=rng.normal(0,1,t.size);smooth=np.convolve(base,np.ones(11)/11,mode='same')
    x=.016*smooth
    for i in range(22):
        on=i*.63+rng.uniform(0,.31);dt=t-on;d=max(.02,rng.uniform(.09,.23))
        gate=np.sin(np.clip(dt/d,0,1)*math.pi)**2
        x+=.016*gate*np.sin(t*math.tau*rng.uniform(2300,4390))
    x*=np.clip((9.2-t)/1.22,0,1)
    file('field_bed.wav',x)
    t=np.arange(round(1.4*sf))/sf
    b=np.zeros_like(t)
    for f,a,s in [(462,.34,4.6),(856,.27,6.3),(1288,.13,10.),(2109,.09,17.)]:
        b+=a*np.sin(t*math.tau*f)*np.exp(-t*s)
    b*=np.clip(t/.013,0,1)
    file('metal_bell.wav',b)

AUDIO=[
    dict(file='audio/field_bed.wav',role='ambience',start=0,duration=12.80,gain=-1,fade_in=.35),
    dict(file='audio/metal_bell.wav',role='fx',start=7.83,duration=1.40,gain=-8),
    dict(file='audio/metal_bell.wav',role='fx',start=9.82,duration=1.40,gain=-6),
    dict(file='audio/metal_bell.wav',role='fx',start=10.97,duration=1.40,gain=-12),
]

def demo(ep):
    ep.mkdir(parents=True,exist_ok=False)
    (ep/'audio').mkdir()
    write(ep/'project.json',json_read(ROOT/'configs/campaign.json'))
    write(ep/'cast.json',CAST);write(ep/'worlds.json',WORLD)
    write(ep/'treatment.json',dict(shots=S,audio=AUDIO))
    (ep/'story.md').write_text("""# Lonceng di Pematang
Sore habis hujan. Sari menyusul adiknya, Bayu, di antara petak sawah. Ia minta Bayu tetap di pematang. Bayu mendengar sesuatu di depan. Lonceng bambu di ujung jalan bergoyang, tetapi pita biru pada tiangnya tetap diam.

Aksi pertama punya fungsi ruang: benar-benar berjalan di jalur yang disebut. Jangan munculkan bayangan pengejar. Isyarat ancaman adalah bunyi dan perbedaan gerak dua properti, bukan suara atau adegan dari referensi.
""",encoding='utf-8')
    score_probe(ep/'audio')
