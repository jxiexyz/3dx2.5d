"""Original active encounter: local broom Foley and caption rehearsals only."""
import argparse
from array import array
from math import sin,tau
from random import Random
import wave

from kampung.model import episode,write
from kampung.stilt_stage import Deck
from kampung.style import ROOT,json_read
from .coverage_rehearsal import fixture as preceding_set
from .demo import cam,cap,pos
from .screenplay_stories import beat,brief,card,take
from .narrative_rehearsals import beat as note,scene

FPS=30
FIRST=5.
SECOND=3.60
THIRD=2.80
LENGTH=FIRST+SECOND+THIRD
GROUND_STROKES=[(0.,.26),(.43,.56),(.83,.35),(1.29,.59),(1.67,.31),(2.08,.52),
                (2.46,.32),(2.92,.56),(3.26,.33),(3.72,.51),(4.00,.45)]


def sound(folder):
    rng=Random(185)
    air=0.
    def sample(path,sec,fn):
        rate=24000
        data=array('h',(round(32767*max(-.96,min(.96,fn(i/rate)))) for i in range(round(sec*rate))))
        with wave.open(str(folder/path),'wb') as f:
            f.setparams((1,2,rate,0,'NONE','not compressed'));f.writeframes(data.tobytes())
    def room(t):
        nonlocal air
        air=.91*air+.09*rng.uniform(-1,1)
        return .037*air+.008*sin(tau*61*t)
    def brush(t):
        for (a,_),(b,_) in zip(GROUND_STROKES,GROUND_STROKES[1:]):
            if a<=t<b:
                u=(t-a)/(b-a)
                # A moving broom is already audible at the edit boundary.
                env=sin(3.14159*(.27+.56*u))**1.7
                if a>0:env*=min(1.,10.*u)
                return env*min(1.,(b-t)/.08)*(.103*rng.uniform(-1,1)+.027*sin(tau*226*t))
        return 0.
    def shoes(t):
        for a in (.51,1.05,1.61,2.16,2.68):
            u=t-a
            if 0<=u<.15:return .115*min(1.,u/.014)*(1-u/.15)**2*(.55*sin(tau*146*u)+.27*rng.uniform(-1,1))
        return 0.
    sample('room.wav',LENGTH,room)
    sample('broom.wav',4.02,brush)
    sample('footsteps.wav',2.87,shoes)


