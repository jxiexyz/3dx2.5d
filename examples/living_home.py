"""Original return-home rehearsal: animate and cut on a shared, causal edit."""
import argparse
from array import array
from math import sin,tau,radians,cos
import wave
from kampung import door,motion,character_art
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from kampung.world import World
from kampung.zoom import view
from .demo import cam,cap,pos,behaviour
from .screenplay_stories import card,cast,beat,brief,take
from .narrative_rehearsals import beat as text_beat,scene
from .timber_story import fixture as timber
from .continuity_rehearsal import box,prop

FPS=30

def fx(out):
    # Quiet exterior air and a pair of wood taps. No voices or speech proxy.
    def render(path,seconds,sample):
        rate=24000;data=array('h')
        for i in range(round(seconds*rate)):
            data.append(round(32767*max(-.9,min(.9,sample(i/rate)))))
        with wave.open(str(path),'wb') as f:
            f.setparams((1,2,rate,0,'NONE','not compressed'));f.writeframes(data.tobytes())
    from math import exp
    render(out/'halaman.wav',30.8,lambda t:.014*(sin(tau*84*t)+.5*sin(tau*62*t))*(.59+.24*sin(tau*.37*t)))
    def taps(t):
        return sum(.34*min(1.,age/.005)*exp(-age*35)*(sin(tau*281*age)+.35*sin(tau*519*age))
                   for q in (0.,.26) if 0<=(age:=t-q)<.24)
    render(out/'daun-pintu.wav',.54,taps)

def world_fixture():
    _,w,_=timber(False)
    w['id']='rumah_nini'
    home=w['objects'][0];home['id']='rumah_nini_ulin'
    for x in [w['yard'],w['dressing'][0],*(o['mount'] for o in w['objects'] if 'mount' in o)]:
        x['building']=home['id']
    w['setting']['landmark']=home['id']
    home['timber']['hinge']=dict(side='left',swing='inward',initial=0.,handle_height=1.08,color='#a57c52')
    w['earth_material']=dict(color='#9e7855',damp=.14,contrast=.56,scale=1.15,seed=217)
    w['atmosphere'].update(mist=.10,moon_strength=.30)
    d=Deck.from_obj(home)
    def xx(x,z):
        a,_,b=d.point(x,0,z);return [a,b]
    w['objects'] += [
        prop('meja_lipat',xx(1.05,.72),[box('atas','#926f52',[-.42,.771,-.24],[.42,.84,.24]),
            box('kaki_1','#76543b',[-.37,.02,-.20],[-.29,.80,.20]),
            box('kaki_2','#76543b',[.29,.02,-.20],[.37,.80,.20])]),
        prop('kain',xx(1.06,.60),[box('sisi_tetap','#a78874',[-.23,.846,-.16],[.03,.867,.15]),
          dict(id='lipatan',kind='polygon',color='#b59b86',points=[[.03,.87,-.16],[.24,.87,-.16],[.24,.87,.15],[.03,.87,.15]],
               pivot=[.03,.87,0],axis='z',turn=[dict(t=0.,deg=0),dict(t=14.02,deg=0),
                 dict(t=14.48,deg=146,ease='smooth')])]),
        prop('peti_serambi',xx(.64,-2.33),[box('tutup','#9b7858',[-.18,.675,-.14],[.18,.714,.14]),
            box('badan','#795e44',[-.16,.004,-.13],[.16,.682,.13])]),
        prop('tas_deni',xx(-.4,-7),[
          box('badan','#57463b',[-.125,0,-.085],[.125,.223,.085]),
          box('tutup','#82624a',[-.118,.17,-.091],[.118,.232,-.069]),
          box('tali','#392e29',[-.052,.259,-.016],[.052,.292,.016]),
          box('kiri','#433329',[-.054,.222,-.017],[-.025,.27,.017]),
          box('kanan','#433329',[.025,.222,-.017],[.054,.27,.017])]),
        prop('tas_sari',xx(.6,-7),[
          box('badan','#6b7772',[-.100,0,-.075],[.100,.182,.075]),
          box('tutup','#8c8873',[-.094,.11,-.082],[.094,.185,-.062]),
          box('tali','#4c5046',[-.047,.218,-.015],[.047,.250,.017]),
          box('kiri','#55594d',[-.050,.177,-.016],[-.022,.225,.016]),
          box('kanan','#55594d',[.022,.177,-.016],[.050,.225,.016])])]
    return w,home,d

