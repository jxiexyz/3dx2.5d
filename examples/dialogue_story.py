"""Silent, deliberately authored timing sample. No voice generation or sample voice."""
import argparse
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cap,cam,person,behaviour,pos

BLUEPRINT=dict(schema_version=1,people=[
    dict(id='raka',name='Raka',role='Tokoh utama: pemuda yang bertanya tentang pelita sebelum meneruskan jalannya.',stage='dewasa',
         height=1.69,build='sedang',build_value=1.03,complexion='hangat_terang',outfit='harian',
         hair='short_part',hair_tint='arang',face_shape='square',brow_shape='straight',
         colors=dict(shirt='#637e79',bottom='#555967'),pattern='plain'),
    dict(id='bu_ranti',name='Bu Ranti',role='Ia menyimpan penerang untuk orang yang pulang terakhir.',stage='sepuh',
         height=1.52,build='kokoh',complexion='sawo_hangat',outfit='tamu',hair='crop',
         hair_tint='uban_campur',face_shape='round',colors=dict(shirt='#9c716b'),pattern='plain'),
    dict(id='iwan',name='Iwan',role='Pemuda yang membuka kios pagi. Contoh figuran; tidak tampil di latihan dialog.',stage='dewasa',
         height=1.73,build='ringan',complexion='cokelat_dalam',outfit='kerja_luar',
         hair='short_wave',hair_tint='cokelat',face_shape='tapered',brow_shape='arched',
         garment='trousers',colors=dict(shirt='#9a9564',bottom='#52504c')),
])

def create_world():
    from .bilik_story import world
    w=world()
    w['id']='teras_senja';w['extent']=70
    w['objects']=[o for o in w['objects'] if o['kind']!='practical']
    w['objects'].append(dict(id='pelita_teras',kind='practical',at=[1.33,10.15],height=1.28,radius=1.27,intensity=.68))
    return w

def mark(who,x,z,h,look=None):
    a=person(who,[pos(0,x,z)],behaviour(0,'idle','front'))
    if look:a['acting'].append(dict(t=look,act='look',face='front',glance=9 if x<0 else -9))
    a.update(heading=h,contact='terrain')
    return a

def shot(id,campts,name,d,who,text,which,act):
    return dict(id=id,world='teras_senja',name=name,type=which,duration=d,palette='rimba_day',
                camera=campts,beat=act,actors=[mark('raka',-.54,8.00,131.,1.38),
                   mark('bu_ranti',.53,8.06,-133.,1.08)],
                focus=who,captions=[cap(.48,d-.21,text,speaker='Raka' if who=='raka' else 'Bu Ranti')])

def chapters():
    a=shot('tanya',[cam(0,[.01,1.66,5.36],[.0,1.14,8.21],.63,.46),
                    cam(3.10,[.08,1.64,5.43],[.0,1.13,8.20],.633,.46,'smooth')],
           'Tanya soal pelita',3.10,'raka','Bu, lampunya masih nyala?', 'wide',
           'Raka bertanya pelan. Bu Ranti diam dan melirik sedikit; ia tidak meniru mulut Raka.')
    b=shot('jawab',[cam(0,[-.32,1.60,5.73],[.10,1.28,8.04],.74,.46)],
           'Balasan Bu Ranti',2.90,'bu_ranti','Iya. Biar jalanmu kelihatan.', 'medium',
           'Bu Ranti menjawab. Pertahankan jeda setelah “Iya”. Raka mendengarkan.')
    return [a,b]

def dialect(id,shot,speaker,text,start,end,keys):
    return dict(id=id,shot=shot,speaker=speaker,text=text,start=start,end=end,source='timing_only',
                visemes=[dict(t=t,shape=s) for t,s in keys])
DIALOGUE=dict(schema_version=1,lines=[
 dialect('raka_tanya','tanya','raka','Bu, lampunya masih nyala?',.61,2.67,[
    (0.,'closed'),(.08,'round'),(.22,'rest'),(.37,'wide'),(.49,'closed'),(.62,'round'),
    (.79,'open'),(.99,'closed'),(1.12,'open'),(1.27,'wide'),(1.47,'rest'),
    (1.58,'small'),(1.68,'open'),(1.80,'wide'),(1.91,'open'),(1.99,'rest')]),
 dialect('ranti_jawab','jawab','bu_ranti','Iya. Biar jalanmu kelihatan.',.53,2.62,[
    (0.,'wide'),(.11,'open'),(.22,'rest'),(.46,'closed'),(.53,'wide'),
    (.68,'open'),(.85,'small'),(.95,'open'),(1.08,'closed'),(1.20,'round'),
    (1.37,'rest'),(1.50,'small'),(1.60,'wide'),(1.73,'open'),(1.92,'teeth'),(2.01,'rest')]),
])

def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_day'
    write(ep/'project.json',p);write(ep/'worlds.json',[create_world()])
    write(ep/'treatment.json',dict(shots=chapters(),audio=[]))
    write(ep/'npc.json',BLUEPRINT);write(ep/'dialogue.json',DIALOGUE)
    (ep/'story.md').write_text('''# Pelita untuk Pulang
Di kaki teras, Raka memastikan pelita masih menyala sebelum menuruni jalan kampung. Bu Ranti menjaganya supaya Raka tidak pulang dalam gelap.
“Bu, lampunya masih nyala?”
“Iya. Biar jalanmu kelihatan.”
Ini contoh timing visual senyap, bukan rekaman dialog atau fonem yang dianalisis.
''',encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))
if __name__=='__main__':main()
