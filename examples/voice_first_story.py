"""A short authored listening rehearsal and intentionally bad narration alternatives."""
import argparse
from math import sin,tau
import struct
import wave

from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam,cap,pos,behaviour
from .screenplay_stories import card,cast,stand,beat,brief,take
from .narrative_rehearsals import beat as moment,scene
from .dressing_story import forest

FPS=24
LENGTHS=(60,65,63,92,94)
BAD={'whistle':('bersiul','siul','Lalu si Deni bersiul.'),
     'reply':('balasan','balas','Tiba-tiba ada yang menjawab dari semak-semak.'),
     'call':('nama_dipanggil','panggil','Tiba-tiba ada yang manggil dari luar.'),
     'recap':('bersiul','siul','Benar, Deni bersiul.'),
     'overlap':('bersiul','siul','Udah lama aku nggak pulang sore.')}

def _tone(path,replies,duration):
    # Only nonvoice sound-effect placeholders (whistle-like tones).
    rate=48000; values=[]
    for i in range(round(rate*duration)):
        t=i/rate
        gain=0.
        for start,length,hz,end in replies:
            q=(t-start)/length
            if 0.<q<1.:
                e=min(1.,q/.13,(1.-q)/.19)
                gain+=.20*e*sin(tau*length*(hz*q+.5*(end-hz)*q*q))
        values.append(round(max(-1.,min(1.,gain))*32767))
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','not compressed'))
        f.writeframes(struct.pack('<'+'h'*len(values),*values))

