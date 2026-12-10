"""Original opt-in rehearsal: the same sparse material rules, five story contexts."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from .demo import cam,cap,pos,person,behaviour

CAST=[dict(id='dara',name='Dara',height=1.59,build=.96,skin='#b98162',shirt='#54726b',
           bottom='#5d534e',hair='crop',hair_color='#3b332d',garment='trousers',rig='illustrated',face_shape='oval')]
def k(id,kind,x,z,**opts):return dict(id=id,kind=kind,at=[x,z],**opts)

def house(id,finish,yaw,why):
    h=k('rumah','stilt_house',0,12,dimensions=[4.7,4.18,2.42],elevation=.80,porch=1.04,
        stairs=dict(width=1.40,run=1.67,steps=5),yaw=yaw,wall='#a08b70',roof='#655649')
    decor=[dict(id='ruang',context='room',building='rumah',use='living',finish=finish,reason=why)]
    if finish=='ordinary':
        decor.append(dict(id='ambang',context='porch',building='rumah',use='entry',finish='ordinary',
                          reason='Pot dan tampah dikembalikan ke tepi setelah teras disapu.'))
    return dict(id=id,wind=.16,extent=64,atmosphere=dict(mist=.15,moon_strength=.45),
        objects=[h,k('pohon_lembah','tree',-5.,15.,height=7.8,spread=4.8,seed=205),
                 k('pohon_tepi','tree',5.9,17.,height=8.,spread=4.4,seed=482)],dressing=decor)

def forest():
    positions=[(-3.30,7.20,6.9,2.14,'bamboo'),(3.35,8.50,7.0,2.27,'bamboo'),
               (-3.82,10.2,8.2,3.16,'bamboo'),(3.62,11.95,8.9,3.80,'tree'),
               (1.85,16.6,9.6,4.2,'tree'),(-5.95,15.32,8.0,4.1,'tree'),
               (-4.74,18.2,9.1,3.92,'tree'),(5.03,20.28,8.2,3.42,'bamboo'),(-8.35,21.1,10.6,4.3,'bamboo'),
               (-2.0,17.3,7.3,3.32,'bamboo'),(2.47,21.4,7.02,3.14,'bamboo'),
               (-7.8,10.93,8.3,4.02,'tree'),(7.0,23.69,8.9,3.3,'tree'),(0.7,24.1,9,3.1,'bamboo')]
    return dict(id='jalur_bambu',wind=.34,extent=66,atmosphere=dict(mist=.26),
        paths=[dict(id='setapak',points=[[-.21,4.1],[0.,8.5],[.03,12.9],[.78,16.1]],width=1.18,rise=.025)],
        ground=[dict(id='tanah_rimbun',color='#748053',points=[[-11.,7.2],[9.,6.9],[10.,24.],[-12.,24.]])],
        objects=[k('tegakan_'+str(i),kind,x,z,height=h,spread=w,seed=212+4*i,stems=7 if kind=='bamboo' else 2)
                 for i,(x,z,h,w,kind) in enumerate(positions)],
        dressing=[dict(id='sisi_setapak',context='forest',habitat='bamboo',at=[0.18,8.18],yaw=0.,
                       reason='Serasah bambu di jalur yang teduh; pakis dan batu lembap bertahan di tepinya.')])

def locations():
    return [
        house('rumah_sederhana','modest',0.,'Keluarga duduk di tikar; keranjang ditaruh di tepi ruang dan kain tidak tergeletak di lantai.'),
        house('rumah_sehari','ordinary',0.,'Alas tamu mudah dibersihkan; simpan benda dalam lemari rendah dan gantung kain dekat dinding.'),
        house('rumah_rapi','refined',12.,'Ruang tamu dibuat lebih rapi dengan tepi tikar dijahit, satu peti berpanel, dan bingkai kecil.'),
        forest(),
    ]

def setup(world,d,start,end,*,lens=.49,ext=False,aim=0.):
    h=Deck.from_obj(world['objects'][0])
    at=lambda u:h.point(*u)
    if ext:
        q=(0.,1.33,-2.84)
    else:q=(aim,1.52,1.18)
    return [cam(0,at(start),at(q),lens,.46),cam(d,at(end),at(q),lens,.46,'smooth')]

def shot(id,world,typ,d,cams,why,actors=(),captions=(),**extra):
    return dict(id=id,world=world['id'],name=id.replace('_',' ').capitalize(),type=typ,duration=d,
                camera=cams,actors=list(actors),captions=list(captions),beat=why,**extra)

def shots(worlds):
    a,b,c,f=worlds; d=2.2
    front=shot('depan_teras',b,'establish',2.25,setup(b,2.25,(-1.74,1.86,-7.10),(-1.47,1.86,-6.99),lens=.445,ext=True),
          'Perkenalkan rumah, undakan dan pintu. Pot dan tampah terbaca di sisi, bukan di jalur masuk.')
    views=[]
    for idx,(id,world,name) in enumerate([('ruang_sederhana',a,'Alas anyaman, satu keranjang, dan kain yang sering dipakai.'),
                         ('ruang_sehari',b,'Alas dan tempat penyimpanan, dengan sumbu jalan tetap lapang.'),
                         ('ruang_lebih_rapi',c,'Sambungan peti, tepi tikar, dan satu bingkai sederhana.')]):
        x,aim=((-0.34,.04),(.48,-.10),(-.69,.22))[idx]
        views.append(shot(id,world,'wide',d,setup(world,d,(x,2.03,-1.91),(x+.15,2.06,-1.93),lens=.458,aim=aim),name))
    walking=person('dara',[pos(0,.02,10.45),pos(2.3,.20,12.15,'smooth')],behaviour(0,'walk','rear'))
    walking['contact']='terrain';walking['step_m']=.33
    woods=shot('setapak_bambu',f,'wide',2.30,[cam(0,[-.72,1.31,5.07],[.05,.82,11.1],.478,.455),
              cam(2.3,[-.48,1.35,5.22],[.20,.85,11.3],.482,.455,'smooth')],
              'Ikuti Dara pelan di jalur. Pakis dan serasah tetap menepi di bawah rumpun bambu.',
              [walking],[cap(.76,2.17,'Daunnya masih basah.')],focus='dara')
    return [front,*views,woods]

def author(ep,baseline=False):
    if not untouched_story(ep):
        raise ValueError('start from main.py init before authoring')
    project=json_read(ROOT/'configs/campaign.json'); project['palette']='rimba_day'
    worlds=locations(); frames=shots(worlds)
    if baseline:
        worlds=deepcopy(worlds)
        for w in worlds:w.pop('dressing')
    write(ep/'project.json',project);write(ep/'cast.json',CAST);write(ep/'worlds.json',worlds)
    write(ep/'treatment.json',dict(shots=frames,audio=[]))
    (ep/'story.md').write_text("""# Ambang yang Dipakai
Latihan perbandingan produksi: teras dan tiga ruang tamu dengan cara merawat benda yang berbeda, tanpa mengganti gaya dasar atau skala. Setapak membawa cerita keluar rumah: Dara hendak menemui orang yang meminjam tampah; ia melewati bambu yang belum kering.
""",encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--baseline',action='store_true')
    a=p.parse_args();author(episode(a.episode),a.baseline)
if __name__=='__main__':main()
