"""Two original, genuinely different sample productions using one screenplay contract."""
import argparse
import math
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.ghost import build_cast
from kampung.poses import Support
from kampung.world import World
from .demo import cam,pos,person,behaviour,cap
from .bilik_story import world as cabin
from .dressing_story import forest,k as prop


def card(id,description,history,trait,want,fear,vuln,conflict,voice,arc,other=None):
    out=dict(id=id,identity=description,background=history,trait=trait,want=want,fear=fear,
        vulnerability=vuln,conflict=conflict,voice=voice,arc=arc)
    if other:out['relationships']=[{'with':other[0],'dynamic':other[1]}]
    return out


def cast(id,name,shirt,hair='tie',height=1.62,face='tapered',age='adult'):
    return dict(id=id,name=name,rig='illustrated',height=height,build=1.,hair=hair,face_shape=face,
                garment='trousers',skin='#ae7d60',hair_color='#372f2e',shirt=shirt,bottom='#5d5657',
                portrait_age=age,brow_shape='straight')


def stand(id,x,z,heading,**acting):
    a=person(id,[pos(0,x,z)],behaviour(0,'idle',acting.pop('face','front')))
    a.update(heading=heading,contact='terrain')
    if acting:a['acting'].append(dict(face=a['acting'][0]['face'],**acting))
    return a


def take(w,id,name,s,t,actors,camera,focus=None,**opts):
    data=dict(world=w['id'],id=id,name=name,beat=name,type=s,duration=t,actors=actors,
              camera=camera,captions=[],**opts)
    if focus:data['focus']=focus
    return data


def beat(id,at,because,action,change,ch,shot,t,kind,target,**more):
    pt=more.pop('part',None);act=more.pop('activity',None);hold=more.pop('hold',.12)
    e=dict(kind=kind,id=target)
    if pt:e['part']=pt
    if act:e['activity']=act
    ev=dict(shot=shot,time=t,hold=hold,target=e,must_read=action)
    if kind=='prop':ev['min_size']=.021
    return dict(id=id,at=at,because=because,action=action,change=change,channel=ch,evidence=ev,**more)


def brief(title,premise,audience,theme,emotion,setting,perspective,goal,stakes,secs,genre,hook,structure,promise,ending,tags,endimg):
    return dict(title=title,premise=premise,audience=audience,theme=theme,emotion=emotion,setting=setting,
        perspective=perspective,goal=goal,stakes=stakes,duration_s=secs,genre=genre,hook=hook,
        structure=structure,promise=promise,ending=ending,tags=tags,ending_image=endimg)


