"""Original safe exterior/interior/daylight demonstration for the new Rimba look."""
import argparse
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam,pos,behaviour,person,cap

CAST=[
  dict(id='lira',name='Lira',height=1.58,build=.91,skin='#be966e',shirt='#a78988',bottom='#56625f',
     hair='tie',hair_color='#37342f',garment='skirt',pattern='weave',rig='illustrated',face_shape='oval',parts=[
     dict(id='jalur_saku',kind='polygon',color='#c0a370',anchor='hip',points=[[-.076,.031],[-.052,.029],
          [-.044,.126],[-.066,.137]],views=['front','left','right'])]),
  dict(id='uma',name='Uma',height=1.62,build=1.05,skin='#b29572',shirt='#7d8869',bottom='#755f4f',
       hair='crop',hair_color='#57564d',garment='trousers',pattern='dots',rig='illustrated',face_shape='tapered'),
]
def kind(id,k,at,**x): return dict(id=id,kind=k,at=at,**x)
def panel(id,k,color,points):return dict(id=id,kind=k,color=color,points=points)
HUT=kind('rumah_papan','stilt_house',[.72,14.0],dimensions=[4.34,3.70,2.36],elevation=.99,porch=.92,
    stairs=dict(width=1.19,run=1.92,steps=6),yaw=0,)
scenery=[
 HUT,kind('pelita_teras','practical',[1.91,11.80],height=1.21,intensity=.81,radius=2.25),
 kind('pelita_dalam','practical',[-.52,14.82],height=.84,intensity=.67,radius=.90),
 kind('meja','authored',[-.56,14.84],parts=[
  panel('atas_meja','box','#7d644c',[[-.37,.618,-.20],[.36,.698,.21]]),
  panel('kaki_depan','box','#624b39',[[-.29,0.,-.16],[-.23,.623,-.086]]),
  panel('kaki_kiri','box','#5d483b',[[.26,0,.114],[.322,.623,.18]]),
  panel('alas_pelita','box','#9a825e',[[-.14,.70,-.125],[.17,.745,.12]])]),
 kind('lumbung','stilt_house',[-7.75,24.6],dimensions=[3.99,3.24,2.04],elevation=.78,porch=.64,
      stairs=dict(width=.89,run=1.45,steps=5),yaw=13.),
 kind('ponok','house',[8.05,25.9],dimensions=[4.1,2.88,2.48],roof='#625749',wall='#9d876a'),
]
for i,(x,z,h,sp,k) in enumerate([
 (-5.8,11.3,7.9,4.4,'tree'),(-7.5,17.2,9.2,4.6,'tree'),(-8.2,22.7,7.2,3.6,'tree'),
 (5.9,14.7,8.5,3.1,'bamboo'),(7.7,20.7,7.4,4.3,'tree'),(3.8,23.9,9.3,5.1,'tree'),
 (-4.7,25.7,8.1,4.1,'bamboo'),(-11.4,27.1,8.4,5.2,'tree'),(11.3,24.7,8.2,4.5,'tree'),
 (-8.,8.7,7.,4.3,'tree'),(7.0,9.5,7.9,3.72,'bamboo'),(-15.3,12.,8.7,4.3,'tree'),
 (9.7,15.8,6.6,3.9,'tree'),(-3.1,29.,9.0,5.5,'tree'),(3.4,35.5,9.8,5.0,'tree'),
 (8.8,36.,11.4,5.4,'tree'),(-12.4,37.,11.1,5.2,'tree'),
]):
 scenery.append(kind('pohon_'+str(i),k,[x,z],height=h,spread=sp,seed=781+i,
     stems=5+(i%3) if k=='bamboo' else 2))
WORLD=[dict(id='pelataran_papan',extent=73,wind=.21,
 atmosphere=dict(mist=.62,moon_yaw=27.,moon_elevation=22.,moon_strength=.91),
 paths=[dict(id='jalan_depan',points=[[-6.,-1.],[-2.6,4],[-.15,7.7],[.72,9.3]],width=1.34,rise=.037)],
 fields=[dict(id='tumbuhan_pinggir',bounds=[[4.,3.],[16.,16.]],spacing=[.87,.86],plant_height=.33,seed=86),
         dict(id='tanaman_kiri',bounds=[[-13.,1.],[-5.,13.]],spacing=[.99,.89],plant_height=.28,seed=480)],
 ground=[dict(id='pekarangan',points=[[-6.7,6.7],[5.6,7.1],[8.6,17.9],[-7.5,18.4]])],objects=scenery)]
def walker(keys,*a):
    q=person('lira',keys,*a);q.update(contact='terrain',step_m=.318);return q
def facing_event(t,act,face,**opts):
    return dict(t=t,act=act,face=face,**opts)

