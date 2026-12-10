"""An original silent-acting rehearsal with a real non-voice recording and one prop."""
import argparse
import math
import wave
from array import array
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam
from .screenplay_stories import beat,brief,card,cast,stand,take

def box(id,co,a,b):return dict(id=id,kind='box',color=co,points=[a,b])

def prop(id,where,parts,**kw):return dict(kind='authored',id=id,at=where,parts=parts,**kw)

def fx(file):
    """Purpose-made metal taps, never a voice or voice substitute."""
    with wave.open(str(file),'wb') as f:
        f.setparams((1,2,48000,0,'NONE','not compressed'))
        S=48000
        starts=(.12,.64,1.15,1.35,1.84,2.27,2.73,3.09,3.65,4.12,4.43)
        a=array('h')
        for i in range(round(4.95*S)):
            t=i/S
            y=0.
            for k,q in enumerate(starts):
                age=t-q
                if 0<=age<.68:
                    impact=min(1.,age/.009)*math.exp(-age*(7.1+(k%3)*.93))
                    y+=impact*(math.sin(age*math.tau*(381.+k%3*3))*.42+math.sin(age*math.tau*614.)*.23+
                       math.sin(age*math.tau*971.)*.11)
            low=math.sin(t*math.tau*117.9)*.035+math.sin(t*math.tau*182.1)*.023
            envelope=min(1.,t/.14,(4.95-t)/.22)
            a.append(round((low+y)*envelope*11650))
        f.writeframes(a.tobytes())

