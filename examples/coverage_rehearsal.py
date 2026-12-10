"""An original, captioned directing rehearsal, with no generated or bundled voice."""
import argparse
from array import array
from math import sin,tau
from random import Random
import wave
from kampung.model import episode,write
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from .continuity_rehearsal import box,prop
from .demo import cam,cap,pos
from .screenplay_stories import cast,card,beat,brief,take
from .narrative_rehearsals import scene,beat as cue_beat
from .timber_story import timber,lamp,tree

FPS=30
LENGTH=13.5


def fx(out):
    def write_wave(file,length,fn):
        rate=24000
        data=array('h',(round(32767*max(-.95,min(.95,fn(i/rate)))) for i in range(round(rate*length))))
        with wave.open(str(out/file),'wb') as f:
            f.setparams((1,2,rate,0,'NONE','not compressed'));f.writeframes(data.tobytes())
    rng=Random(615);smooth=0.
    def outside(t):
        nonlocal smooth
        smooth=.93*smooth+.07*rng.uniform(-1.,1.)
        return smooth*.075+.009*sin(tau*62*t)
    def broom(t):
        win=min(1.,t/.19,(1.09-t)/.26)
        ripple=.43+.29*sin(tau*10.2*t)+.21*sin(tau*17.8*t)
        return max(0.,win)*(.155*rng.uniform(-1.,1.)*ripple+.020*sin(tau*210*t))
    write_wave('maghrib-air.wav',LENGTH,outside)
    write_wave('broom-on-boards.wav',1.09,broom)