def horor():
    w=forest();w['id']='jalur_sekat';w['ground'][0]['color']='#393e32'
    w['atmosphere'].update(mist=.21,moon_strength=.54,moon_yaw=-14)
    w['objects'].extend([
        prop('palang_simpul','authored',.72,9.67,parts=[
               dict(id='tiang',kind='box',color='#59483a',points=[[-.043,0.,-.04],[.043,1.31,.04]]),
               dict(id='pita',kind='polygon',color='#9e6d59',
                    points=[[-.144,1.17,-.067],[-.128,1.226,-.067],[-.063,1.189,-.067],
                            [0.,1.174,-.067],[.063,1.227,-.067],[.139,1.196,-.067],
                            [.099,1.147,-.067],[.039,1.118,-.067],[.083,1.011,-.067],
                            [.036,1.035,-.067],[-.005,1.103,-.067],[-.040,1.012,-.067],
                            [-.081,1.028,-.067],[-.055,1.111,-.067]]),
               dict(id='ikat',kind='polygon',color='#b28772',
                    points=[[-.042,1.120,-.073],[.034,1.125,-.073],
                            [.046,1.169,-.073],[-.016,1.182,-.073],[-.044,1.152,-.073]]),
               dict(id='palang',kind='box',color='#4e432f',points=[[.027,1.17,-.033],[.34,1.22,.035]])]),
        prop('lampu_sekat','practical',.99,9.67,height=1.12,radius=1.22,intensity=.61),
    ])
    gs,_=build_cast(dict(schema_version=1,ghosts=[
        dict(id='simpul',name='Bayang Penanda',preset='pocong',motion='still',height=1.73,
             role='Hanya muncul di sisi jalur yang ditandai; menguji apakah Dani tetap mengikuti batas lamanya.',
             face=dict(eyes='veiled',cover='half',mouth='downturned'),colors=dict(shirt='#bba89b',bottom='#926b59'))]))
    a=cast('dani','Dani','#5b746b','short_wave',1.71,'square')
    def dan(i=-.47,z=8.43):
        return stand('dani',i,z,16,face='rear',t=.46,act='look',glance=13.)
    vision=dict(id='simpul',heading=175.,path=[pos(0,.32,10.12)],acting=[dict(t=0.,act='idle',face='front',expression='hushed')])
    scenes=[
      take(w,'jalan','Jalur dan tiang saat malam','establish',2.07,[dan()],
            [cam(0,[-.79,1.48,5.81],[.07,1.17,9.68],.56,.45),cam(2.07,[-.58,1.50,5.91],[.07,1.17,9.68],.56,.45,'smooth')]),
      take(w,'pita','Simpul dua ekor, tanda yang dikenali Dani','insert',2.3,[],
            [cam(0,[.60,1.31,8.46],[.72,1.10,9.67],.61,.47)],'palang_simpul',focus_part='pita'),
      take(w,'penjaga','Tanda itu muncul di tempat yang salah','reveal',3.03,[vision],
            [cam(0,[-.43,1.43,7.92],[.36,1.11,10.12],.65,.46)],
            'simpul',direction=dict(intent='Show the wrong repetition of the knot and let it sit, rather than jolting toward the face.',
             emotion='suspense',angle='eye',size='medium',movement='locked',
             target=dict(kind='actor',id='simpul'),continuity='The spirit stays beyond the same marker; its body does not turn for this lens.')),
      take(w,'tidak_lewat','Dani tidak melanjutkan perjalanan','medium',3.13,[],
            [cam(0,[-1.71,1.51,7.82],[-.35,1.25,8.54],.45,.50)],'dani')
    ]
    last=stand('dani',-.47,8.43,16,face='rear')
    # Use an authored emotional held pose rather than an unsupported backwards walk.
    last['acting']+=[dict(t=.40,act='look',face='rear',glance=-17.)]
    scenes[-1]['name']='Dani menahan langkah dan melihat arah pulang'
    scenes[-1]['beat']='Pilih berhenti; alihkan perhatian ke jalan semula.'
    scenes[-1]['actors']=[last]
    lines=[]
    b1=beat('lampu_memanggil',0,[],'Jalur dan lampu menjadi batas yang bisa dikenali.',
       'Batas yang biasa kini terasa salah.','environment','jalan',.9,'world',w['id'],opens=['simpul_di_mana'])
    b2=beat('kenal_tanda',5,['lampu_memanggil'],'Lihat dua ujung pita dari dekat.',
       'Dani tahu ini simpul yang hanya ia buat di palang.','image','pita',1.0,'prop','palang_simpul',part='pita',
       set_up=['simpul_di_mana'],reveal=['tanda_tunggal'])
    b3=beat('bayang_pasangan',9,['kenal_tanda'],'Penonton melihat bentuk simpul yang serupa di batas.',
       'Dani tidak percaya rute itu aman untuk menyeberang.','image','penjaga',1.4,'actor','simpul',
       reveal=['ada_penjaga'],learn=[dict(actor='dani',fact='ada_penjaga',via='witness')],
       director_note='Hold the actual target’s shroud ornament, not a generic empty establishing shot.',
       closes=[dict(question='simpul_di_mana',outcome='Simpul itu bukan sekadar penanda jalan; pola yang sama ada pada sosok yang menunggu.')])
    b4=beat('putuskan_tidak',14,['bayang_pasangan'],'Dani tetap berhenti, tatapannya dialihkan kembali ke jalan.',
       'Ia memilih tidak melewati batas malam ini.','silence','tidak_lewat',1.63,'actor','dani',activity='look',
       choice='Tidak melewati batas sampai terang.',cost='Ia harus berjalan memutar untuk pulang.',
       relies_on=[dict(actor='dani',facts=['ada_penjaga'])],
       state=[dict(slot='rute_dani',before='jalur_sekat',after='mundur_ke_jalan_kebun')])
    script=dict(schema_version=1,
       brief=brief('Simpul di Palang','Dani menemukan penanda yang biasa ia pakai muncul lagi pada sosok lain.',
          'Penonton cerita misteri pendek','Batas yang tidak seharusnya diabaikan','Curiga lalu memilih mengalah',
          'Setapak dengan satu tiang kayu, satu rute yang dikenal.','Dari apa yang dilihat Dani.',
          'Tahu apakah tanda itu masih bisa diikuti.','Melangkah berarti menyusuri jalan yang tidak terbaca dalam gelap.',
          10.5,'horror','anomaly',['slow_burn','escalating_threat'],
          'Penanda yang benar punya pasangan di tempat yang salah.','unsettling',['horror','keraguan','petunjuk'],
          'Dani mengalihkan mata ke jalan semula; palang tidak dilewati.'),
       narration=dict(mode='none'),characters=[
         card('dani','Warga yang hafal jalur kebun.','Ia menandai palang sendiri agar mudah pulang saat gelap.',
             'Mendahulukan kebiasaan yang teruji.','Sampai rumah.','Tidak mengenali jalan yang biasa dipakai.',
             'Ia merasa harus membuktikan tangannya tidak salah menandai.','Ragu atas penglihatannya atau mengambil risiko.',
             'Kalimat pendek dan konkret; kali ini ia tak berkata apa pun.','Dari merasa tahu ke legawa untuk berhenti.'),
         card('simpul','Sosok terikat di batas.','Bentuknya menyerupai petunjuk yang tadi dikenal Dani.',
             'Diam dan tetap pada mark.','Menahan batas.','Tidak ditetapkan oleh cerita.','Batasnya hanya satu jalur.',
             'Tanda rute yang familiar sekarang mengarah padanya.','Tidak berbicara.','Tetap diam; perubahan terjadi pada Dani.')],
       questions=[dict(id='simpul_di_mana',kind='central',question='Apa yang membuat tanda yang biasa itu terasa salah?',ending='answer')],
       facts=[dict(id='tanda_tunggal',statement='Dani mengenali simpul pita yang ia pasang sendiri.',known_to=['dani'],audience=False),
              dict(id='ada_penjaga',statement='Sosok dengan simpul serupa berada di seberang palang.',known_to=[],audience=False)],
       states=[dict(id='rute_dani',kind='choice',initial='jalur_sekat')],
       scenes=[dict(id='sekat_malam',world=w['id'],clock=0,time_of_day='Malam selepas pulang dari kebun',
            cast=['dani','simpul'],objective='Mengerti tanda sebelum mengambil langkah berikutnya.',
            conflict='Jalur yang dikenal tampak tidak aman sejak sosok muncul.',emotion='Curiga, lalu menahan diri.',
            entry_cut='hard',shots=[s['id'] for s in scenes],beats=[b1,b2,b3,b4])], cues=lines)
    return [a,*gs],w,scenes,script,[]