def fixture():
    people,w,_,_=preceding_set()
    house=w['objects'][0];d=Deck.from_obj(house)
    def xyz(x,y,z):return list(d.point(x,d.floor+y,z))
    def at(x,z):
        x,y,z=xyz(x,0,z);return [x,z]
    def key(t,eye,look,lens=.54,a=.45,ease='linear'):
        return cam(t,xyz(*eye),xyz(*look),lens,a,ease)
    # Move the existing folding station off Nini's actual route; idle furniture
    # does not migrate between views or turn into an entrance on a cut.
    for o in w['objects']:
        if o['id']=='meja_lipat':o['at']=at(-1.21,1.20)
        if o['id']=='kain_lipat':
            o['at']=at(-1.26,1.2)
            o['parts'][1].pop('turn',None);o['parts'][1].pop('pivot',None);o['parts'][1].pop('axis',None)
        if o['id']=='sapu':
            # Incline the timber shaft: hand sits over a planted broom head,
            # while the brush moves sideways across the actual floorboards.
            o['parts'][0]=dict(id='gagang',kind='line',color='#8f6b48',stroke=.033,
                              points=[[0,.145,0],[.115,.96,0]])
        if o['id']=='remah':
            o['at']=at(.43,.61)
            o['parts']=o['parts'][1:]
            for i,p in enumerate(o['parts']):
                p['turn']=[dict(t=0.,deg=0),dict(t=.45+i*.036,deg=0),dict(t=1.29+i*.065,deg=-32-i*2,ease='smooth')]
    def person(who,coordinates,heading,events,step):
        return dict(id=who,path=[pos(t,*at(x,z),e) for t,x,z,e in coordinates],heading=heading,contact='terrain',
            step_m=step,acting=[dict(t=t,act=k,face='front',**more) for t,k,more in events])
    def planted(who,x,z,heading,events,step):
        return person(who,[(0.,x,z,'linear')],heading,events,step)
    def youth(events):return planted('cucu',.54,.52,-76.,events,.28)
    def elder(events):return planted('nini',-.33,.24,70.,events,.245)

    a=youth([(0.,'idle',{}),(4.03,'look',dict(glance=21.))])
    a['head_keys']=[dict(t=0.,yaw=-15.,ease='linear'),dict(t=4.02,yaw=-15.,ease='linear'),
                    dict(t=4.37,yaw=9.,ease='smooth'),dict(t=4.93,yaw=9.,ease='linear')]
    a['acting'][1].pop('glance')
    n=person('nini',[(0.,-1.91,.17,'linear'),(.36,-1.84,.17,'smooth'),
        (1.41,-1.27,.18,'linear'),(2.41,-.67,.19,'linear'),(3.02,-.33,.24,'smooth')],
        90.,[(0.,'walk',{}),(3.03,'look',dict(glance=13.))],.245)
    warning='Eh, Jang. Isukan waé.'
    reply='Ieu remahna, Ni.'
    ending='Geus peuting. Cicingkeun heula.'
    def cov(p,k,i,reason,axis=True,eye=None):
        out=dict(purpose=p,watch=dict(kind=k,id=i),reason=reason)
        if axis:out['axis']=dict(pair=['nini','cucu'],mode='maintain')
        if eye:out['eyeline']=eye
        return out
    p1=take(w,'sapu_dulu','Ayi is already sweeping; Nini walks in','wide',FIRST,[a,n],
            [key(0,(.30,1.10,-1.44),(.31,.74,.45),.48,.47),
             key(2.98,(.12,1.10,-1.59),(.11,.78,.44),.50,.47,'smooth')],
            'cucu',coverage=cov('action','actor','cucu','Keep the broom, floor, and approach in the same continuous view.',False))
    p1['captions']=[cap(3.56,4.86,warning)]
    r=[elder([(0.,'look',dict(glance=12.))]),youth([(0.,'look',dict(glance=9.))])]
    r[1]['head_keys']=[dict(t=0.,yaw=9.,ease='linear'),dict(t=.4,yaw=9.,ease='smooth'),dict(t=.8,yaw=-11.,ease='smooth')]
    r[1]['acting'][0].pop('glance')
    p2=take(w,'lihat_ayi','Ayi looks at Nini; points down with his eyes','ots',SECOND,r,
            [key(0,(-1.13,1.33,-.54),(.54,1.11,.52),.85,.47)],'cucu',
       coverage=cov('reaction','actor','cucu','After the work has stopped, see the boy searching for why it was interrupted.',True,'nini'))
    p2['captions']=[cap(.62,2.12,reply)]
    p3=take(w,'biarkan','Hold the reason, do not force another action','medium',THIRD,
            [elder([(0.,'look',dict(glance=11.))]),youth([(0.,'look',dict(glance=-11.))])],
       [key(0,(.54,1.40,-.40),(-.30,1.28,.24),.88,.46),
        key(THIRD,(.43,1.40,-.33),(-.30,1.28,.24),.88,.46,'smooth')],
       'nini',coverage=cov('hold','actor','nini','Take a modest beat on the grandmother’s response and hold the room after the work stops.',True,'cucu'))
    p3['captions']=[cap(.36,2.35,ending)]
    p3['continuity_reason']='Same mark and stopped broom. The short reply cut changes the visual subject, not elapsed story time.'
    props=[dict(shot='sapu_dulu',t=round(t*FPS)/FPS,at=xyz(x,0,.57),
                holder=dict(actor='cucu',hand='right',grip='gagang'),ease='linear' if t<.1 else 'smooth')
            for t,x in GROUND_STROKES]
    # Ensure the first pair actually moves at frame zero; later natural pauses
    # and stroke reversals keep the movement from looking like a conveyor.
    props[1]['ease']='linear'
    t=dict(shots=[p1,p2,p3],audio=[
      dict(file='audio/room.wav',role='ambience',start=0.,duration=LENGTH,gain=-2.),
      dict(file='audio/broom.wav',role='fx',start=0.,duration=4.02,gain=-1.),
      dict(file='audio/footsteps.wav',role='fx',start=0.,duration=2.87,gain=-4.)],
      continuity=dict(props=[dict(world=w['id'],prop='sapu',grips=[dict(id='gagang',at=[.108,.91,0])],keys=props)]))
    return people,w,t,(warning,reply,ending)