def blocking(with_bags=True):
    w,home,d=world_fixture()
    leaf=door.from_stage(d);front=-d.hd
    def xyz(x,y,z):return list(d.point(x,y,z))
    def at(x,z):
        p=xyz(x,0,z);return [p[0],p[2]]
    def camera(t,a,b,l,anchor=.47,e='linear'):return cam(t,xyz(*a),xyz(*b),l,anchor,e)
    people=[cast('deni','Deni','#718483','short_part',1.68,'square'),
            cast('sari','Sari','#957259','tie',1.59,'tapered'),
            cast('nini','Nini','#826050','scarf',1.52,'oval','older')]
    cast_by_id={x['id']:x for x in people}
    def acts(who,points,events,heading,heads=None,gestures=None):
        a=dict(id=who,path=[pos(t,*at(x,z),ease) for t,x,z,ease in points],contact='terrain',
               step_m=.272 if who=='nini' else .309,heading=heading,
               acting=[dict(t=t,act=act,face='rear',**opts) for t,act,opts in events])
        if heads:a['head_keys']=[dict(t=t,yaw=y,ease='smooth') for t,y in heads]
        if gestures:a['gestures']=gestures
        return a
    def g(hand,start,touch,hold,end,target):
        return dict(hand=hand,start=start,touch=touch,hold=hold,end=end,at=target)
    def ev(*pairs):return [(t,a,{}) for t,a in pairs]
    def p(*items):return [(t,x,z,'smooth' if i==len(items)-1 else 'linear') for i,(t,x,z) in enumerate(items)]
    def hold(t,z1,z2):return t,z1,z2,'linear'
    def shot(id,name,typ,sec,actors,cam,focus):
        return take(w,id,name,typ,sec,actors,cam,focus)

    D=(-.26,-5.72);S=(.37,-5.58)
    D1=(-.27,-4.04);S1=(.28,-3.94)
    D2=(-.26,front-.68);S2=(.27,front-.274)
    shots=[
      shot('pematang','Dua orang pulang menyusuri halaman','establish',6.,[
          acts('deni',p((0,-.53,-9.41),(3,-.45,-7.41),(5.97,*D)),ev((0,'walk')),6.),
          acts('sari',p((0,.22,-9.26),(3,.31,-7.39),(5.97,*S)),ev((0,'walk')),3.,
               [(0,0),(2.30,0),(2.77,-23),(3.39,-23),(3.96,0)])],
         [camera(0,(-3.18,1.84,-9.17),(-.18,1.51,-7.12),.52),
          camera(6,(-2.52,1.85,-8.92),(-.02,1.54,-6.23),.53,e='smooth')],'deni'),
      shot('langkah','Sari menyusul ke tangga, Deni mengikuti','medium',4.,[
          acts('deni',p((0,*D),(1.72,-.33,-5.13),(3.97,*D1)),ev((0,'walk')),4.,
               [(0,0),(1.01,0),(1.55,22),(2.41,16),(3.3,0)]),
          acts('sari',p((0,*S),(1.9,.33,-4.22),(3.97,*S1)),ev((0,'walk')),0.,
               [(0,0),(.77,0),(1.30,-23),(1.95,-23),(2.30,0)])],
         [camera(0,(-1.46,1.76,-7.58),(.02,1.41,-5.05),.55),
          camera(4,(-.84,1.80,-7.36),(.02,1.50,-4.39),.57,e='smooth')],'sari'),
      shot('serambi','Letakkan tas, beri salam, lalu sentuh daun','medium',4.,[
          acts('deni',p((0,*D1),(1.82,*D2)),ev((0,'walk'),(1.92,'idle')),0.),
          acts('sari',p((0,*S1),(2.10,*S2)),ev((0,'walk'),(2.15,'idle')),0.,None,[
               g('right',3.11,3.39,3.42,3.54,xyz(.446,d.floor+1.205,front-.033)),
               g('right',3.54,3.69,3.72,3.91,xyz(.448,d.floor+1.242,front-.033))])],
         [camera(0,(-2.79,1.96,-5.34),(.04,1.53,-2.41),.52)],'sari')]
    # Two door arcs are staged from the room face. Foot placements track the
    # handle's available side, keeping the jamb and clear route consistent.
    def operating(angle):
        x,_,z=leaf.handle(angle,'inside')
        u,v=d.inverse(x,z);r=radians(angle)
        return (u+.12*cos(r)-.185*sin(r),v+.12*sin(r)+.185*cos(r))
    c0=operating(0.);c1=operating(76.)
    def arc(start,end,a,b):
        return [(t,*operating(a+(b-a)*motion.ease(i/12,'smooth')),'linear')
                for i in range(13) for t in [start+(end-start)*i/12]]
    n0=(1.10,.18);works=xyz(1.03,d.floor+.873,.49)
    room_nini=acts('nini',[hold(0,*n0),hold(2.25,*n0),hold(3.82,*c0)],
                [(0,'idle',{}),(.42,'turn',dict(turn_to=-160.,turn_seconds=1.32)),
                 (2.20,'walk',{}),(3.88,'idle',{})],0.,
                 [(0,0),(.18,0),(.49,-17),(.85,-8),(1.3,0)],
                 [g('left',0,.28,.35,.53,works)])
    shots.append(shot('ruang','Dengar ketukan, hentikan lipatan, dekati pintu','medium',4.,[room_nini,acts('deni',[hold(0,*D2)],ev((0,'idle')),0.)],
        [camera(0,(1.64,1.84,1.56),(.98,1.48,.31),.462),camera(4,(1.62,1.85,1.21),(.68,1.43,-.89),.46,e='smooth')],'nini'))
    open_start=.47;open_end=2.40
    n_wait=(.325,front+.095)
    nini_open=acts('nini',[hold(0,*c0),*arc(open_start,open_end,0.,76.),hold(3.04,*c1),
                  hold(3.48,-.66,-.51),hold(4.30,.67,-.56),hold(5.48,*n_wait)],[(0,'idle',{}),(.43,'walk',dict(travel='back')),(2.46,'turn',dict(turn_to=0.,turn_seconds=.54)),
                   (3.04,'walk',{}),(5.52,'idle',{})],-160.)
    d_wait=(-.32,front-.54);s_wait=(.23,front-.28)
    shots.append(shot('buka','Tarik daun dari dalam dan tangkap reaksi','medium',5.6,[
         acts('deni',p((0,*D2),(3.58,*d_wait)),ev((0,'idle'),(3.04,'walk'),(3.68,'idle')),0.),
         acts('sari',p((0,*S2),(3.70,*s_wait)),ev((0,'idle')),0.,
              [(0,0),(2.68,0),(3.25,19),(4.48,19),(5.17,0)]),
         nini_open],
        [camera(0,(.87,2.08,-4.23),(.02,1.49,-1.77),.55),
         camera(5.6,(.81,2.07,-4.27),(.03,1.50,-1.81),.53,e='smooth')],'sari'))
    # On the room side: first Sari passes, Deni follows; the trailing adult
    # closes only after the open leaf no longer blocks either path.
    close_start=3.58;close_end=5.74
    sari_in=(1.05,.07);deni_in=(.29,-.83)
    close=acts('nini',[hold(0,*n_wait),hold(.80,*n_wait),hold(1.78,.61,-.51),hold(2.93,-.66,-.51),hold(3.32,*c1),
               *arc(close_start,close_end,76.,0.),hold(6.12,*c0)],
               ev((0,'idle'),(.83,'walk'),(3.34,'idle'),(3.56,'walk'),(5.76,'idle')),-166.,
               [(0,0),(.32,15),(.96,15),(1.42,0)])
    shots.append(shot('asup','Masuk bergantian, kemudian tutup','reverse',6.2,[
         acts('sari',p((0,*s_wait),(1.,*s_wait),(1.25,.23,front-.19),(1.87,.21,front+.52),(2.64,*sari_in)),
              ev((0,'idle'),(1.,'walk'),(2.65,'idle')),0.),
         acts('deni',p((0,*d_wait),(1.12,*d_wait),(1.77,.19,front-.30),(2.13,.22,front+.37),(3.42,*deni_in)),
              ev((0,'idle'),(1.11,'walk'),(3.46,'idle')),0.),close],
        [camera(0,(1.38,1.98,1.24),(.03,1.50,-1.93),.46)],'nini'))

    def ref(s,t):return dict(shot=s,t=round(t*FPS)/FPS)
    treatment=dict(shots=shots,audio=[dict(file='audio/halaman.wav',role='ambience',start=0.,duration=29.8,gain=-5.,fade_out=.55),
        dict(file='audio/daun-pintu.wav',role='fx',start=13.397,duration=.54,gain=-4.)],
        doors=[dict(world=w['id'],building=home['id'],actions=[
             dict(start=ref('buka',open_start),end=ref('buka',open_end),angle=76.,
                  by=dict(actor='nini',hand='right',face='inside')),
             dict(start=ref('asup',close_start),end=ref('asup',close_end),angle=0.,
                  by=dict(actor='nini',hand='right',face='inside'))])])
    if with_bags:
        # Existing absolute-frame prop track, generated from measured wrist
        # poses then locally adjusted for a hand-to-floor lowering.
        env=World(w)
        def carry(vehicle,who,hand,grip,place=False):
            ident=dict(actor=who,hand=hand,grip='pegangan')
            side=0 if hand=='left' else 1
            keys=[];elapsed=0.
            rest=dict(kind='box',id='peti_serambi',part='tutup')
            resting=xyz(.63,d.floor+.714,-2.320)
            helper=dict(actor='nini',hand='left',grip='pegangan')
            for s in shots:
                sid=s['id'];n=round(s['duration']*FPS)
                if place and sid in ('ruang','buka'):
                    elapsed+=n/FPS;continue
                bearer='nini' if place and sid=='asup' else who
                actor=next((a for a in s['actors'] if a['id']==bearer),None)
                if actor is None:
                    elapsed+=n/FPS;continue
                if place and sid=='asup':
                    keys.append(dict(shot=sid,t=.5,at=resting,holder=helper))
                for f in sorted(set(range(0,n,14))|{n-1}):
                    t=f/FPS
                    if place and sid=='serambi' and f>=80:continue
                    if place and sid=='asup' and f<24:continue
                    x,z=motion.sample(actor['path'],t,'at')
                    y=env.path_support((x,z),continuous=True)+cast_by_id[bearer]['height']*.477
                    offset=-.160 if side==0 else .160
                    if bearer=='nini':
                        j,_,_=character_art.joints(env,cast_by_id[bearer],actor,t,
                                                     view(450,800,s,t,env,cast_by_id,elapsed+t))
                        x,y,z=j['hands'][0];offset=0.
                    keys.append(dict(shot=sid,t=t,at=[x+offset,y-grip,z+.045],holder=helper if bearer=='nini' else ident,
                                     ease='linear'))
                if place and sid=='serambi':
                    keys.extend([dict(shot=sid,t=78/FPS,at=resting,holder=ident),
                                 dict(shot=sid,t=83/FPS,at=resting,rest=rest)])
                elapsed+=n/FPS
            keys.sort(key=lambda k: next(i for i,s in enumerate(shots) if s['id']==k['shot'])*100+k['t'])
            return dict(world=w['id'],prop=vehicle,grips=[dict(id='pegangan',at=[0,grip,0])],keys=keys)
        treatment['continuity']=dict(props=[carry('tas_deni','deni','left',.277),carry('tas_sari','sari','right',.234,True)])
    return people,w,treatment