def body(a,heading):
    a['heading']=heading
    return a

def shot(id,name,d,palette,typ,cams,actors,note,caprows,focus=None):
    q=dict(id=id,name=name,world='pelataran_papan',duration=d,palette=palette,type=typ,camera=cams,actors=actors,
           beat=note,captions=caprows)
    if focus:q['focus']=focus
    return q
def shots(new=True):
    N,D=('rimba_night','rimba_day') if new else ('magrib','late_dusk')
    return [
       shot('halaman','Bulan di pelataran',3.42,N,'establish',
            [cam(0,[-4.58,2.00,4.46],[.86,1.36,14.1],.69,.479),
             cam(3.42,[-4.19,1.99,4.51],[.84,1.37,14.1],.695,.479,'smooth')],
            [],'Perlihatkan tempat, kolong dan pelita kecil sebelum memperlihatkan tokoh.',
            [cap(.86,3.24,'Pelita di teras masih menyala.',word_ts=[.86,1.00,1.28,1.57,1.94])],'rumah_papan'),
       shot('menaik','Naik tangga teras',4.06,N,'medium',
            [cam(0,[3.83,1.52,7.39],[.76,1.29,10.97],.60,.477),
             cam(4.06,[3.73,1.59,7.53],[.76,1.43,11.01],.61,.479,'smooth')],
            [walker([pos(0,.72,8.55),pos(.34,.72,8.71,'smooth'),pos(3.59,.72,11.95,'smooth'),pos(4.0,.72,12.42,'smooth')],
                    behaviour(0,'walk','right'))],
            'Lira menaiki undakan, napas tertahan, tidak melompati elevasi.',[cap(1.04,3.16,'Lira naik tanpa memanggil.')],'lira'),
       shot('dalam','Uma di balik pintu',2.71,N,'medium',
            [cam(0,[2.21,1.99,12.45],[-.16,1.86,14.27],.55,.466)],
            [body(person('uma',[pos(0,-.45,14.98)],behaviour(0,'look','front'),behaviour(.96,'call','front','lira')),151.0),
             walker([pos(0,.72,12.42),pos(1.18,.60,13.06,'smooth')],
                    behaviour(0,'walk','rear'),facing_event(1.36,'look','rear',glance=-16.0),
                    facing_event(1.62,'turn','rear',turn_to=-29.0,turn_seconds=.82))],
            'Kayu mengurung ruang. Pelita sederhana menunggu di meja tanpa ekspor interior. ',
            [cap(.99,2.59,'Udah siap. Kita tunggu pagi.',speaker='Uma')],'uma'),
       dict(**shot('pagi','Sinar di tepi pelataran',3.64,D,'wide',
            [cam(0,[-2.84,1.59,6.55],[.78,1.36,13.10],.64,.486),
             cam(3.64,[-3.32,1.63,6.76],[.82,1.32,13.00],.65,.486,'smooth')],
            [walker([pos(0,-.89,8.52),pos(1.38,-.71,9.07,'smooth')],behaviour(0,'walk','right'),
                    facing_event(1.43,'look','right',glance=-22.0),
                    facing_event(1.76,'turn','right',turn_to=-140.0,turn_seconds=1.34)),
             body(person('uma',[pos(0,.82,11.89)],behaviour(0,'idle','front'),behaviour(1.28,'call','front','lira')),-149.0)],
            'Cut waktu ke pagi. Rumah sama, bahan dan arah cahaya berubah; bukan set baru.',
            [cap(.69,3.40,'Paginya, mereka berangkat bersama.')]),
            continuity_reason='Cut malam ke pagi melewatkan perjalanan turun ke halaman.')
    ]
def author(ep,new=True):
    if not ep.is_dir() or not untouched_story(ep):
        raise ValueError("use a fresh episode made with main.py init")
    project=json_read(ROOT/'configs/campaign.json')
    project['palette']='rimba_night' if new else 'magrib'
    write(ep/'project.json',project);write(ep/'cast.json',CAST);write(ep/'worlds.json',WORLD)
    write(ep/'treatment.json',dict(shots=shots(new),audio=[]))
    (ep/'story.md').write_text("""# Pelita Sebelum Pagi
Pelita di teras masih menyala.

Lira naik tanpa memanggil. Di dalam, Uma menunggu di samping meja, menjaga pelita sederhana agar Lira tidak pulang ke rumah yang gelap. Ia menyambut Lira.

“Udah siap. Kita tunggu pagi.”

Paginya, mereka berangkat bersama.
""",encoding='utf-8')
def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--baseline-palette',action='store_true');opts=p.parse_args()
    author(episode(opts.episode),not opts.baseline_palette)
if __name__=='__main__':main()