def drama():
    w=cabin();w['id']='bilik_teh';w['dressing']=[];w['objects']=w['objects'][:1]+w['objects'][3:9]
    w['atmosphere'].update(mist=.14,moon_strength=0)
    def box(id,color,a,b):return dict(id=id,kind='box',color=color,points=[a,b])
    def cup(name,x,z,col,shadow,side):
        nn=10
        def around(j,y,r):return [x+r*math.cos(j*math.tau/nn),y,z+r*math.sin(j*math.tau/nn)]
        sides=[dict(id=f'{name}_sisi_{j}',kind='polygon',color=col if j<nn/2 else shadow,
                    points=[around(j,.73,.047),around(j+1,.73,.047),around(j+1,.840,.058),around(j,.840,.058)])
               for j in range(nn)]
        sides.append(dict(id=name,kind='polygon',color=col,
                          points=[around(j,.841,.058) for j in range(nn)]))
        sides.append(dict(id=f'{name}_teh',kind='polygon',color='#513a30',
                          points=[around(j,.846,.048) for j in range(nn)]))
        sides.append(dict(id=f'{name}_ganggang',kind='line',color=shadow,stroke=.013,
                    points=[[x+side*xx,y,z] for xx,y in ((.053,.826),(.077,.826),
                          (.090,.815),(.090,.793),(.078,.780),(.051,.777))]))
        return sides
    table=prop('meja_dua_cangkir','authored',1.30,12.48,parts=[
        box('atas','#9f7453',[-.38,.66,-.28],[.36,.73,.27]),
        box('kaki_kiri','#77563e',[-.34,0,-.22],[-.28,.66,-.16]),
        box('kaki_kanan','#77563e',[.23,0.,.13],[.29,.66,.19]),
        *cup('cangkir_kiri',-.162,-.105,'#78938b','#4f6965',-1),
        *cup('cangkir_kanan',.141,-.092,'#b5a184','#987e62',1)])
    bench=prop('bangku_anak','bench',-.64,13.45,dimensions=[.84,.40,.43],material='#8d674a',yaw=68.)
    w['objects'].extend([table,bench])
    x,z=Support.create(bench,World(w)).contact_mark
    words0='Yang kiri buat kamu. Masih anget.'
    words1='Kirain Ibu udah tidur.'
    def mira(go=False):
        a=stand('mira',x,z,112.)
        if go:a['acting'] += [behaviour(1.52,'sit_down','front','bangku_anak'),
                             behaviour(2.55,'seated','front','bangku_anak')]
        return a
    def ibu():
        return stand('ibu',.61,13.05,-75.,t=.60,act='look',glance=-5.)
    scenes=[
       take(w,'bilik','Rumah dari jalur sore','establish',2.10,[],
            [cam(0,[4.1,2.0,6.55],[.12,1.42,12.15],.54,.47),
             cam(2.1,[3.93,2.0,6.64],[.13,1.42,12.15],.54,.47,'smooth')]),
       take(w,'dua_cangkir','Dua cangkir, satu bangku yang kosong','insert',2.58,[],
            [cam(0,[.47,1.78,11.58],[1.36,1.51,12.49],.58,.48)],'meja_dua_cangkir',focus_part='cangkir_kiri'),
       take(w,'jawab_ibu','Ibu menggeser pandangan, bukan menjelaskan panjang','medium',3.86,[mira(),ibu()],
            [cam(0,[-.10,1.98,11.26],[.15,1.76,13.21],.49,.47)],'ibu'),
       take(w,'pilih_duduk','Mira menunda pulang; ia duduk','medium',4.45,[mira(True),ibu()],
            [cam(0,[.20,1.93,11.38],[-.26,1.60,13.26],.50,.47)],'mira')
    ]
    scenes[2]['captions']=[cap(.93,2.69,words0)]
    scenes[3]['captions']=[cap(.30,1.48,words1)]
    play=dict(kind='timing_only')
    cues=[
        dict(id='teh_untukmu',beat='jawaban',channel='dialogue',speaker='ibu',listener='mira',text=words0,display='caption',
             asserts=['teh_disimpan'],timing=dict(shot='jawab_ibu',start=.93,end=2.69),playback=dict(play,viseme_line='teh_untukmu'),
             delivery=dict(intent='Meminta anak tetap sebentar tanpa menyuruh langsung.',emotion='Hangat tapi biasa',
                     intensity=.28,pace='ordinary',volume='soft',pause_after=.48,emphasis=['kiri'],
                     eyes='Lirik Mira, bukan kamera.',subtext='Ibu menunggu kabarnya, bukan sekadar menaruh minum.',reaction='Mira berhenti.')),
        dict(id='belum_tidur',beat='duduk',channel='dialogue',speaker='mira',listener='ibu',text=words1,display='caption',
             timing=dict(shot='pilih_duduk',start=.30,end=1.48),playback=dict(play,viseme_line='belum_tidur'),
             delivery=dict(intent='Mengaku semula tidak berharap bertemu.',emotion='Lega, agak canggung',intensity=.31,
                     pace='quick',volume='soft',hesitation='Jawab sebentar sebelum membiarkan keheningan.',
                     gesture='Duduk setelah kalimat habis.',breath='Hembus kecil setelah duduk.',emphasis=['Kirain']))
    ]
    speech=[]
    for x,keys in zip(cues,[[(0.,'rest'),(.11,'wide'),(.27,'small'),(.46,'rest'),(.64,'round'),(.82,'closed'),
                            (1.04,'wide'),(1.24,'small'),(1.50,'open'),(1.65,'rest')],
                           [(0.,'rest'),(.11,'open'),(.24,'round'),(.39,'small'),(.56,'rest'),(.75,'round'),(.91,'wide'),(1.08,'rest')]]):
        speech.append(dict(id=x['id'],shot=x['timing']['shot'],speaker=x['speaker'],text=x['text'],
                           start=x['timing']['start'],end=x['timing']['end'],source='timing_only',
                           visemes=[dict(t=t,shape=s) for t,s in keys]))
    s1=beat('sampai_sore',0,[],'Bangunan dan jendela menegaskan ruang sebelum close-up.',
       'Penonton tahu dari mana Mira pulang.','environment','bilik',.88,'world',w['id'])
    s2=beat('cangkir_lebih',4,['sampai_sore'],'Cangkir yang berbeda diletakkan dekat satu bangku kosong.',
       'Mira tidak tahu apakah ia masih ditunggu.','image','dua_cangkir',.75,'prop','meja_dua_cangkir',
       part='cangkir_kiri',opens=['ibu_menunggu'],set_up=['ibu_menunggu'])
    s3=beat('jawaban',8,['cangkir_lebih'],'Ibu menoleh dan menyebut cangkir sebelah kiri.',
       'Mira tahu cangkir itu memang disiapkan untuknya.','dialogue','jawab_ibu',.90,'actor','ibu',
       reveal=['teh_disimpan'],learn=[{'actor':'mira','fact':'teh_disimpan','via':'told','from':'ibu'}],
       closes=[dict(question='ibu_menunggu',outcome='Ibu masih menunggu; ia menyimpan dan memanaskan lagi cangkir di kiri.')])
    s4=beat('duduk',12,['jawaban'],'Setelah menjawab sebentar, Mira benar-benar menetap di bangku.',
        'Waktu singgah berubah menjadi waktu bersama.','body','pilih_duduk',2.75,'actor','mira',activity='seated',
        relies_on=[dict(actor='mira',facts=['teh_disimpan'])],choice='Mira memilih duduk dan tidak buru-buru.',
        cost='Ia harus menunda urusan pulangnya sendiri.',
        state=[dict(slot='niat_mira',before='singgah',after='tinggal_sebentar')])
    script=dict(schema_version=1,
       brief=brief('Yang Kiri Buat Kamu','Mira berniat singgah saja sampai ia tahu Ibunya masih menyimpan teh untuknya.',
          'Penonton drama keseharian pendek','Perhatian tidak perlu diucapkan panjang','Canggung menjadi hangat',
          'Rumah bilik di pinggir kebun, sore cerah teduh.','Mira melihat jejak perhatian dari hal kecil.',
          'Menentukan apakah ia langsung pergi atau tinggal sebentar.','Jika pergi, ia melewatkan waktu sederhana dengan Ibu.',
          13.0,'drama','emotion',['setup_conflict_resolution'],'Dua cangkir mengubah makna sebuah singgah.','emotional',
          ['keluarga','subteks','keheningan'],'Mira duduk di bangku yang masih kosong tadi.'),
       narration=dict(mode='none'),characters=[
          card('mira','Anak yang singgah di rumah ibunya.','Sering datang telat; kali ini ia kira rumah sudah sepi.',
            'Cepat menutup canggung dengan urusan lain.','Pulang sebentar.','Membuat Ibu terpaksa menunggu.',
            'Ia jarang meminta waktu lebih lama secara langsung.','Jadwal pribadi melawan keinginan untuk ditemani.',
            'Santai: aku, udah; tidak ngotot melucu.','Dari berdiri siap pergi menjadi benar-benar duduk.',('ibu','Saling perhatian tetapi jarang disebut terang-terangan.')),
          card('ibu','Ibu yang masih menghangatkan satu cangkir.','Ia sengaja menaruh cangkir Mira di sisi kiri.',
            'Menunjukkan sayang dengan pekerjaan sehari-hari.','Mira bisa minum hangat.','Mira merasa disuruh.',
            'Tidak minta anak untuk lama-lama.','Ingin mengajak bicara tanpa memaksakan pertemuan.',
            'Pendek dan seperti di rumah: buat kamu, masih anget.','Dia tetap tenang; Mira yang memahami undangannya.',('mira','Menunggu tanpa menagih alasan.'))],
       questions=[dict(id='ibu_menunggu',kind='central',question='Apakah Ibu masih menunggu Mira?',ending='answer')],
       facts=[dict(id='teh_disimpan',statement='Cangkir kiri disiapkan Ibu untuk Mira.',known_to=['ibu'],audience=False)],
       states=[dict(id='niat_mira',kind='choice',initial='singgah')],
       scenes=[dict(id='bilik_sore',world=w['id'],clock=30,time_of_day='Sore selepas kebun',
           cast=['mira','ibu'],objective='Singgah tanpa membuat Ibu menunggu lagi.',
           conflict='Ingin cepat pergi tetapi disambut perhatian yang tidak ia duga.',emotion='Berjarak, lalu tenang.',
           shots=[s['id'] for s in scenes],entry_cut='hard',beats=[s1,s2,s3,s4])],cues=cues)
    return [cast('mira','Mira','#718783','tie',1.57),cast('ibu','Ibu Wardah','#997463','crop',1.55,'oval','older')],w,scenes,script,speech