def fixture(stage=False):
    house=timber('rumah_lipat',[0.,8.6],True)
    house['timber']['windows'][0]['state']='shuttered'
    house['timber']['windows'][1]['state']='shuttered'
    d=Deck.from_obj(house)
    def xyz(x,y,z):return list(d.point(x,d.floor+y,z))
    def at(x,z):
        q=xyz(x,0,z);return [q[0],q[2]]
    def key(t,eye,aim,lens=.54,anchor=.45,ease='linear'):
        return cam(t,xyz(*eye),xyz(*aim),lens,anchor,ease)
    def floor_poly(id,pts,color):
        return dict(id=id,kind='polygon',color=color,points=pts)
    w=dict(id='ruang_lipat',extent=56,wind=.07,atmosphere=dict(mist=.1,moon_strength=.26),
      objects=[house,lamp('pelita_lipat',house,'back',-.20,1.37,'inside',.88,2.35),
        prop('meja_lipat',at(-.37,.39),[box('atas','#876349',[-.24,.78,-.31],[.24,.85,.31]),
          *[box('k_'+str(i),'#745039',[a-.035,.01,b-.035],[a+.035,.79,b+.035])
            for i,(a,b) in enumerate([(-.19,-.26),(.19,-.26),(-.19,.26),(.19,.26)])]]),
        prop('kain_lipat',at(-.42,.39),[box('lipatan','#b58d72',[-.18,.851,-.17],[-.02,.876,.17]),
          {**floor_poly('tepi',[[-.02,.875,-.16],[.15,.875,-.16],[.15,.875,.16],[-.02,.875,.16]],'#d3a58b'),
           'pivot':[-.02,.875,0],'axis':'z','turn':[dict(t=0.,deg=0),dict(t=.42,deg=12),
            dict(t=1.57,deg=166,ease='smooth'),dict(t=1.80,deg=171,ease='smooth')]}]),
        prop('sapu',at(.19,.57),[box('gagang','#816449',[-.025,.115,-.022],[.025,.96,.022]),
          box('ikat','#82614b',[-.06,.115,-.04],[.06,.178,.04]),
          floor_poly('ijuk',[[-.055,.15,-.015],[.055,.15,-.015],[.123,.013,-.015],[-.126,.012,-.015]],'#786655'),
          *[dict(id='serat_'+str(i),kind='line',color='#9a8268',stroke=.007,
                    points=[[i*.010,.133,-.023],[i*.022,.013,-.027]]) for i in range(-4,5)]],anchor=[0,.09,0]),
        prop('remah',at(.36,.64),[
           dict(id='jatuh',kind='box',color='#dbb57a',points=[[.04,.75,-.03],[.085,.779,.005]],
                pivot=[.064,.43,-.01],axis='z',turn=[dict(t=0.,deg=0),dict(t=1.11,deg=0),
                  dict(t=1.40,deg=-179,ease='linear'),dict(t=3.53,deg=-179),dict(t=3.94,deg=-145,ease='linear')]),
           *[dict(id='remah_'+str(i),kind='box',color='#deba8a',
                  points=[[x,.017,z],[x+.021,.030,z+.02]],pivot=[-.04,.024,-.19],axis='y',
                  turn=[dict(t=0.,deg=0),dict(t=3.6+i*.047,deg=0),dict(t=3.94+i*.035,deg=-29-i*2,ease='smooth')])
             for i,(x,z) in enumerate([(-.04,-.044),(.007,-.033),(.075,.047),(-.14,.04),(.16,.059),(.076,-.09)])]
        ],anchor=[.016,.03,0]),
        prop('toples',at(1.18,.88),[box('kaca','#ab9374',[-.12,.49,-.095],[.12,.76,.095]),
            box('tutup','#875646',[-.127,.76,-.102],[.127,.796,.102])]),
        prop('bangku',at(1.22,.9),[box('atas','#705445',[-.27,.43,-.23],[.27,.49,.23]),
            box('alas','#624939',[-.055,.01,-.11],[.055,.43,.11])]),
        tree('pohon_sisi',-4.2,11.,5.6,2.5,18),tree('pohon_jauh',3.1,13.6,7.5,2.7,312)])
    people=[cast('nini','Nini','#77695d','scarf',1.53,'oval','older'),
            cast('cucu','Ayi','#658079','short_part',1.40,'oval','teen')]
    def person(who,x,z,heading,events,gesture=None):
        a=dict(id=who,path=[pos(0,*at(x,z))],heading=heading,contact='terrain',
          acting=[dict(t=t,act=ac,face='front',**opts) for t,ac,opts in events])
        if gesture:a['gestures']=gesture
        return a
    def reach(hand,t,touch,hold,end,where):
        return dict(hand=hand,start=t,touch=touch,hold=hold,end=end,at=xyz(*where))
    def ng(t=0,finish=False,working=False):
        events=[(0.,'idle',{})]
        if t:events.append((t,'look',dict(glance=-23.)))
        if finish:events=[(0,'look',dict(glance=-18.))]
        return person('nini',-.73,.20,91.,events,
                      [reach('left',.12,.43,1.49,1.90,(-.53,.929,.357))] if working else None)
    def cg(crouch='idle',ask=False):
        state=[(0.,crouch,{})]
        if ask:state+=[(1.03,'look',dict(glance=8.))]
        return person('cucu',.54,.52,-76.,state)
    def coverage(p,k,who,why,pair=True,eye=None):
        z=dict(purpose=p,watch=dict(kind=k,id=who),reason=why)
        if pair:z['axis']=dict(pair=['nini','cucu'],mode='maintain')
        if eye:z['eyeline']=eye
        return z
    def shot(id,txt,typ,sec,figs,cam_,p,k,target,why,pair=True,eye=None):
        z=take(w,id,txt,typ,sec,figs,cam_,target if k!='world' else None,
               coverage=coverage(p,k,target,why,pair,eye))
        return z
    wide=shot('dua_kerja','Nini melipat, Ayi makan kerupuk','establish',3.,
       [ng(working=True),person('cucu',.54,.52,-76.,[(0.,'hold',{}),(.92,'look',dict(glance=-11.)),
                  (2.10,'idle',{})],[reach('right',.18,.62,.92,1.35,(.46,1.186,.543))])],
       [key(0,(-.18,.99,-1.70),(-.20,.83,.32),.49,.45),
        key(3.,(-.04,.99,-1.67),(-.19,.83,.32),.50,.45,'smooth')],
       'place','world',w['id'],'Place the snack, low broom and folding table in one physical room before the separate actions.')
    insert=shot('sapu_remah','Ujung sapu menyapu remah; ijuk menggesek papan','insert',1.53,[ng(),cg()],
       [key(0,(.40,.55,-.18),(.27,.066,.61),.50,.43)],
       'detail','prop','sapu','Closer to the floor to prove which sound made Nini stop.',False)
    stop=shot('nini_dengar','Nini berhenti, lalu melirik','medium',1.70,[ng(.43),cg()],
       [key(0,(.27,1.39,-.55),(-.76,1.23,.25),.94,.46)],
       'reaction','actor','nini','Cut on the last scrape to see Nini stop before there is a warning.',True,'cucu')
    reverse=shot('ayi_tahan','Peringatan dari luar bingkai; Ayi berhenti','ots',3.10,[ng(finish=True),cg(ask=True)],
       [key(0,(-1.37,1.25,-.43),(.56,1.11,.52),.76,.45)],
       'exchange','actor','cucu','The warning belongs to Nini; let the shot stay with Ayi listening and then asking.',True,'nini')
    hold=shot('nini_pamali','Nini menahan jeda sebelum mengucapkan pamali','medium',4.17,[ng(finish=True),cg()],
       [key(0,(.32,1.37,-.40),(-.76,1.28,.22),.98,.46),
        key(4.17,(.16,1.37,-.30),(-.76,1.28,.22),.98,.46,'smooth')],
       'hold','actor','nini','One quiet push follows Nini from the plain warning to the uneasy reason, without cutting for each word.',True,'cucu')
    warning='Ulah disapuan ayeuna.'; answer='Da kotor, Ni.'; end='Geus peuting... pamali.'
    reverse['captions']=[cap(.20,1.64,warning),cap(1.96,2.97,answer)]
    hold['captions']=[cap(1.05,3.20,end)]
    shots=[wide,insert,stop,reverse,hold]
    if stage:
        for s in shots:
            s.pop('coverage',None)
            s['camera']=[key(0,(-.18,.99,-1.70),(-.2,.83,.32),.60,.45)]
            if s is not wide:s['type']='medium'
    # Rim rests on floor until a brief sweep, then the actor keeps hold at the stop.
    def grip(t,shot,x):
        return dict(shot=shot,t=t,at=xyz(x,0,.57),holder=dict(actor='cucu',hand='right',grip='gagang'))
    t=dict(shots=shots,audio=[dict(file='audio/maghrib-air.wav',role='ambience',start=0.,duration=LENGTH,gain=-3.),
             dict(file='audio/broom-on-boards.wav',role='fx',start=3.55,duration=1.09,gain=-2.)],
      continuity=dict(props=[dict(world=w['id'],prop='sapu',grips=[dict(id='gagang',at=[0,.91,0])],keys=[
          dict(shot='dua_kerja',t=0.,at=xyz(.19,0,.57),rest=dict(kind='ground')),grip(.22,'sapu_remah',.19),
          grip(.55,'sapu_remah',.19),grip(1.3333333333333333,'sapu_remah',.41),grip(0.,'nini_dengar',.41)])]))
    # Every track key uses a real 30fps frame.
    for k in t['continuity']['props'][0]['keys']:k['t']=round(k['t']*FPS)/FPS
    return people,w,t,(warning,answer,end)