def sources(people,w,t,words):
    question='kenapa_berhenti'
    b1=beat('kerja_berjalan',0,[],'Ayi sudah menyapu ketika gambar bermula.',
       'Pekerjaan biasa sudah berlangsung ketika orang lain datang.','sound','sapu_dulu',.48,'prop','sapu',part='ijuk',
       sound_binding=dict(cue=1,role='fx'),opens=[question])
    b2=beat('masuk_nini',1.7,['kerja_berjalan'],'Nini melangkah masuk dari luar bingkai dan mendekati Ayi.',
       'Nini ingin menghentikan pekerjaan yang sedang berlangsung.','body','sapu_dulu',2.81,'actor','nini',
       activity='walk',set_up=[question])
    b3=beat('alamat',3.62,['masuk_nini'],'Setelah sampai dekat, Nini menyapa; Ayi baru mengangkat pandang.',
       'Ayi berhenti dan mendengarkan.','dialogue','sapu_dulu',3.82,'actor','cucu')
    b4=beat('alasan_ayi',5.6,['alamat'],'Ayi melirik ke remah, memberi alasan yang sederhana.',
       'Ayi tidak sedang membantah aturan, ia ingin lantainya bersih.','dialogue','lihat_ayi',1.25,'actor','cucu')
    b5=beat('biar_dulu',9.,['alasan_ayi'],'Nini minta tunggu sampai besok karena sudah malam.',
       'Sapu tetap berhenti dan aturan rumah mengubah pekerjaan sore.','dialogue','biarkan',1.35,'actor','nini',
       closes=[dict(question=question,outcome='Pekerjaan sengaja ditunda karena hari sudah gelap.')])
    def say(id,beatname,actor,listener,shot,start,end,text,intent):
        return dict(id=id,beat=beatname,speaker=actor,listener=listener,text=text,channel='dialogue',display='caption',
                timing=dict(shot=shot,start=start,end=end),playback=dict(kind='timing_only'),
                delivery=dict(intent=intent,emotion='Lembut dan biasa, bukan pidato',intensity=.19,pace='ordinary',volume='normal'))
    script=dict(schema_version=1,
      brief=brief('Sapu di Waktu Sore','Pekerjaan Ayi sudah berjalan saat Nini melangkah menyuruhnya berhenti.',
         'Penonton drama rumah','Kebiasaan sehari-hari diuji aturan rumah','Biasa lalu sedikit ganjil',
         'Rumah papan di kampung saat temaram','Dari tindakan Ayi ke sudut Nini yang datang.',
         'Bereskan remah tanpa menambah urusan orang lain.','Jika dibiarkan masih ada remah di lantai.',
         LENGTH,'drama','sound',['setup_conflict_resolution'],'Bunyi sapu yang biasa mengundang teguran tak terduga.',
         'definitive',['keluarga','rumah','suasana'],'Sapu tertahan saat rumah kembali hening.'),
      narration=dict(mode='none'),
      characters=[card('cucu','Ayi','Menjaga lantai yang ia kotori.','Tidak suka meninggalkan remah.',
             'Sapu sampai lantai bersih.','Tambahan kerja buat Nini.','Tidak hafal semua aturan.',
             'Ia diminta berhenti sebelum beres.','Santai dan pendek, menyebut Ni.','Dari sibuk menjadi mendengarkan.'),
          card('nini','Nini','Pulang ke ruang papan dan mendengar sapu.','Menghampiri sebelum menegur.',
             'Tunda menyapu sampai besok.','Ayi mengira dimarahi karena lantai kotor.','Tidak banyak menjelaskan.',
             'Ia harus berbicara agar Ayi berhenti.','Sunda sehari-hari, rendah.','Dari mencari sumber ke teguran lembut.')],
      questions=[dict(id=question,kind='central',question='Mengapa Nini meminta Ayi berhenti?',ending='answer')],
      facts=[],states=[],scenes=[dict(id='ruang_sore',world=w['id'],clock=0.,time_of_day='Sore mau gelap',
        cast=['nini','cucu'],objective='Selesaikan pekerjaan yang sudah berjalan.',conflict='Nini ingin menunda sapu.',
        emotion='Biasa lalu ragu',entry_cut='hard',shots=[v['id'] for v in t['shots']],beats=[b1,b2,b3,b4,b5])],
      cues=[say('nini_warning','alamat','nini','cucu','sapu_dulu',3.56,4.86,words[0],'Panggil anak setelah cukup dekat; tidak teriak dari jauh.'),
            say('jawab_ayi','alasan_ayi','cucu','nini','lihat_ayi',.62,2.12,words[1],'Beri alasan yang sedang terlihat, bukan protes.'),
            say('nini_alasan','biar_dulu','nini','cucu','biarkan',.36,2.35,words[2],'Minta besok dengan tenang, tanpa ancaman.')])
    def point(shot,t):return dict(shot=shot,t=t)
    def track(id,a,lane,fr,to,text,after=None):
        data={'id':id,'actor':a,'lane':lane,'role':'primary','from':point(*fr),'to':point(*to),'intent':text}
        if after:data['after']=[dict(event=after)]
        return data
    n=dict(schema_version=1,language='su-ID',
       opening=dict(mode='cold_open',reason='Start on a broom already moving in a readable room, because it is the event that brings Nini inside.',evidence='kerja_berjalan'),
       scenes=[scene('ruang_sore','Rasakan rumah yang sudah hidup sebelum nasihat datang.',
         [('cucu','Bersihkan remah.'),
          ('nini','Dekati Ayi dan minta berhenti tanpa membentaknya.')],
         'Ayi membersihkan remah tanpa menunggu siapapun.','Begitu Nini menyapa, Ayi menghentikan sapu dan mendengarkan.',
         'Sapu tertahan, pembicaraan kembali tenang.','observational',
         start=dict(mode='encounter',reason='Ayi sudah bekerja; Nini mendekat dari luar gambar sebelum meminta ia berhenti.',
            work_track='sweep',approach_track='nini_walk',address='nini_warning',response_track='boy_looks'))],
       beats=[note(k,c,why,r) for k,c,why,r in [
          ('kerja_berjalan','sound','Bunyi ijuk sedang berlangsung, bukan menunggu gambar.','orientation'),
          ('masuk_nini','action','Langkah Nini menghubungkan off-frame dengan ruang yang sama.','ordinary'),
          ('alamat','dialogue','Suara teguran hadir pada jarak wajar setelah mendekat.','reaction'),
          ('alasan_ayi','dialogue','Jawaban datang setelah ia berhenti dan melihat.','discovery'),
          ('biar_dulu','dialogue','Tahan alasan pendek; jangan buru-buru menambah kejadian.','resolution')]],
       voices=[dict(speaker='nini',identity='Nenek yang tahu kebiasaan rumah.',register='Bahasa Sunda sehari-hari, akrab dan rendah.'),
               dict(speaker='cucu',identity='Ayi, sedang sibuk menyapu.',register='Jawab santai; panggil orang yang dituakan Ni.')],
       lines=[dict(id='nini_warning',placement='onscreen',purpose='request',adds='Minta menunda pekerjaan yang didengarnya.'),
              dict(id='jawab_ayi',placement='onscreen',purpose='deflect',adds='Menjelaskan alasan pekerjaan melalui remah.'),
              dict(id='nini_alasan',placement='onscreen',purpose='reassure',adds='Belum perlu diselesaikan sekarang; ini waktu berhenti.')],
       causality=dict(drivers=[
         dict(beat='masuk_nini',actor='nini',presentation='witnessed',result='relationship',
              routine='Nini masuk ke ruang papan menjelang gelap.',
              why_now='Bunyi ijuk di rumah menandakan anaknya masih menyapu.',
              trigger=dict(beat='kerja_berjalan',channel='sound'),consequences_in=['alamat'])],
         topics=[dict(cue=k,thread='menunda_sapu') for k in ['nini_warning','jawab_ayi','nini_alasan']],topic_bridges=[]),
       living=dict(holds=[],events=[dict(id='dengar_permintaan',kind='cue',cue='nini_warning')],
         tracks=[track('sweep','cucu','right_hand',('sapu_dulu',0.),('sapu_dulu',4.03),
                     'Sapu sudah bergerak pada first frame dan terus sampai bunyi sapaan diterima.'),
                 track('nini_walk','nini','body',('sapu_dulu',0.),('sapu_dulu',3.03),
                     'Nini berjalan masuk dari luar gambar, pelankan langkah lalu berhenti dekat Ayi.'),
                 track('boy_looks','cucu','head',('sapu_dulu',4.03),('sapu_dulu',4.44),
                     'Ayi mengangkat perhatian setelah sapaan benar-benar dijadwalkan.','dengar_permintaan')]))
    return script,n


def author(ep):
    people,w,t,words=fixture()
    script,n=sources(people,w,t,words)
    p=json_read(ep/'project.json')
    p.update(palette='late_dusk',fps=FPS,captions='burn',script_gate='cinematic',script_causality=True,
             living_scene=True,opening_gate=True,scene_start_gate=True)
    for k,v in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',script),('narrative',n)]:
        write(ep/(k+'.json'),v)
    sound(ep/'audio')
    (ep/'story.md').write_text('# Sapu di Waktu Sore\n\nAyi sedang menyapu saat Nini melangkah masuk dan meminta ia berhenti.\n',encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--episode',required=True)
    args=parser.parse_args()
    ep=episode(args.episode)
    if (ep/'story.md').read_text()!=(ROOT/'templates/empty/story.md').read_text():
        raise ValueError('Use init --living for a fresh scene-start rehearsal.')
    author(ep)