def author(ep,kind,draft_only=False):
    cast_, w, shots,s, spoken={'horor':horor,'drama':drama}[kind]()
    if draft_only:
        for scene in s['scenes']:
            scene.pop('shots')
            for b in scene['beats']:b.pop('evidence')
        for cue in s['cues']:cue.pop('timing');cue.pop('playback')
        write(ep/'screenplay.json',s);return
    project=json_read(ROOT/'configs/campaign.json')
    project['palette']='rimba_night' if kind=='horor' else 'rimba_day'
    write(ep/'project.json',project)
    write(ep/'cast.json',cast_);write(ep/'worlds.json',[w]);write(ep/'treatment.json',dict(shots=shots,audio=[]))
    write(ep/'screenplay.json',s)
    if spoken:write(ep/'dialogue.json',dict(schema_version=1,lines=spoken))
    text='# '+s['brief']['title']+'\n\n'+s['brief']['premise']+'\n\n'
    text+='\n\n'.join(b['action']+' '+b['change'] for sc in s['scenes'] for b in sc['beats'])
    text+='\n\n'+'\n'.join('“'+x['text']+'”' for x in s['cues'])
    (ep/'story.md').write_text(text+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    p.add_argument('--kind',choices=['horor','drama'],required=True);p.add_argument('--draft',action='store_true')
    n=p.parse_args();ep=episode(n.episode)
    if not untouched_story(ep):
        raise ValueError('start the sample in a new local episode')
    author(ep,n.kind,n.draft)
if __name__=='__main__':main()
