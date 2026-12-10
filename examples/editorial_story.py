"""Author two original editorial fixtures after using the standard init command."""
import argparse
import copy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam,pos,behaviour,person,cap

BELT=dict(id='pita_saku',kind='polygon',anchor='hip',color='#59918c',
          points=[[-.064,-.04],[.027,-.047],[.031,.115],[-.023,.101],[-.063,.126]],
          views=['front','right'])
CAST=[dict(id='mira',name='Mira',height=1.58,build=.88,skin='#bd9279',shirt='#a088ae',bottom='#716852',
           hair='tie',hair_color='#433438',garment='skirt',pattern='plain',parts=[BELT])]
PAPER='#dba65e'
def part(id,k,co,pts,**q):return dict(id=id,kind=k,color=co,points=pts,**q)
PARTS=[
    part('pasak','box','#58483b',[[-.055,0.,-.065],[.063,1.93,.075]]),
    part('cat_kayu','box','#8f7756',[[-.073,1.49,-.09],[.098,1.87,-.066]]),
    part('panah','polygon','#c3a476',[[-.50,1.49,-.105],[.25,1.49,-.102],[.24,1.38,-.103],
                      [.58,1.63,-.101],[.25,1.86,-.104],[.26,1.74,-.103],[-.50,1.74,-.106]],
         pivot=[.05,1.62,-.105],axis='z',
         turn=[{'t':0.,'deg':-13.},{'t':1.32,'deg':-13.},{'t':2.43,'deg':20.,'ease':'smooth'},
               {'t':3.46,'deg':4.,'ease':'smooth'},{'t':4.30,'deg':17.,'ease':'smooth'}]),
    part('simpul','box','#9e7a3e',[[.03,1.57,-.147],[.14,1.68,-.068]]),
    part('benang','line','#e6bc78',[[.08,1.62,-.135],[.53,1.83,.48],[.91,2.122,1.08],[1.98,2.88,2.44]],stroke=.024),
    part('bambu_tunggal','box','#767157',[[1.84,0.,2.48],[1.99,3.82,2.635]]),
    part('dahan','line','#726846',[[1.93,2.70,2.57],[2.36,3.18,2.57],[2.86,3.39,2.60]],stroke=.087),
    part('daun_sobek','polygon','#746953',[[2.23,3.15,2.56],[2.51,3.40,2.63],[2.60,3.41,2.69],[2.74,3.32,2.52],[2.61,3.25,2.50]]),
    part('layang','polygon',PAPER,[[1.99,3.56,2.44],[2.59,3.14,2.43],[1.98,2.44,2.44],[1.43,3.14,2.45]],
        anchor=[2.0,3.08,2.42]),
    part('kertas_kanan','polygon','#b98a60',[[1.99,3.56,2.407],[2.59,3.14,2.403],[1.98,2.44,2.405]]),
    part('rangka','line','#795544',[[1.99,3.52,2.37],[1.98,2.51,2.37]],stroke=.023),
    part('ekor','line','#a96c62',[[1.98,2.45,2.43],[1.84,2.32,2.43],[1.89,2.179,2.44],[1.73,2.018,2.46]],stroke=.046)
]
WORLD=[dict(id='simpang_bambu',extent=63,wind=.3,
    paths=[dict(id='jalan',points=[[-4,-4],[-2.0,5],[-.5,10],[-.15,13.9],[-2.8,16.5],[-8.5,23]],width=1.51,rise=.03),
           dict(id='cabang',points=[[-.04,13.9],[2.2,14.6],[5.8,15.2],[13,16.7]],width=1.26,rise=.03)],
    fields=[dict(id='petak_barat',bounds=[[-13,-2],[-2.5,15]],spacing=[.62,.61],plant_height=.26,seed=381),
            dict(id='petak_timur',bounds=[[3.0,-1.3],[20.,13.4]],spacing=[.53,.61],plant_height=.23,seed=231)],
    ground=[dict(id='tanah_simpang',points=[[-6.8,13.0],[-2.0,12.3],[1.75,13.47],[6.,14.4],[8.,17.5],[-2.8,23.3]],color='#796c50')],
    objects=[dict(id='rambu',kind='authored',at=[.83,14.5],yaw=0,anchor=[.05,1.62,-.1],parts=PARTS),
      dict(id='rumpun_kiri',kind='bamboo',at=[-4.3,17.6],height=7.4,spread=3.1,stems=7,seed=426),
      dict(id='rumpun_pinggir',kind='bamboo',at=[5.25,19.3],height=7.3,spread=3.7,stems=7,seed=83),
      dict(id='rumpun_jauh',kind='bamboo',at=[-2.5,26.],height=8.0,spread=4.9,stems=7,seed=277),
      dict(id='pohon_jauh',kind='tree',at=[7.7,28.],height=6.8,spread=5.1,stems=2,seed=162),
      dict(id='rumah_jauh',kind='house',at=[-7.1,27.5],dimensions=[3.6,2.7,2.2],wall='#ae8c77',roof='#81594e')])]