def story(people,w,t):
    sh={x['id']:x for x in t['shots']}
    home=next(q for q in w['objects'] if q['kind']=='timber_house')
    def cue(id,point,shot,start,end,words,speaker,placement,purpose,adds,listener=None):
        sh[shot]['captions'].append(cap(start,end,words))
        q=dict(id=id,beat=point,channel='narration' if placement=='narrator' else 'dialogue',
               speaker=speaker,text=words,display='caption',playback=dict(kind='timing_only'),
               timing=dict(shot=shot,start=start,end=end),
               delivery=dict(intent=adds,emotion='Akrab, tidak berteriak.',intensity=.26,pace='ordinary',volume='normal'))
        if listener:q['listener']=listener
        return q,dict(id=id,placement=placement,purpose=purpose,adds=adds)
    pairs=[
      cue('pulang_kota','pulang','pematang',.43,3.46,'Sore itu, Deni dan Sari baru pulang dari kota.',
          'deni','narrator','memory','Asal perjalanan tidak dicetak pada gambar; biarkan langkah terus bergerak.'),
      cue('akhirnya','lihat_rumah','langkah',1.,2.74,'Kang, akhirnya sampai juga.','sari','onscreen','connect',
          'Sari melihat teras sambil jalan dan memberi tahu bahwa ia senang tiba.','deni'),
      cue('salam','tiba','serambi',2.31,3.30,'Assalamualaikum… Nini!','sari','onscreen','request',
          'Panggil Nini dari teras sambil membebaskan tangan, bukan dari tengah jalan.','nini'),
      cue('jawab','dengar','ruang',1.16,2.75,'Waalaikumsalam… Sari?','nini','onscreen','connect',
          'Ia mengenali suara cucunya sebelum membuka.','sari'),
      cue('sambut','daun','buka',3.07,4.11,'Nini! Sehat?','sari','onscreen','connect',
          'Pertemuan pertama sejak pulang; beri satu napas sebelum ajakan masuk.','nini'),
      cue('asup','masuk','asup',.12,1.98,'Hayu, asup heula. Geus rék magrib.','nini','onscreen','request',
          'Sambil bantu tas, ajak mereka masuk karena lingkungan mulai gelap.','sari')]
    cue_rows,line_rows=map(list,zip(*pairs))
    beats=[
      beat('pulang',0,[],'Deni dan Sari sudah berjalan, tas ikut menapak pada pegangan tangan.',
           'Perjalanan yang panjang sekarang mendekati rumah.', 'environment','pematang',2.00,'actor','sari',opens=['diterima']),
      beat('lihat_rumah',6,['pulang'],'Sari sedikit mempercepat langkah saat mengenali rumah.',
           'Ia mengurangi jarak dan Deni tetap mengikuti.', 'dialogue','langkah',1.33,'actor','sari',set_up=['diterima']),
      beat('tiba',10,['lihat_rumah'],'Keduanya naik. Sari memberi salam dari teras dan menaruh tas pada peti.',
           'Mereka boleh meminta izin masuk, bukan tiba di depan pintu yang sudah terbuka.',
           'dialogue','serambi',2.69,'actor','sari'),
      beat('ketuk',13,['tiba'],'Buku tangan Sari menyentuh daun dua kali.',
           'Nini kini punya sumber bunyi untuk diperiksa.','sound','serambi',3.70,'actor','sari',sound_binding=dict(cue=1,role='fx')),
      beat('dengar',14,['ketuk'],'Nini hentikan urusan kain, lalu berbalik, menjawab, dan bergerak ke pintu.',
           'Nini mengenali tamu dari suara tanpa melihatnya dahulu.','dialogue','ruang',1.44,'actor','nini'),
      beat('daun',18,['dengar'],'Nini menarik gagang dari sisi dalam sehingga keduanya dapat saling melihat.',
           'Tamu yang ditunggu terlihat dan pintu fisik memberi ruang masuk.','body','buka',1.53,'actor','nini'),
      beat('masuk',24,['daun'],'Nini mengambil tas yang sudah ditaruh, lalu Sari dan Deni melangkah melewati ambang.',
           'Tiga orang dan dua tas kini di dalam.','body','asup',2.42,'actor','sari',
           choice='Nini membantu membawa tas agar Sari bisa melewati ambang dengan tangan bebas.'),
      beat('tutup',28,['masuk'],'Nini baru menutup daun ketika dua tamu telah melewati jalur.',
           'Rumah kembali tertutup, kini dengan keluarga di dalam.','body','asup',4.85,'actor','nini',
           closes=[dict(question='diterima',outcome='Nini mengenali tamu, membuka pintu, membawa tas, dan menerima mereka.')])]
    roles=[('deni','Tidak ingin buru-buru saat akhirnya pulang.','Membawa tas dan memberi Sari ruang di tangga.'),
           ('sari','Mencapai rumah Nini dan berharap masih disambut.','Mempercepat langkah, lalu memberi salam sebelum masuk.'),
           ('nini','Menyelesaikan kain dan memastikan siapa yang datang.','Berhenti melipat ketika mendengar pintu, kenali orangnya sebelum membuka.')]
    src=dict(schema_version=1,
       brief=brief('Sampai Sebelum Magrib','Sore menjelang turun; Deni dan Sari sampai di rumah Nini yang sedang melipat kain.',
         'Penonton drama keluarga','Rindu lebih terasa melalui tindakan sehari-hari','Lelah, lalu hangat',
         'Halaman tanah dan rumah papan kampung menjelang magrib.','Mulai bersama para tamu; beri satu potong space Nini.',
         'Mengetuk dan bertemu Nini.','Jangan masuk tanpa salam di hari yang mulai gelap.',
         29.8,'drama','emotion',['setup_conflict_resolution'],'Apakah Nini ada, dan bagaimana menyambut mereka?',
         'definitive',['keluarga','pulang','kampung'],'Daun menutup sementara semua sudah berada di ruang dalam.'),
       characters=[card(k,who,'Kenal jalan dan rumah ini.','Tenang dan memperhatikan orang lain.',want,
                    'Tidak bertemu pada waktunya.','Sungkan mengumumkan rindu.','Perjalanan panjang dan sudah sore.',
                    'Bahasa Indonesia dan Sunda percakapan akrab.',how) for (k,want,how),who in zip(roles,('Deni','Sari','Nini'))],
       narration=dict(mode='first_person',voice='deni'),
       facts=[],states=[],questions=[dict(id='diterima',kind='central',question='Apakah Nini masih menunggu?',ending='answer')],
       scenes=[dict(id='pulang_ke_nini',world=w['id'],clock=0,time_of_day='Sore yang sebentar lagi magrib.',
                    cast=[a['id'] for a in people],objective='Berjalan sampai masuk rumah Nini.',
                    conflict='Pintu masih tertutup dan orang dalam punya kesibukan sendiri.',emotion='Rindu dan lelah, lalu akrab.',
                    shots=list(sh),entry_cut='hard',beats=beats)],
       cues=cue_rows)
    n=dict(schema_version=1,language='id-ID',scenes=[scene('pulang_ke_nini','Saksikan dua keluarga pulang dan disambut bertahap.',
         [(k,want) for k,want,_ in roles],'Tamu masih di jalan; Nini sibuk di dalam.','Tamu, tas, dan Nini berbagi ruangan yang sama.',
         'Tutup setelah ambang jelas bersih.','observational')],
       beats=[text_beat(k,lead,why,rhythm) for k,lead,why,rhythm in [
           ('pulang','environment','Mulai dari jalur, langkah dan rumah, jangan menjadikan VO tombol gerak.','orientation'),
           ('lihat_rumah','dialogue','Pacing jalan mengubah peran ucapan Sari.','ordinary'),
           ('tiba','dialogue','Salam hanya ketika sudah benar-benar sampai.','ordinary'),
           ('ketuk','sound','Dua sentuhan kayu mendahului potong ke respons ruang dalam.','uncertainty'),
           ('dengar','dialogue','Nini menghentikan kerja lalu mendekat setelah terdengar ketukan.','discovery'),
           ('daun','action','Pintu bergerak karena tangan, bukan karena gambar pindah.','relief'),
           ('masuk','action','Nini membantu mengambil tas tanpa mengantri di balik narasi.','relief'),
           ('tutup','action','Tutup hanya setelah semua orang lewat.','aftermath')]],
       lines=line_rows,voices=[dict(speaker=k,identity=f'{k}: anggota keluarga yang lama tidak bertemu.',
            register='Ragam rumah, sapaan akrab. Bicarakan orang di depan, jangan terdengar seperti baca naskah.') for k,_,_ in roles],
       first_experiences=[dict(beat='ketuk',source='sound',quiet_before=.12,hold_after=.4)],
       causality=dict(
           drivers=[dict(beat='masuk',actor='nini',presentation='witnessed',
             routine='Nini biasanya membantu cucu membawa belanja atau barang dari luar.',
             why_now='Ia sudah membuka daun dan tas tertinggal di peti dekat ambang ketika Sari akan masuk.',
             result='material',trigger=dict(beat='daun',channel='picture'),consequences_in=['tutup'])],
           topics=[dict(cue=k,thread=v) for k,v in [('akhirnya','sampai'),('salam','sambutan'),('jawab','sambutan'),
              ('sambut','sambutan'),('asup','masuk_rumah')]],
           topic_bridges=[
             {'from':'akhirnya','to':'salam','source':dict(beat='lihat_rumah',channel='dialogue',cue='akhirnya'),
              'reason':'Saat Sari melihat tempatnya, ucapan ke Deni selesai; mereka naik lalu salam di depan daun.'},
             {'from':'sambut','to':'asup','source':dict(beat='daun',channel='dialogue',cue='sambut'),
              'reason':'Sapaan setelah lama berpisah mengakhiri waktu menunggu; Nini mengundang mereka masuk supaya bisa lanjut berjumpa.'}]))
    def r(shot,t):return dict(shot=shot,t=round(t*FPS)/FPS)
    def e(id,kind,**kw):return dict(id=id,kind=kind,**kw)
    def k(id,who,lane,role,a,x,b,y,why,*after):
        return {'id':id,'actor':who,'lane':lane,'role':role,'from':r(a,x),'to':r(b,y),'intent':why,
                'after':[dict(event=x) for x in after]}
    d=Deck.from_obj(home)
    def mark(x,z):
        a,_,b=d.point(x,0,z);return [a,b]
    front=-d.hd
    n['living']=dict(holds=[],events=[
      e('tiba_sari','mark',actor='sari',at=r('serambi',2.13),mark=mark(.27,front-.274)),
      e('tiba_deni','mark',actor='deni',at=r('serambi',1.90),mark=mark(-.26,front-.68)),
      e('beri_salam','cue',cue='salam',after=[dict(event='tiba_sari'),dict(event='tiba_deni')]),
      e('letakkan_tas','release',target='tas_sari',actor='sari',at=r('serambi',83/FPS),after=[dict(event='tiba_sari')]),
      e('sentuh_daun','touch',actor='sari',hand='right',at=r('serambi',3.40),after=[dict(event='beri_salam',edge='end')]),
      e('dengar_ketuk','sound',audio=1,sync=dict(event='sentuh_daun',seconds=.07)),
      e('balas_salam','cue',cue='jawab',after=[dict(event='dengar_ketuk')]),
      e('buka_daun','door',actor='nini',target=home['id'],at=r('buka',.47),after=[dict(event='balas_salam')]),
      e('ambil_tas','pickup',actor='nini',target='tas_sari',at=r('asup',.5),after=[dict(event='buka_daun',edge='end')]),
      e('sari_aman','mark',actor='sari',at=r('asup',2.64),mark=mark(1.05,.07),after=[dict(event='buka_daun',edge='end')]),
      e('deni_aman','mark',actor='deni',at=r('asup',3.44),mark=mark(.29,-.83),after=[dict(event='buka_daun',edge='end')]),
      e('tutup_daun','door',actor='nini',target=home['id'],at=r('asup',3.58),after=[dict(event='sari_aman'),dict(event='deni_aman')])],
      tracks=[
      k('jalan_sebelum_ucapan','deni','body','primary','pematang',0,'langkah',4,'Deni terus berjalan selama dan setelah VO memberi konteks.'),
      k('sari_ikut','sari','body','primary','pematang',0,'langkah',4,'Langkah Sari memendek ketika Deni memperlambat.'),
      k('lirik_di_jalan','sari','head','secondary','pematang',2.31,'pematang',4.0,'Sari melirik temannya tanpa menghentikan kaki.'),
      k('naik','sari','body','primary','serambi',0,'serambi',2.16,'Langkahnya mencapai teras dengan pijakan.'),
      k('lepas_tas','sari','right_hand','primary','serambi',2.35,'serambi',3.01,'Taruh tas di peti yang sudah berada di samping daun.','tiba_sari'),
      k('ketukan_tangan','sari','right_hand','primary','serambi',3.11,'serambi',3.97,'Tangan mencapai daun, lalu menjauh dua kali.'),
      k('kain_sebelum_menoleh','nini','left_hand','primary','ruang',0,'ruang',.52,'Selagi kain dikerjakan, bunyi datang dari luar.'),
      k('reaksi_ketuk','nini','head','secondary','ruang',.19,'ruang',.87,'Mata berpindah dulu dari kain ke sumber bunyi.','dengar_ketuk'),
      k('nini_mendekat','nini','body','primary','ruang',.40,'ruang',3.95,'Badan berputar dan mengikuti suara ke ambang.','dengar_ketuk'),
      k('tangan_buka','nini','right_hand','primary','buka',.47,'buka',2.66,'Tarikan diberi waktu; tangan tidak lepas sebelum pintu berhenti.','balas_salam'),
      k('tatap_sambut','sari','head','primary','buka',2.69,'buka',5.16,'Sari merespons pada sudut saat Nini sudah terlihat.','buka_daun'),
      k('angkat_tas','nini','left_hand','primary','asup',.56,'asup',1.22,'Nini membantu mengambil tas dari peti, tangan tidak menembus daun.','ambil_tas'),
      k('sari_masuk','sari','body','primary','asup',1.01,'asup',2.67,'Lewati ambang setelah Nini menyingkir dan daun terbuka.','buka_daun'),
      k('deni_masuk','deni','body','primary','asup',1.44,'asup',3.45,'Deni membawa tas dan baru masuk mengikuti Sari.','buka_daun'),
      k('tangan_tutup','nini','right_hand','primary','asup',3.58,'asup',6.,'Kedua tamu sudah aman di dalam sebelum daun ditutup.','deni_aman','sari_aman')])
    return src,n