def author(ep,bad=None):
    w=forest();w['id']='jalur_pagar'
    w['atmosphere'].update(mist=.15,moon_strength=.30)
    deni=cast('deni','Deni','#947760','short_part',1.68,'square')
    samar=cast('samar','Suara Samar','#9c7668','tie',1.57,'oval','older')
    shapes=[
      ('jalan','Kenalkan jalan dengan pandangan Deni',[-2.48,1.68,4.73],[.12,1.24,8.36],'establish',None),
      ('siul','Deni bersiul, tubuh tetap di jalurnya',[1.97,1.88,6.32],[-.34,1.38,8.36],'medium',None),
      ('balas','Deni menoleh ketika bunyi kedua datang',[-1.77,1.84,7.21],[-.35,1.46,8.37],'medium',1.48),
      ('panggil','Deni mendengar orang yang belum terlihat',[.96,1.82,6.96],[-.40,1.40,8.31],'medium',1.76),
      ('diam','Tahan reaksi; baru beri konteks tentang pantangan',[-2.16,1.65,5.90],[-.25,1.30,8.42],'medium',None)]
    shots=[]
    for (key,label,eye,look,kind,reaction),frames in zip(shapes,LENGTHS):
        actor=stand('deni',-.42,8.43,153,**({'t':reaction,'act':'look','glance':12} if reaction else {}))
        if key=='jalan':
            actor.update(heading=0.,path=[pos(0,-.42,7.09),pos(2.39,-.42,8.43,'smooth')],
                         acting=[behaviour(0,'walk','rear'),behaviour(2.4,'idle','rear')])
        shots.append(take(w,key,label,kind,frames/FPS,[actor],[cam(0,eye,look,.48,.46)],'deni'))
    words='Deni...'
    shots[3]['captions']=[cap(1.55,2.46,words)]
    shots[2]['captions']=[cap(2.16,2.57,'Saha?')]
    br=brief('Dua Bunyi di Pagar','Deni mendengar balasan dari semak, tak mengenali sumber yang menyebut namanya, lalu memilih tidak maju.',
       'Penonton drama pendek','Bunyi mendahului penjelasan','Irit bicara dan ragu','Jalan kebun dekat rumah saat senja',
       'Tetap bersama Deni, jangan membocorkan sumbernya.','Mengenali mana orang yang ia dengar.','Jangan ikuti bunyi yang belum jelas.',
       sum(LENGTHS)/FPS,'drama','emotion',['setup_conflict_resolution'],
       'Dua arah suara membuat jalan biasa terasa berbeda.','emotional',['kampung','bunyi','pagar'],
       'Ia bertahan di tempat dan memilih mendengar.')
    b=[
      beat('pulang',0,[],'Tempat dan posisi Deni jelas sebelum bunyi.','Deni mengambil waktu sebelum mendekat.','environment','jalan',.68,'world',w['id']),
      beat('bersiul',3,['pulang'],'Biarkan siulan Deni terdengar tanpa didahului kata-kata.','Pejalan menunggu ada respons.','sound','siul',1.30,'actor','deni',
           reveal=['siul_deni'],sound_binding={'role':'fx','cue':0},opens=['respon']),
      beat('balasan',6,['bersiul'],'Bunyi pendek dari arah semak, kemudian tatapan beralih.','Deni tidak langsung yakin siapa yang menyahut.','sound','balas',1.50,'actor','deni',
           reveal=['jawab_semak'],sound_binding={'role':'fx','cue':1},set_up=['respon']),
      beat('nama_dipanggil',9,['balasan'],'Suara tanpa sumber terlihat menyebut Deni; kemudian tahan responsnya.','Ia tidak menemukan siapa pemilik suara itu.','dialogue','panggil',1.55,'actor','deni',
           reveal=['dipanggil_samar'],closes=[{'question':'respon','outcome':'Sumber belum terjawab. Deni punya alasan menunggu, bukan mengejar bunyi asing.'}]),
      beat('pantangan',13,['nama_dipanggil'],'Tahan jalur yang tidak dia masuki setelah mendengar panggilan.',
           'Narator memberi konteks kepercayaan kampung, bukan mengulang kejadian.','narration','diam',1.1,'actor','deni')]
    facts=[dict(id=k,statement=statement,known_to=['samar'] if k=='dipanggil_samar' else [],audience=False)
           for k,statement in (('siul_deni','Deni bersiul.'),('jawab_semak','Ada yang menjawab dari semak-semak.'),
               ('dipanggil_samar','Suara yang belum kelihatan sumbernya menyebut Deni.'))]
    takeoff=dict(id='panggil_deni',beat='nama_dipanggil',channel='dialogue',speaker='samar',listener='deni',
                 asserts=['dipanggil_samar'],text=words,display='caption',timing=dict(shot='panggil',start=1.55,end=2.46),
                 playback=dict(kind='timing_only'),delivery=dict(intent='Ucapkan namanya tanpa mengungkap sumber.',emotion='Biasa saja',intensity=.36,pace='ordinary',volume='normal'))
    context=dict(id='konteks_rumah',beat='pulang',channel='narration',speaker='deni',
         text='Waktu kecil, jalan ini hampir setiap sore aku lewati.',display='caption',timing=dict(shot='jalan',start=.16,end=2.35),
         playback=dict(kind='timing_only'),delivery=dict(intent='Ingat kebiasaan keluarga, bukan mengumumkan peristiwa.',emotion='Hening',
         intensity=.2,pace='ordinary',volume='soft'))
    shots[0]['captions']=[cap(.16,2.35,context['text'])]
    question=dict(id='saha',beat='balasan',channel='dialogue',speaker='deni',text='Saha?',display='caption',
                  timing=dict(shot='balas',start=2.16,end=2.57),playback=dict(kind='timing_only'),
                  delivery=dict(intent='Bertanya tanpa melangkah masuk.',emotion='Ragu',intensity=.21,pace='ordinary',volume='soft'))
    closing={**context,'id':'konteks_pantangan','beat':'pantangan',
             'text':'Di kampung kami, ada satu pantangan yang dulu selalu kuanggap cuma akal-akalan orang tua.',
             'timing':dict(shot='diam',start=.48,end=3.83)}
    shots[4]['captions']=[cap(.48,3.83,closing['text'])]
    cast_rows=[card(k,name,'Sudah sering melewati pagar.','Bicara seperlunya dan memperhatikan nada.',
          'Mengenali lawan bicara tanpa mengusik suasana.','Mengambil kesimpulan dari bunyi yang salah.','Tidak selalu berani bertanya.',
          'Bunyi malam belum memberi petunjuk lengkap.','Bahasa Indonesia sehari-hari.','Mulai dari ragu, lalu mau mendengar.')
          for k,name in (('deni','Deni, orang yang baru pulang.'),('samar','Sosok tanpa identitas yang belum terlihat.'))]
    scr=dict(schema_version=1,brief=br,narration=dict(mode='first_person',voice='deni'),
             characters=cast_rows,questions=[dict(id='respon',kind='central',question='Apakah bunyi balasan itu layak diikuti?',ending='answer')],
             facts=facts,states=[],scenes=[dict(id='menunggu',world=w['id'],clock=100.,time_of_day='petang di pinggir kampung',
                 cast=['deni','samar'],objective='Mengenali sumber bunyi.',conflict='Jawaban datang dari tempat yang tidak ia duga.',
                 emotion='Berhenti, waspada, kembali tenang.',shots=[s['id'] for s in shots],entry_cut='hard',beats=b)],
             cues=[context,question,takeoff,closing])
    n=dict(schema_version=1,language='id-ID',
      scenes=[scene('menunggu','Dengarkan bunyi sebelum menilai panggilannya.',
               [('deni','Tidak gegabah mendekati sumber suara.'),('samar','Menyebut nama Deni tanpa membuka identitas.')],
               'Posisi biasa di jalan sore.','Deni punya alasan menunggu dan mendengar.',
               'Akhiri pada reaksi, bukan daftar kejadian.','limited','deni')],
      beats=[moment('pulang','environment','Orientasikan tempat dan beri satu memori di luar gambar.','orientation'),
             moment('bersiul','sound','Siulan sendiri adalah peristiwa yang dialami secara langsung.','discovery',sound_facts=['siul_deni']),
             moment('balasan','sound','Balasan terdengar sebelum penonton membaca reaksi.','uncertainty',sound_facts=['jawab_semak']),
             moment('nama_dipanggil','offscreen_dialogue','Dengar nama dari luar bingkai sebelum respons. Jaga siapa sumbernya.','uncertainty'),
             moment('pantangan','narration','Setelah jeda, beri pengetahuan tentang kepercayaan kampung, bukan ringkasan aksi.','aftermath')],
      lines=[dict(id='konteks_rumah',placement='narrator',purpose='memory',adds='Kebiasaan pulang dan alasan yang tidak terlihat pada gambar.'),
             dict(id='saha',placement='onscreen',purpose='request',adds='Deni bertanya singkat setelah bunyi balasan tanpa tahu sumbernya.'),
             dict(id='panggil_deni',placement='offscreen',purpose='other_dialogue',adds='Sumber tak terlihat menyebut Deni tanpa mengumumkan identitas.'),
             dict(id='konteks_pantangan',placement='narrator',purpose='context',adds='Kepercayaan kampung dan keraguan lama. Tidak menyebut aksi atau siapa pemilik suara.')],
      voices=[dict(speaker='deni',identity='Orang yang mengingat kebiasaan keluarga.',register='Indonesia percakapan dengan kalimat singkat.'),
              dict(speaker='samar',identity='Sumber yang belum diketahui penonton.',register='Panggilan pendek, tanpa suara narator.')],
      first_experiences=[dict(beat='bersiul',source='sound',facts=['siul_deni'],literal=['Deni bersiul']),
                dict(beat='balasan',source='sound',facts=['jawab_semak'],literal=['menjawab dari semak-semak']),
                dict(beat='nama_dipanggil',source='dialogue',cue='panggil_deni',facts=['dipanggil_samar'],literal=['manggil dari luar'])])
    if bad:
        k,sk,line=BAD[bad]
        a,z=(1.90,2.59) if bad=='recap' else (.82,1.23) if bad=='overlap' else (.04,1.12)
        wrong={**context,'id':'kacau','beat':k,'text':line,'timing':dict(shot=sk,start=a,end=z)}
        scr['cues'].append(wrong)
        shot=next(s for s in shots if s['id']==sk);shot['captions'].append(cap(a,z,line));shot['captions'].sort(key=lambda x:x['start'])
        n['lines'].append(dict(id='kacau',placement='narrator',purpose='memory',adds='Sengaja salah untuk menguji bahwa penjaga narasi menolaknya.'))
    t1=LENGTHS[0]/FPS+1.20;t2=sum(LENGTHS[:2])/FPS+1.38
    _tone(ep/'audio/siul.wav',[(0,.41,810,1070)],.43)
    _tone(ep/'audio/balas.wav',[(0,.145,1015,865),(.21,.24,690,760)],.48)
    audio=[dict(file='audio/siul.wav',role='fx',start=t1,duration=.43,gain=-2),
           dict(file='audio/balas.wav',role='fx',start=t2,duration=.48,gain=-5)]
    project=json_read(ROOT/'configs/campaign.json');project.update(palette='rimba_day',fps=FPS,script_gate='cinematic')
    for name,val in [('project',project),('cast',[deni,samar]),('worlds',[w]),('treatment',dict(shots=shots,audio=audio)),('screenplay',scr),('narrative',n)]:
        write(ep/(name+'.json'),val)
    (ep/'story.md').write_text('# Dua Bunyi di Pagar\n\nUji bunyi asli sebelum reaksi atau narasi. Tidak ada suara manusia pada latihan ini.\n',
                              encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--bad',choices=BAD)
    a=p.parse_args();ep=episode(a.episode)
    if not untouched_story(ep):raise ValueError('start with a fresh episode created by main.py init')
    author(ep,a.bad)
