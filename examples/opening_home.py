"""Original short opener: the audience meets the place, then Deni and Laras already walk."""
import argparse
from array import array
from math import sin,tau
from random import Random
import wave
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from kampung.world import World
from kampung import motion
from .demo import cam,cap,pos
from .living_home import blocking
from .screenplay_stories import beat,brief,card,take
from .narrative_rehearsals import beat as narrative_beat,scene

FPS=30; PLACE=2.3; WALK=6.; STEPS=4.; LENGTH=PLACE+WALK+STEPS

def rename(x):
    if isinstance(x,str):return x.replace('sari','laras').replace('Sari','Laras')
    if isinstance(x,(tuple,list)):return [rename(y) for y in x]
    if isinstance(x,dict):return {k:rename(v) for k,v in x.items()}
    return x

def ambience(path):
    # Original air bed and three distant insect-like sounds; not speech.
    rg=Random(402);air=texture=0.; samples=array('h');rate=24000
    for i in range(round(LENGTH*rate)):
        t=i/rate;n=rg.uniform(-1.,1.)
        air=.969*air+.031*n
        texture=.998*texture+.002*n
        bed=.075*(.6+.2*sin(tau*.43*t))*air+.21*texture
        for ping in (.41,1.12,2.05,4.42,6.8,9.61):
            d=(t-ping)/.082
            if 0.<d<1.:
                bed+=.011*sin(d*3.14159265)**2*sin(tau*(2160.+130*d)*(t-ping))
        samples.append(round(max(-.8,min(.8,bed))*32767*min(1.,t*25,(LENGTH-t)*4.)))
    with wave.open(str(path),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','not compressed'));wav.writeframes(samples.tobytes())

def staged():
    people,w,t=rename(blocking())
    people=[a for a in people if a['id'] in ('deni','laras')]
    house=next(q for q in w['objects'] if q['kind']=='timber_house')
    d=Deck.from_obj(house);earth=World(w)
    track,steps=t['shots'][:2]
    for a in steps['actors']:
        final=motion.sample(a['path'],STEPS-1/FPS,'at')
        a['path']=[p for p in a['path'] if p['t']<STEPS-1/FPS]+[pos(STEPS-1/FPS,*final,'linear')]

    drift=[]
    for a in track['actors']:
        x,z=a['path'][0]['at']
        drift.append({**{k:a[k] for k in ('id','heading','step_m','contact')},
              'path':[pos(0,x-.02,z-1.12),pos(PLACE-1/FPS,x,z,'linear')],
              'acting':[dict(t=0,act='walk',face='rear')]})
    def snap(t,e,k,lens,ease='linear'):
        return cam(t,list(d.point(*e)),list(d.point(*k)),lens,.47,ease)
    track['camera']=[snap(0,(-2.57,1.76,-10.71),(-.12,1.37,-8.93),.495),
                     snap(WALK,(-2.34,1.82,-8.09),(-.01,1.41,-5.95),.495,'smooth')]
    establish=take(w,'suasana','Pelita dan tanah sore sebelum tokoh terlihat','establish',PLACE,drift,
         [snap(0,(-3.12,1.91,-7.51),(-.02,1.48,-2.10),.523),
          snap(PLACE,(-2.55,1.91,-7.50),(-.05,1.48,-2.09),.523,'smooth')],
         house['id'])
    props=[]
    for p in t['continuity']['props']:
        old=[k for k in p['keys'] if (k['shot']==track['id'] or k['shot']==steps['id'] and k['t']<STEPS)]
        seated=old[0]
        actor=next(a for a in drift if a['id']==seated['holder']['actor'])
        x2,z2=motion.sample(actor['path'],PLACE-1/FPS,'at')
        base=earth.path_support((x2,z2),continuous=True)
        keys=[]
        for f in range(0,round(PLACE*FPS),10):
            now=f/FPS
            x,z=motion.sample(actor['path'],now,'at');sx,sy,sz=seated['at']
            at=[sx+x-x2,sy+earth.path_support((x,z),continuous=True)-base,sz+z-z2]
            keys.append(dict(shot='suasana',t=now,at=at,holder=seated['holder'],ease='linear'))
        keys.append(dict(shot='suasana',t=PLACE-1/FPS,at=seated['at'],holder=seated['holder'],ease='linear'))
        props.append({**p,'keys':keys+old})
    return people,w,dict(shots=[establish,track,steps],
                  continuity=dict(props=props),
                  audio=[dict(file='audio/angin-halaman.wav',role='ambience',start=0.,duration=LENGTH,gain=-4.)])


def sources(people,w,t):
    sh={x['id']:x for x in t['shots']}
    place='Di kampung kami, pelita menyala duluan.'
    sh['suasana']['captions']=[cap(.12,2.19,place)]
    sh['suasana']['title_overlay']=dict(text='Jalan Pulang',start=.14,end=2.24,style='horror',
                                           size='large',subtitle='Sebelum Magrib')
    line='Sore itu, Deni dan Laras baru pulang dari kota.'
    sh['pematang']['captions']=[cap(0.,3.35,line)]
    soon='Kang, akhirnya sampai juga.'
    sh['langkah']['captions']=[cap(1.0,2.70,soon)]
    Q='apakah_sampai'
    beats=[
     beat('suasana_awal',0,[],'Bentang halaman dan pelita diperkenalkan sebelum suara orang.',
           'Rumah menjadi tujuan visual yang sudah dikenal.','environment','suasana',1.20,'world',w['id'],opens=[Q]),
     beat('jalan_dulu',3,['suasana_awal'],'Deni dan Laras sudah sedang berjalan ketika kita potong mendekat.',
           'Penonton tahu siapa yang kembali dan dari mana.','body','pematang',1.04,'actor','laras',set_up=[Q]),
     beat('dekat_rumah',9,['jalan_dulu'],'Laras mempercepat langkah ketika tangga sudah dekat.',
           'Setelah jalan yang panjang, mereka hampir menyentuh teras.','dialogue','langkah',1.60,'actor','laras',
           closes=[dict(question=Q,outcome='Mereka sampai di kaki tangga sambil masih bergerak menuju rumah.')])]
    def cue(k,b,channel,who,shot,start,end,words,intent,listener=None):
        out=dict(id=k,beat=b,channel=channel,speaker=who,text=words,display='caption',
          timing=dict(shot=shot,start=start,end=end),playback=dict(kind='timing_only'),
          delivery=dict(intent=intent,emotion='Akrab, leganya pelan.',intensity=.22,pace='ordinary',volume='normal'))
        if listener:out['listener']=listener
        return out
    script=dict(schema_version=1,
        brief=brief('Perkenalan: Sampai Sebelum Magrib','Halaman dan pelita dikenalkan, baru Deni dan Laras tampak pulang dari kota.',
          'Penonton drama keluarga','Pulang sebagai pengalaman tempat, bukan daftar kejadian','Lelah dan lega',
          'Halaman tanah kampung ketika sore turun','Dari tempat, lalu berjalan bersama kedua tokoh.',
          'Sampai di kaki tangga sebelum gelap.','Mereka telah lama berada di jalan.',LENGTH,'drama','emotion',
          ['setup_conflict_resolution'],'Kenali tempat tujuan terlebih dulu, lalu lihat siapa yang menuju ke sana.',
          'definitive',['kampung','pulang','sore'],'Dua tokoh mendekati tangga yang sudah terlihat sejak awal.'),
        narration=dict(mode='first_person',voice='deni'),
        characters=[card(a['id'],a['name'],'Baru pulang dari kota.','Akrab dan memperhatikan orang lain.',
            'Mendekati rumah yang telah lama ditinggal.','Rumah mungkin sudah sepi.',
            'Lelah namun tidak ingin mengeluh.','Perjalanan sudah panjang.','Ragam percakapan ringan.',
            'Dari penat perjalanan menjadi lega melihat rumah.') for a in people],
        facts=[],states=[],questions=[dict(id=Q,kind='central',question='Apakah mereka segera mencapai rumah?',ending='answer')],
        scenes=[dict(id='first_home',world=w['id'],clock=0.,time_of_day='Sore hampir magrib',cast=['deni','laras'],
          objective='Jalan dari halaman menuju rumah.',conflict='Perjalanan panjang menjelang malam.',
          emotion='Suasana tenang lalu diisi orang yang ingin sampai.',entry_cut='hard',shots=list(sh),beats=beats)],
        cues=[cue('kenalkan_kampung','suasana_awal','narration','deni','suasana',.12,2.19,place,
                  'Kenalkan kebiasaan tempat, tidak menyebut siapa yang datang.'),
              cue('intro_kota','jalan_dulu','narration','deni','pematang',0.,3.35,line,
                  'Beri asal perjalanan tanpa menceritakan langkah yang tampak.'),
              cue('akhirnya','dekat_rumah','dialogue','laras','langkah',1.,2.70,soon,
                  'Ucapkan sambil mengecilkan jarak ke tangga.','deni')])
    n=dict(schema_version=1,language='id-ID',
      scenes=[scene('first_home','Kenali rumah dulu, lalu ikut pulang.',
        [('deni','Bantu Laras mencapai rumah dengan aman.'),('laras','Cepat sampai setelah perjalanan panjang.')],
        'Rumah menjadi lingkungan yang tenang.','Kini rumah menjadi tujuan kedua orang yang sedang mendekat.',
        'Akhir excerpt tiba dekat kaki tangga, siap untuk lanjutan di teras.','observational')],
      beats=[narrative_beat(k,l,r,p) for k,l,r,p in [
        ('suasana_awal','environment','Pelita sudah menyala, tanah dan tangga menjelaskan lokasi.','orientation'),
        ('jalan_dulu','action','Konteks asal kota mengiringi langkah yang sudah berjalan.','ordinary'),
        ('dekat_rumah','dialogue','Orang yang mengucap tetap bergerak ke arah sebelumnya.','relief')]],
      lines=[dict(id='kenalkan_kampung',placement='narrator',purpose='context',adds='Kebiasaan warga menyalakan pelita menjelang sore.'),
             dict(id='intro_kota',placement='narrator',purpose='memory',adds='Asal perjalanan dari kota tidak diketahui lewat gambar halaman.'),
             dict(id='akhirnya',placement='onscreen',purpose='connect',adds='Laras lega karena tangga sudah terlihat.')],
      voices=[dict(speaker=a['id'],identity=f"{a['name']} yang pulang dari kota.",register='Bahasa akrab sehari-hari tanpa nada pengumuman.') for a in people],
      causality=dict(drivers=[dict(beat='jalan_dulu',actor='laras',presentation='witnessed',result='information',
               routine='Laras mengikuti jalur tanah menuju kaki tangga setiap ia pulang.',
               why_now='Ia sudah sampai jalur rumah yang dikenali, sehingga langkahnya menuju pintu.',
               trigger=dict(beat='suasana_awal',channel='picture'),consequences_in=['dekat_rumah'])],
              topics=[dict(cue='akhirnya',thread='sampai')],topic_bridges=[]),
      living=dict(holds=[],events=[dict(id='temui_mereka',kind='cue',cue='intro_kota')],
          tracks=[{'id':f'{a}_melangkah','actor':a,'lane':'body','role':'primary',
             'from':dict(shot='pematang',t=0.),'to':dict(shot='langkah',t=STEPS),
             'intent':'Jalan tetap berlanjut di bawah konteks dan dialog, bukan setelah suara berhenti.'} for a in ('deni','laras')]),
      opening=dict(mode='place_first',shot='suasana',place_vo=['kenalkan_kampung'],
          reason='Pelita, langkah tangga dan tanah lebih dulu memperkenalkan rumah. Baru potong ke dua orang yang sudah bergerak.',
          entry=dict(shot='pematang',actors=['deni','laras'],activity='walking',cue='intro_kota')))
    return script,n

def author(ep):
    people,w,t=staged()
    src,n=sources(people,w,t)
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='late_dusk',fps=FPS,captions='burn',script_gate='cinematic',script_causality=True,
             living_scene=True,opening_gate=True)
    for k,v in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',src),('narrative',n)]:
        write(ep/(k+'.json'),v)
    ambience(ep/'audio'/'angin-halaman.wav')
    (ep/'story.md').write_text('# Perkenalan: Sampai Sebelum Magrib\n\nLihat tempat lebih dulu; Deni dan Laras sudah bergerak saat diperkenalkan.\n',encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    e=episode(p.parse_args().episode)
    if not untouched_story(e):raise ValueError('Start with a new init --living episode.')
    author(e)
