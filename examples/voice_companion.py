"""Narrative accompaniment through development and aftermath; no voice synthesis."""
import argparse
from array import array
from math import sin,tau
from random import Random
import wave

from kampung.model import episode, untouched_story, write
from kampung.style import json_read
from . import voice_first_story as base
from .demo import cap, pos
from .screenplay_stories import beat
from .narrative_rehearsals import beat as moment

MIDDLE='Aku nggak mau Bapak mesti nyusul lagi.'
AFTER='Di kampung kami ada satu pantangan. Dulu kukira cuma akal-akalan.'
TITLE='Kalau Bapak Nyusul'
FPS=base.FPS

def ambience(path,duration):
    rng=Random(104)
    y=0.;data=array('h');sr=24000
    for j in range(round(sr*duration)):
        t=j/sr
        y=.98*y+.02*rng.uniform(-1,1)
        d=(t+.21)%1.75
        insects=.009*sin(tau*(1940*t+2.*sin(tau*.4*t)))*sin(tau*d/.72)**2 if d<.36 else 0.
        data.append(round(32767*(.055*y+insects)*min(1.,t*4,(duration-t)*3)))
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,sr,0,'NONE','not compressed'))
        w.writeframes(data.tobytes())

def author(ep,opening_only=False):
    base.author(ep)
    src=json_read(ep/'screenplay.json')
    n=json_read(ep/'narrative.json')
    t=json_read(ep/'treatment.json')
    sh={s['id']:s for s in t['shots']}
    # The spare path is easier to read under captions without the foreground fern.
    worlds=json_read(ep/'worlds.json')
    worlds[0].pop('dressing',None)
    src['narration'].update(approach='companion',
        connection='Deni accompanies the search with private memories and quietly leaves the strange sounds to speak for themselves.')
    src['brief'].update(title=TITLE,
        premise='Di jalan pulang yang ia kenal sejak kecil, Deni tak ingin Bapak menyusul. Ia harus memilih saat suara tak dikenal tahu namanya.',
        ending_image='Dia memilih diam di tepi jalan yang selama ini tak pernah membuatnya ragu.')
    # The original locally authored sound still arrives first. Give the
    # later thought physical action, then stop on the reply, not on the VO.
    earlier=sh['siul']['duration']
    sh['siul']['duration']=4.125
    a=sh['siul']['actors'][0]
    a.update(heading=0.,path=[pos(0,-.42,8.43),pos(1.89,-.42,8.43),
        pos(3.94,-.42,9.18),pos(4.125,-.42,9.18)],
        acting=[dict(t=0,act='idle',face='rear'),dict(t=1.89,act='walk',face='rear'),
                dict(t=3.94,act='idle',face='rear')],step_m=.27)
    for scene in ('balas','panggil','diam'):
        shot=sh[scene]
        shot['actors'][0]['path'][0]['at'][1]=9.18
        for camera in shot['camera']:
            camera['look'][2]+=.74
    sh['balas']['actors'][0].update(heading=0.,acting=[
        dict(t=0.,act='idle',face='rear'),
        dict(t=1.54,act='turn',face='rear',turn_to=145.,turn_seconds=1.03)])
    for scene in ('panggil','diam'):
        sh[scene]['actors'][0]['heading']=145.
    sh['diam']['duration']=4.75
    t['audio'][1]['start']+=sh['siul']['duration']-earlier
    total=sum(s['duration'] for s in t['shots'])
    src['brief']['duration_s']=total

    beats=src['scenes'][0]['beats']
    up=beat('kembali_melangkah',4.74,['bersiul'],'Deni bergerak lagi menyusuri pagar.',
            'Ia masih ingin pulang sendiri, sementara jalur belum memberi jawaban.',
            'body','siul',2.55,'actor','deni')
    up['evidence']['target']['activity']='walk'
    beats.insert(2,up)
    beats[3]['because'].append(up['id'])
    hush=beat('hening_sejenak',11.75,['nama_dipanggil'],'Tahan Deni yang belum bisa menemukan sumber suara.',
              'Ia memilih menunggu sebelum menjawab yang kedua kali.','silence','diam',.08,'actor','deni')
    hush['evidence']['hold']=.65
    beats.insert(-1,hush)
    beats[-1]['because']=[hush['id']]
    beats[-1]['evidence']['time']=1.25
    n['beats'].insert(2,moment(up['id'],'action','Keep the walking on screen; the voice can add a private reason rather than explain the gait.','escalation'))
    n['beats'].insert(-1,moment(hush['id'],'silence','Give the unseen call and Deni’s held response time to land.','reaction'))
    # A visual-led ending still makes sense if edited without the final line.
    beats[-1]['channel']='body'
    n['beats'][-1]['lead']='reaction'
    opening=next(c for c in src['cues'] if c['id']=='konteks_rumah')
    opening['text']='Dulu aku lewat sini hampir tiap sore.'
    sh['jalan']['captions'][0]['text']=opening['text']
    line=next(c for c in src['cues'] if c['id']=='konteks_pantangan')
    twice={**line,'id':'jangan_disusul','beat':up['id'],'text':MIDDLE,
           'timing':dict(shot='siul',start=1.96,end=4.08),
           'delivery':dict(intent='Confess a small private reason to get home first.',emotion='A little embarrassed.',
                           intensity=.29,pace='ordinary',volume='soft')}
    sh['diam']['captions']=[]
    if opening_only:
        src['cues'].remove(line)
        n['lines']=[q for q in n['lines'] if q['id']!='konteks_pantangan']
    else:
        sh['siul']['captions'].append(cap(1.96,4.08,MIDDLE))
        src['cues'].append(twice)
        n['lines'].append(dict(id='jangan_disusul',placement='narrator',purpose='interiority',
            adds='Deni is trying not to be fetched by his father again; the motive is not the sound or the act of walking.'))
        line.update(text=AFTER,timing=dict(shot='diam',start=.92,end=4.64))
        nline=next(k for k in n['lines'] if k['id']==line['id'])
        nline.update(purpose='reflection',adds='What Deni used to believe about a local taboo; he does not settle the identity of either sound.')
        sh['diam']['captions'].append(cap(.92,4.64,AFTER))
    ambience(ep/'audio'/'angin-dan-jangkrik.wav',total)
    t['audio'].append(dict(file='audio/angin-dan-jangkrik.wav',role='ambience',start=0.,duration=total,gain=-4.))
    for name,obj in [('worlds',worlds),('screenplay',src),('narrative',n),('treatment',t)]:
        write(ep/(name+'.json'),obj)
    (ep/'story.md').write_text('# '+TITLE+'\n\n'+src['brief']['premise']+
       '\n\nCaption timing rehearsal. The whistle-like Foley and the background texture are original local non-voice effects.\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--episode',required=True)
    p.add_argument('--opening-only',action='store_true',help='Show the editorial prompts, without implying intro-only is forbidden.')
    a=p.parse_args();ep=episode(a.episode)
    if not untouched_story(ep):
        raise ValueError('Use a fresh init --cinematic episode.')
    author(ep,a.opening_only)