LINES=['Papan penunjuk ini biasanya diam.','Ada benang yang ikut menegang.','Layang-layang itu yang menarik panahnya.']
STORY="""# Panah yang Bergerak

Mira mau pulang sebelum gelap. Ia berhenti di simpang kecil.

Papan penunjuk ini biasanya diam.

Papan penunjuknya terangkat sedikit pada pasak, kemudian turun lagi. Mira mendekat tanpa mengambil jalan yang salah.

Ada benang yang ikut menegang.

Di ujung benang ada kertas yang tersangkut pada dahan. Kini ia tahu panah bukan pertanda untuk memilih jalan lain.

Layang-layang itu yang menarik panahnya.
"""
def insert_camera(good):
    return [cam(0,[.76,2.05,11.34],[2.83,2.84,16.95],.78,.464),
            cam(3.13,[.82,2.05,11.50],[2.83,2.86,16.95],.80,.465,'smooth')] if good else [
            cam(0,[-5.95,2.55,1.39],[2.8,2.83,16.94],.43,.464)]
def staged(good=False):
    s=[
      dict(id='simpang',name='Papan di belokan',world='simpang_bambu',duration=3.33,type='establish',
           beat='Tunjukkan geografi simpang sebelum arah papan berubah.',
           camera=[cam(0,[-3.7,2.04,4.9],[.58,1.04,15.3],.64,.48),
                   cam(3.33,[-3.2,2.03,5.14],[.58,1.04,15.3],.64,.48,'smooth')],
           actors=[person('mira',[pos(0,-.92,9.8),pos(.41,-.92,9.8),pos(3.01,-.42,12.55,'smooth')],
                      behaviour(0,'walk','rear'),behaviour(3.12,'look','right'))],
           focus='rambu',focus_part='panah',captions=[cap(.70,3.21,LINES[0])]),
      dict(id='benang',name='Ikuti benang',world='simpang_bambu',duration=2.7,type='medium',
           beat='Perlihatkan simpul dan arah benang, lalu potong mengikuti arahnya.',
           camera=[cam(0,[-.42,1.48,10.47],[1.34,1.55,15.1],.74,.45),
                   cam(2.7,[-.39,1.50,10.58],[1.50,1.80,15.43],.73,.46,'smooth')],
           actors=[person('mira',[pos(0,-.42,12.55)],behaviour(0,'look','front'),behaviour(.82,'point','right','rambu'))],
           focus='rambu',focus_part='benang',captions=[cap(.38,2.61,LINES[1])]),
      dict(id='layang',name='Sumber tarikan',world='simpang_bambu',duration=3.13,type='insert',
           beat='Pecahkan pertanyaan dengan bentuk layang yang benar-benar terlihat di ujung benang.',
           camera=insert_camera(good),actors=[],focus='rambu',focus_part='layang',
           captions=[cap(.60,2.99,LINES[2])])]
    return s
def spec(id,stage,intent,change,because,line,shot,t,target,what,minimum,answers=None):
    x=dict(id=id,stage=stage,intent=intent,change=change,because=because,line=line,
           evidence=dict(shot=shot,time=t,hold=.34,target=target,must_read=what,min_size=minimum))
    if answers:x['answers']=answers
    return x
def ed():
    return dict(schema_version=1,title='Panah yang Bergerak',tags=['pematang','petunjuk','papan'],
       goal='Mira ingin menemukan arah pulang dari simpang bambu.',stakes='Salah berbelok membuat Mira makin jauh saat langit gelap.',
       question='Kenapa papan petunjuk bergeser sendiri?',ending_image='Kertas layang dan benang tersangkut dalam satu bidang.',
       beats=[
       spec('belok','hook','Buat arah lama terbaca lalu bergeser.','Penunjuk tidak lagi dipercaya.',[],
          dict(mode='narration',text=LINES[0],start=.70,end=3.21),'simpang',1.80,
          dict(kind='prop',id='rambu',part='panah'),'Bentuk panah dan pangkalnya terlihat pada papan.',.032),
       spec('tarik','escalation','Telusuri bukti fisik, bukan ketakutan kosong.','Mira tahu papan tertambat benang.',['belok'],
          dict(mode='narration',text=LINES[1],start=.38,end=2.61),'benang',1.09,
          dict(kind='prop',id='rambu',part='benang'),'Benang mengarah dari pangkal papan menuju dahan.',.065),
       spec('kertas','payoff','Lihat sumber tarikan pada ujung benang.','Mira tahu bukan petunjuk yang meminta ia berbelok.',['tarik'],
          dict(mode='narration',text=LINES[2],start=.60,end=2.99),'layang',1.41,
          dict(kind='prop',id='rambu',part='layang'),'Bentuk layang-layang bersudut dan ekornya terbaca pada dahan.',.080,['belok'])])