def sources(people,w,t,words):
    question='sapu_malam'
    events=[
      beat('ada_remah',0,[],'Nini melipat kain di meja; remah kerupuk Ayi jatuh ke lantai.',
           'Ayi melihat sesuatu yang perlu dibersihkan.','environment','dua_kerja',1.45,'world',w['id'],opens=[question]),
      beat('ijuk',3,['ada_remah'],'Ijuk menyentuh papan dan menyapu remah; satu deret remah pindah.',
           'Bunyinya menarik perhatian Nini.','sound','sapu_remah',.91,'prop','sapu',part='ijuk',
           sound_binding=dict(cue=1,role='fx'),set_up=[question]),
      beat('nini_berhenti',4.6,['ijuk'],'Nini berhenti dan melihat Ayi dengan serius.',
           'Pekerjaan biasa mendadak tidak boleh diteruskan.','body','nini_dengar',.72,'actor','nini',activity='look'),
      beat('dilarang',6.5,['nini_berhenti'],'Dengar larangan Nini sambil melihat Ayi menahannya.',
           'Ayi tak mengerti kenapa harus membiarkan lantai kotor.','dialogue','ayi_tahan',.51,'actor','cucu'),
      beat('menjawab',8.7,['dilarang'],'Ayi menjawab tanpa meneruskan gerakan sapu.',
           'Nini sekarang perlu menjelaskan alasan larangan.','dialogue','ayi_tahan',2.4,'actor','cucu'),
      beat('arti_larangan',10.2,['menjawab'],'Nini menimbang dulu baru bilang pamali.',
           'Pertanyaan terjawab tanpa mengumumkan gangguan di luar rumah.','dialogue','nini_pamali',1.60,'actor','nini',
           closes=[dict(question=question,outcome='Nini menganggap menyapu ketika hari gelap sebagai pamali.')])]
    timings=[('larangan','dilarang','nini','cucu','ayi_tahan',.20,1.64,words[0],'Larangan timbul dari suara di lantai, tidak dari ceramah.'),
             ('membela','menjawab','cucu','nini','ayi_tahan',1.96,2.97,words[1],'Jawab dari alasan awam: remahnya masih ada.'),
             ('arti','arti_larangan','nini','cucu','nini_pamali',1.05,3.20,words[2],'Jeda sebelum pamali. Tegas tapi tidak membentak.')]
    script=dict(schema_version=1,
      brief=brief('Remah di Papan','Satu kerupuk membuat Ayi menyapu saat Nini melipat kain.',
       'Penonton drama keluarga pendek','Rutinitas dan aturan rumah','Wajar, lalu ganjil',
       'Rumah papan kampung, sore lambat','Dari kegiatan Ayi lalu kawatir Nini.',
       'Selesaikan remah tanpa menambah kerja Nini.','Jika tidak menyapu, lantai dibiarkan kotor.',
       LENGTH,'drama','sound',['setup_conflict_resolution'],'Bunyi sapu yang biasa menjadi alasan untuk berhenti.',
       'definitive',['keluarga','rumah','pamali'],'Nini berhenti melipat dan menunggu Ayi menahan sapu.'),
      narration=dict(mode='none'),
      characters=[card('nini','Nini','Sudah hafal pekerjaan sore.','Sayang tapi langsung melarang.',
          'Ayi berhenti menyapu ketika sudah gelap.','Ayi menyapu terus.','Tidak mudah menjelaskan keyakinannya.',
          'Lantai kotor; aturan dianggap lebih penting.','Bahasa Sunda sehari-hari.','Dari sibuk ke perhatian penuh.'),
        card('cucu','Ayi','Habis ngemil di dekat meja.','Ingin ikut beres-beres tanpa disuruh.',
          'Bersihkan remah.','Nini mengira ia membiarkan kotor.','Kadang salah baca aturan.',
          'Ingin bersih, tapi ditegur.','Ringan, pakai Ni.','Dari spontan menyapu ke sadar aturan.')],
      questions=[dict(id=question,kind='central',question='Mengapa pekerjaan biasa itu dihentikan?',ending='answer')],
      facts=[],states=[],scenes=[dict(id='sore_dalam_rumah',world=w['id'],clock=0.,time_of_day='Sore mulai gelap',
       cast=['nini','cucu'],objective='Bersihkan lantai tanpa mengganggu Nini.',conflict='Kebersihan dan pantangan bertabrakan.',
       emotion='Hangat ke diam',entry_cut='hard',shots=[s['id'] for s in t['shots']],beats=events)],
      cues=[dict(id=i,beat=b,channel='dialogue',speaker=s,listener=l,text=x,display='caption',
                 timing=dict(shot=sh,start=a,end=z),playback=dict(kind='timing_only'),
                 delivery=dict(intent=m,emotion='Natural dan pelan',intensity=.27,pace='ordinary',volume='normal'))
            for i,b,s,l,sh,a,z,x,m in timings])
    n=dict(schema_version=1,language='su-ID',
       scenes=[scene('sore_dalam_rumah','Saksikan alasan kecil jadi pertanyaan tentang kebiasaan.',
        [('nini','Melipat kain, lalu menghentikan sapu.'),('cucu','Bersihkan lantai yang baru kotor.')],
        'Mereka sibuk dengan urusan masing-masing.','Bunyi sapu membuat Nini menegur Ayi.',
        'Jawaban ditahan sebentar agar aturan itu terasa berbeda dari pekerjaan biasa.','observational')],
       beats=[cue_beat(k,ch,reason,rhythm) for k,ch,reason,rhythm in [
        ('ada_remah','environment','Lihat meja, kain, tangan dan lantai yang dipakai.','orientation'),
        ('ijuk','sound','Bunyi gesekan membuktikan petunjuk penyebab, bukan narasi pengganti.','ordinary'),
        ('nini_berhenti','action','Nini berhenti melipat dan mengalihkan perhatian.','uncertainty'),
        ('dilarang','offscreen_dialogue','Ayi mendengar larangan lalu menunjukkan alasannya.','discovery'),
        ('menjawab','dialogue','Tetap bersama Ayi saat ia menjawab, tanpa potongan baru.','ordinary'),
        ('arti_larangan','dialogue','Beri jeda untuk Nini memilah jawabannya.','resolution')]],
       lines=[dict(id='larangan',placement='offscreen',purpose='request',adds='Meminta Ayi menunda menyapu tanpa alasan dulu.'),
              dict(id='membela',placement='onscreen',purpose='deflect',adds='Ayi menjelaskan kenapa ia mulai menyapu.'),
              dict(id='arti',placement='onscreen',purpose='other_dialogue',adds='Nini menganggap sudah malam dan ada pantangan.')],
       voices=[dict(speaker='nini',identity='Nenek Sunda di rumah sendiri',register='Sunda sehari-hari, nada rendah.'),
               dict(speaker='cucu',identity='Cucu yang akrab dengan Nini',register='Bicara ringan, menyebut Ni. untuk Nini.')],
       causality=dict(drivers=[dict(beat='ijuk',actor='cucu',presentation='witnessed',result='relationship',
           routine='Ayi biasanya menyapu sendiri kalau remah jatuh.',
           why_now='Remah dari kerupuknya baru jatuh. Ia sudah tahu sapu ada dekatnya.',
           trigger=dict(beat='ada_remah',channel='picture'),consequences_in=['nini_berhenti'])],
          topics=[dict(cue=i,thread='sapu') for i in ('larangan','membela','arti')],topic_bridges=[]))
    return script,n


def author(ep,stage=False):
    people,w,t,words=fixture(stage)
    script,n=sources(people,w,t,words)
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='late_dusk',fps=FPS,captions='burn',script_gate='cinematic',script_causality=True)
    for k,v in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',script),('narrative',n)]:
        write(ep/(k+'.json'),v)
    fx(ep/'audio')
    (ep/'story.md').write_text('# Remah di Papan\n\nRemah kerupuk jatuh. Ijuk menyentuh papan dan Nini berhenti melipat.\n',encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--episode',required=True)
    p.add_argument('--stage',action='store_true',help='Flat coverage control: identical action and edit clock.')
    args=p.parse_args();e=episode(args.episode)
    if (e/'story.md').read_text()!=(ROOT/'templates/empty/story.md').read_text():
        raise ValueError('Use init --causal to start a fresh, isolated rehearsal.')
    author(e,args.stage)