def author(ep,case='good'):
    people,w,t=blocking()
    src,n=story(people,w,t)
    if case=='static':
        # A real still character performance, not just a missing track label.
        shot=t['shots'][0]
        for a in shot['actors']:
            # Preserve position continuity with shot 2, as a camera-only drift.
            a['path']=[dict(t=0.,at=a['path'][-1]['at'])]
            a['acting']=[dict(t=0.,act='idle',face='rear')]
            a.pop('head_keys',None)
        # Prop constraints cannot follow the old walk when the cast stops.
        for track in t['continuity']['props']:
            early=[q for q in track['keys'] if q['shot']=='pematang']
            for row in early:row['at']=early[-1]['at']
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='late_dusk',fps=FPS,captions='burn',script_gate='cinematic',script_causality=True,living_scene=True)
    for key,value in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',src),('narrative',n)]:
        write(ep/(key+'.json'),value)
    fx(ep/'audio')
    (ep/'story.md').write_text('# Sampai Sebelum Magrib\n\nSari, Deni, dan Nini. Drama keluarga, tanpa ancaman; target demonstrasi blocking dan timing, subtitle saja untuk ucapan.\n',encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--case',choices=('good','static'),default='good')
    args=p.parse_args();ep=episode(args.episode)
    if not untouched_story(ep):raise ValueError('Start with init --living on a new episode.')
    author(ep,args.case)