def fixture():
    w=dict(id='pos_air',extent=45,wind=.08,atmosphere=dict(mist=.18,moon_yaw=26,moon_strength=.28),
      paths=[dict(id='akses',points=[[-.40,1.2],[-.16,3.7],[.1,6.2],[1.5,9.2]],width=2.25,rise=.0)],
      setting=dict(context='custom',landmark='meja_dok',cues=['pipa_rel']),
      objects=[
        dict(id='pos_jauh',kind='house',at=[4.35,12.0],dimensions=[3.2,2.3,2.3],rise=.12,
             wall='#827f68',roof='#58534b'),
        *[dict(id=f'batang_{i}',kind='tree',at=at,height=height,spread=2.8,stems=2,seed=88+i)
          for i,(at,height) in enumerate([([-3.,9.0],7.2),([3.3,10.5],6.1),([-5.,13.],7.7),([.24,13.6],7.3)])],
        prop('meja_dok',[0.,6.28],[
            box('atas','#786a54',[-.44,.743,-.22],[.44,.82,.22]),
            box('kiri','#443b30',[-.37,.02,-.16],[-.29,.752,.14]),
            box('kanan','#443b30',[.29,.02,-.16],[.37,.752,.14])]),
        prop('lampu_genggam',[0.,6.3],[
            box('alas','#5b483e',[-.119,0,-.081],[.119,.034,.081]),
            box('kaca','#d2a868',[-.094,.033,-.061],[.094,.146,.061]),
            box('tutup','#53686a',[-.106,.146,-.068],[.106,.172,.068]),
            box('pegangan','#303b46',[-.12,.205,-.019],[.12,.235,.019]),
            box('tangkai_l','#45434a',[-.10,.167,-.022],[-.075,.212,.022]),
            box('tangkai_r','#45434a',[.075,.167,-.022],[.10,.212,.022])],anchor=[0,.11,0]),
        prop('pipa_rel',[1.95,8.06],[
            box('post','#534d42',[-.11,0,-.10],[.11,1.35,.10]),
            box('rail','#625844',[-.43,.73,-.08],[.44,.83,.08]),
            dict(id='plat',kind='box',color='#9ca086',points=[[.13,.79,-.12],[.37,1.09,-.084]],
                 anchor=[.25,.91,-.12],pivot=[.23,1.07,-.10],axis='z',turn=[
                   dict(t=0.,deg=0),dict(t=4.7,deg=0),dict(t=4.93,deg=15,ease='smooth'),
                   dict(t=5.12,deg=-10,ease='smooth'),dict(t=5.39,deg=12,ease='smooth'),
                   dict(t=5.59,deg=0,ease='smooth')])],anchor=[.25,.92,-.10]),
        dict(id='pelita_pos',kind='practical',at=[-.81,6.47],height=1.50,radius=1.75,intensity=.35)])
    people=[cast('lila','Lila','#677d78','tie',1.55,'oval'),cast('bima','Bima','#955f48','short_part',1.64,'square')]
    def figures(reaction=False):
        a=stand('lila',-.33,5.96,10.)
        if reaction:a['acting'].append(dict(t=1.21,act='look',face='front',glance=17.))
        return [a,stand('bima',.34,5.98,-9.)]
    wide=figures(True)
    # Keep the listener, not the supposed source, in the establishing image.
    wide=wide[:1]
    shots=[
        take(w,'tahan','Lila stops as metal sounds from outside the frame','establish',2.2,wide,
             [cam(0,[-1.32,1.77,3.74],[.12,1.17,6.20],.54,.47)],'lila'),
        take(w,'balik','A reverse shows the other person and the same lamp','reverse',2.5,figures(),
             [cam(0,[1.90,1.51,7.53],[.04,1.12,6.12],.51,.48)],'lampu_genggam'),
        take(w,'plat','A loose metal plate is the source','insert',2.2,figures(),
             [cam(0,[1.50,1.19,6.66],[2.20,.96,8.06],.39,.43)],'pipa_rel',focus_part='plat'),
        take(w,'serah','Both hands make the transfer in view','medium',2.7,figures(),
             [cam(0,[-.33,1.43,3.91],[.04,1.13,6.05],.53,.47)],'lampu_genggam'),
        take(w,'taruh','Lamp is seated on the original surface','medium',2.8,figures(),
             [cam(0,[.18,2.11,3.86],[.13,.98,6.25],.51,.46)],'lampu_genggam'),
    ]
    listen=beat('dengar',0,[],'Lila mengalihkan perhatian dari lampu saat bunyi logam terdengar.',
                'Lila mengira Bima sedang memberi tanda di pos air.','sound','tahan',1.47,'actor','lila',
                sound_binding=dict(cue=0,role='fx'),opens=['asal_tanda'],set_up=['asal_tanda'])
    cross=beat('balik_bukti',3,['dengar'],'Pegangan lampu masih tersambung ke tangan Lila dari sudut lawan.',
               'Dari sudut lawan, Bima tidak sedang membuat bunyi itu.','body','balik',1.53,'prop','lampu_genggam',
               state=[dict(slot='lampu',before='di_meja',after='dipegang_lila')])
    answer=beat('sumber_asli',5,['balik_bukti'],'Plat di rel terlihat bergerak saat bunyi berulang.',
               'Lila tahu bunyi itu berasal dari plat, bukan panggilan Bima.','image','plat',.69,'prop','pipa_rel',part='plat',
               reveal=['plat_bergetar'],learn=[dict(actor='lila',fact='plat_bergetar',via='witness')],
               closes=[dict(question='asal_tanda',outcome='Plat longgar mengetuk rel; orang yang disangka tidak memanggil.')])
    transfer=beat('pindah_tangan',8,['sumber_asli'],'Lila menyerahkan lampu saat Bima masuk ke posisi penerima.',
                 'Pekerjaan pemeriksaan sekarang bisa dilanjutkan Bima.','body','serah',.9,'prop','lampu_genggam',
                 state=[dict(slot='lampu',before='dipegang_lila',after='dipegang_bima')])
    down=beat('lampu_tenang',11,['pindah_tangan'],'Bima menurunkan lampu sampai benar-benar menapak di atas meja.',
              'Mereka berhenti membuat dugaan dan membiarkan pos menjadi tenang lagi.','silence','taruh',1.43,
              'prop','lampu_genggam',hold=.33,
              state=[dict(slot='lampu',before='dipegang_bima',after='di_meja')])
    d=dict(schema_version=1,
       brief=brief('Dua Ketukan di Pos Air','Suara logam disangka kode, ternyata plat longgar. Lampu benar-benar berpindah tangan.',
          'Penonton fiksi misteri singkat','Tidak semua kejutan adalah panggilan','Penasaran lalu tenang',
          'Pos air malam dengan meja lampu dan besi rel tua.','Penonton mengikuti apa yang disangka Lila.',
          'Temukan sumber yang membuat Lila berhenti.','Salah dengar bisa menghabiskan waktu pemeriksaan.',
          12.4,'mystery','sound',['investigation'],'Suara wajar dari sebab yang belum terlihat.','definitive',
          ['misteri','bunyi','alat'],'Lampu kembali di meja.'),
       narration=dict(mode='none'),
       characters=[card('lila','Penjaga pos yang peka terhadap bunyi.','Ia dan Bima sering saling memberi tanda.',
          'Mendengarkan sebelum bertindak.','Mengecek penyebab bunyi.','Mengira setiap tanda dikenal.',
          'Mudah percaya suara yang familiar.','Dugaan awal tidak sesuai dengan bukti.','Tidak perlu bicara di uji ini.',
          'Dari salah menduga ke mengamati.'),card('bima','Rekan jaga yang segera mengambil giliran.','Ia bekerja dari sisi lain meja.',
          'Memeriksa rel daripada berspekulasi.','Menjaga peralatan tetap rapi.','Alat tidak kembali ke tempat.',
          'Tidak suka menuduh tanpa melihat.','Bunyi datang dari arah yang tidak ia duga.','Diam dan menunggu bukti.',
          'Dari datang ke menerima tugas.')],
       states=[dict(id='lampu',kind='object',initial='di_meja')],
       facts=[dict(id='plat_bergetar',statement='Plat besi longgar di rel adalah sumber bunyi.',known_to=[],audience=False)],
       questions=[dict(id='asal_tanda',kind='central',question='Apakah itu tanda Bima atau bukan?',ending='answer')],
       scenes=[dict(id='jaga_pos',world=w['id'],clock=0,time_of_day='Malam di pos air',cast=['lila','bima'],
          objective='Cari sumber bunyi lalu kembalikan lampu.',conflict='Tanda diduga biasa tetapi tidak dibuat oleh Bima.',
          emotion='Siaga lalu tenang.',entry_cut='hard',shots=[v['id'] for v in shots],beats=[listen,cross,answer,transfer,down])],
       cues=[])
    n=dict(schema_version=1,language='id-ID',scenes=[
       dict(id='jaga_pos',experience='Ikuti dugaan mudah, lalu temukan sebab yang bisa dilihat.',
            wants=[dict(actor='lila',goal='Tahu apa yang memanggilnya tanpa memasuki sisi gelap.'),
                   dict(actor='bima',goal='Menerima giliran jaga tanpa menyalahkan orang.')],
            turn=dict(before='Bunyi terasa seperti kode orang yang dikenal.',after='Tampak bahwa alat yang lepas adalah sumbernya.'),
            handoff='Sisakan meja dan lampu yang kembali tenang.',
            perspective=dict(mode='limited',actor='lila',reason='Penonton tertahan pada reaksi dan dugaan Lila.'))],
       beats=[dict(id=id,lead=lead,rhythm=rhythm,reason=why,**opts) for id,lead,rhythm,why,opts in [
          ('dengar','sound','uncertainty','Dengar dulu; reaksi Lila lebih penting daripada sumber yang kami samarkan.',{}),
          ('balik_bukti','action','ordinary','Angle lawan ikut membuktikan tangan dan rekan jaga.',{}),
          ('sumber_asli','visual','discovery','Ambil sumber fisik dalam close-up, bukan penjelasan lewat VO.',{'picture_facts':['plat_bergetar']}),
          ('pindah_tangan','action','relief','Perhatikan pegangan berpindah, lalu otoritas tugas ikut berpindah.',{}),
          ('lampu_tenang','silence','aftermath','Tahan akibat di gambar, tanpa suara ucapan baru.',{}),
       ]],lines=[],voices=[])
    # Each direction is an absolute XYZ mark; the object and the wrist share it.
    b=dict(kind='box',id='meja_dok',part='atas')
    l=dict(actor='lila',hand='right',grip='kiri')
    r=dict(actor='bima',hand='left',grip='kanan')
    def key(s,t,x,y,z,hold=None):
        q=dict(shot=s,t=t,at=[x,y,z])
        q.update(holder=hold) if hold else q.update(rest=b)
        return q
    track=dict(world=w['id'],prop='lampu_genggam',
        grips=[dict(id='kiri',at=[-.093,.222,0]),dict(id='kanan',at=[.092,.222,0])],
        keys=[key('tahan',0,0,.82,6.29),key('tahan',1.90,0,.82,6.29,l),
              key('balik',.60,-.09,.94,6.26,l),key('balik',1.60,-.02,.98,6.26,l),
              key('serah',.70,0,.98,6.26,l),key('serah',.90,0,.98,6.26,r),
              key('serah',1.9,.11,.96,6.27,r),key('taruh',28/30,.11,.82,6.28,r),
              key('taruh',1.10,.11,.82,6.28)])
    sounds=[dict(id='ketukan_rel',audio_cue=0,across='balik',
         source=dict(kind='prop',id='pipa_rel',world=w['id']),
         hearing=[dict(actor='lila',as_source=dict(kind='actor',id='bima'),reaction=dict(shot='tahan',t=1.47))],
         reveal=dict(fact='plat_bergetar',beat='sumber_asli'),
         intent='A continuous non-voice metal effect starts on the listener and stays audible over the reverse cut.')]
    treatment=dict(shots=shots,audio=[dict(file='audio/plat-fixture.wav',role='fx',start=.95,duration=4.73,
                   fade_in=.10,fade_out=.20,gain=-5.)],continuity=dict(props=[track],sounds=sounds))
    return people,w,treatment,d,n

def author(ep):
    people,w,t,s,n=fixture()
    p=json_read(ROOT/'configs/campaign.json');p.update(palette='rimba_night',script_gate='cinematic')
    for k,v in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',s),('narrative',n)]:write(ep/(k+'.json'),v)
    fx(ep/'audio'/'plat-fixture.wav')
    (ep/'story.md').write_text('# Dua Ketukan di Pos Air\n\nLila mengira Bima memberi tanda sebelum mereka menemukan plat yang lepas.\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);q=p.parse_args()
    e=episode(q.episode)
    if not untouched_story(e):raise ValueError('start with init --cinematic')
    author(e)

if __name__=='__main__':main()