def seed(ep,followup=False):
    if not ep.is_dir() or (ep/'editorial.json').exists():raise ValueError('use an unused episode created by main.py init')
    if not untouched_story(ep):
        raise ValueError('example will not replace an edited episode')
    q=ed(); story=STORY; cast=copy.deepcopy(CAST);worlds=copy.deepcopy(WORLD);scenes=staged(followup)
    if followup:
        # A separate, quieter inspection story with distinct marks and a constructed device.
        q.update(title='Kain di Pos Hujan',goal='Nia mencari tempat menjemur surat.',stakes='Kertas bisa rusak sebelum sampai.',
             question='Dari mana tetesan baru tiba di pos kering?',ending_image='Tepi kain di pos menahan aliran dari atap.',
             tags=['petunjuk','pematang','hujan'])
        cast[0].update(name='Nia',height=1.65,shirt='#a68870',bottom='#73667d',hair='long')
        site=worlds[0];site['id']='pos_hujan'
        target=site['objects'][0];target['at']=[.83,14.5]
        target['parts']=[
          part('tiang','box','#826749',[[-.15,0.,0.],[.16,3.49,.25]]),
          part('tepi_atap','box','#816151',[[-.51,2.73,.02],[2.58,3.02,2.61]]),
          part('palang','box','#6f5144',[[-.44,1.55,-.12],[.80,1.73,-.07]]),
          part('benang','line','#b0c6bd',[[.12,1.7,-.11],[.65,2.08,.6],[2.06,3.12,2.40]],stroke=.048),
          part('kain','polygon','#458e96',[[1.49,3.40,2.40],[2.53,3.29,2.40],[2.51,2.64,2.40],[1.70,2.49,2.40]]),
        ]
        text=['Posnya kering meski suratku lembap.','Satu garis air turun ke palang.','Airnya menetes dari kain yang menjuntai.']
        story='# Kain di Pos Hujan\nNia mencari tempat kering untuk surat.\n\n'+'\n\n'.join(text)+'\n'
        targets=['palang','benang','kain']
        changes=['Nia belum tahu kenapa ada air di dalam.','Nia bisa mengikuti arah tetesan.','Nia menjauhkan surat dari ujung kain.']
        intents=['Perkenalkan pos yang tampak kering.','Tunjukkan aliran yang mengarah ke sumber.','Bedakan kain basah dari atap kayu.']
        reads=['Palang di pos terlihat.','Garis tetesan terbaca.','Ujung kain terlihat di tepi atap.']
        for i,(b,s) in enumerate(zip(q['beats'],scenes)):
            b['line']['text']=text[i];b['evidence']['target']['part']=targets[i]
            b['intent']=intents[i];b['change']=changes[i];b['evidence']['must_read']=reads[i]
            s['world']=site['id'];s['captions'][0]['text']=text[i];s['beat']=intents[i];s['focus_part']=targets[i]
        scenes[0]['name']='Tempat berteduh';scenes[1]['name']='Garis air di palang';scenes[2]['name']='Ujung kain'
    write(ep/'cast.json',cast);write(ep/'worlds.json',worlds);write(ep/'treatment.json',dict(shots=scenes,audio=[]))
    write(ep/'editorial.json',q);(ep/'story.md').write_text(story,encoding='utf-8')
def fix(ep):
    d=json_read(ep/'treatment.json')
    insert=d['shots'][-1]
    if insert['id']!='layang' or insert['camera']!=insert_camera(False):
        raise ValueError('camera no longer matches the deliberately underframed demo')
    insert['camera']=insert_camera(True)
    write(ep/'treatment.json',d)
def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    p.add_argument('--mode',choices=('draft','fix','followup'),default='draft');a=p.parse_args()
    ep=episode(a.episode)
    if a.mode=='fix':fix(ep)
    else:seed(ep,a.mode=='followup')
if __name__=='__main__':main()
