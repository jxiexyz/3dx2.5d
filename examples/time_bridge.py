"""A 17.9-second time-ellipsis rehearsal, with caption timing and local ambience only."""
import argparse
from copy import deepcopy
from . import opening_home as base
from .screenplay_stories import beat
from .narrative_rehearsals import scene, beat as moment
from .demo import cap
from kampung.model import episode, untouched_story, write
from kampung.style import ROOT, json_read

NIGHT_LENGTH = 5.6
NIGHT = 'halaman_malam'
LINE = 'Empat jam kemudian. Biasanya aku udah cari alasan buat balik ke kota.'

def author(ep, bad=None):
    people,w,t=base.staged()
    # Keep the exercise on story time, not an unshown bag handoff.
    bags={p['prop'] for p in t.pop('continuity')['props']}
    w['objects']=[o for o in w['objects'] if o['id'] not in bags]
    src,n=base.sources(people,w,t)
    duration=base.LENGTH+NIGHT_LENGTH
    n['scenes'][0]['start']=dict(mode='place',reason='The house, yard and lamp establish what home means before the walk.')
    sh=t['shots'][0]
    sh['title_overlay'].update(text='Pelita di Rumah',subtitle='Menjelang Malam')
    wide=deepcopy(sh)
    wide.update(id=NIGHT,beat='Same yard and lamp, once the evening is over.',duration=NIGHT_LENGTH,
                palette='rimba_night',actors=[])
    # Keep the evening composition as the spatial reference. At night the camera
    # is locked, the background is dark and the practical becomes the key.
    wide['camera']=wide['camera'][-1:]
    wide['camera'][0]['t']=0.
    wide.pop('title_overlay',None)
    wide['captions']=[cap(.55,5.23,LINE)]
    t['shots'].append(wide)
    src['brief'].update(title='Pelita di Rumah',duration_s=duration,
        premise='Deni dan Laras akhirnya pulang. Empat jam kemudian, kebiasaan Deni untuk segera balik ke kota terasa tidak lagi perlu.',
        ending_image='Pelita di rumah yang sama lebih terang daripada langit; untuk sekali ini Deni tidak buru-buru pulang ke kota.')
    # The outgoing beat is at story second 9. This marker is exactly four
    # hours later; the film jumps between the two without padding the edit.
    b=beat('malam_tiba',0,['dekat_rumah'],'Halaman yang sama kini kosong. Hanya pelita masih menyala.',
           'Yang tadi hanya tempat singgah sekarang menjadi tempat Deni ingin tinggal.',
           'environment',NIGHT,.55,'world',w['id'])
    src['scenes'].append(dict(id='rumah_malam',world=w['id'],clock=14409,time_of_day='Malam, empat jam sesudah dekat tangga',
        cast=[],objective='Rasakan keputusan Deni tanpa menampilkan langkah yang sama dua kali.',
        conflict='Rumah lama kini bersaing dengan kebiasaan lama Deni untuk buru-buru kembali.',
        emotion='Keheningan yang tidak membuatnya ingin pergi.',entry_cut='hard',shots=[NIGHT],beats=[b]))
    src['cues'].append(dict(id='pilih_tinggal',beat=b['id'],channel='narration',speaker='deni',
        text=LINE,display='caption',timing=dict(shot=NIGHT,start=.55,end=5.23),
        playback=dict(kind='timing_only'),delivery=dict(intent='Ingat kebiasaan buru-buru, bukan menjelaskan gelapnya halaman.',
            emotion='Jujur dan sedikit heran pada diri sendiri.',intensity=.25,pace='ordinary',volume='soft')))
    n['scenes'].append(scene('rumah_malam','Give the return a different emotional meaning once the hours have passed.',[],
        'Home was a place to stop for a moment.','The possibility of staying has become familiar.',
        'Leave the final feeling to the lit doorway and the local insect bed.','observational',
        start=dict(mode='place',reason='Reorient the viewer on the same porch without respawning the actors in front of it.')))
    n['beats'].append(moment(b['id'],'environment','Use the porch and lamp as visible anchors, not a time card.','aftermath'))
    n['lines'].append(dict(id='pilih_tinggal',placement='narrator',purpose='reflection',
        adds='How he used to make up a reason not to stay, and how much time passed. Neither is visible as an action.'))
    n['ellipses']=[dict(**{'from':'dekat_rumah','to':b['id']},elapsed_seconds=14400,carry=b['id'],
        signal='lighting',voice_cue='pilih_tinggal',reason='Skip settling in after they come home; return to the same porch as night falls.')]
    if bad=='clock': n['ellipses'][0]['elapsed_seconds']=10800
    if bad=='light': wide['palette']='late_dusk'
    if bad=='carry': b['because']=[]
    if bad=='recap':
        words=b['action']
        src['cues'][-1]['text']=words
        wide['captions'][0]['text']=words
    if bad=='silent':
        src['cues'].pop()
        wide['captions']=[]
        n['lines'].pop()
        n['ellipses'][0].pop('voice_cue')
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='late_dusk',fps=base.FPS,script_gate='cinematic',script_causality=True,
             living_scene=True,opening_gate=True,scene_start_gate=True)
    from array import array
    from random import Random
    from math import sin,tau
    import wave
    # Local insect-like night texture, not imitation or synthesis of speech.
    sr=24000; rng=Random(77); smoothed=0.; samples=array('h')
    for i in range(round(sr*NIGHT_LENGTH)):
        tm=i/sr; smoothed=.995*smoothed+.005*rng.uniform(-1,1)
        cycle=(tm+.36)%1.37
        ping=(sin(tau*2114*tm)+.3*sin(tau*2900*tm))*.004*(sin(tau*9*tm)**4) if .04<cycle<.45 else 0.
        samples.append(round(32767*(smoothed*.085+ping)*min(1.,tm*12,(NIGHT_LENGTH-tm)*6)))
    with wave.open(str(ep/'audio'/'night-yard.wav'),'wb') as v:
        v.setparams((1,2,sr,0,'NONE','not compressed'));v.writeframes(samples.tobytes())
    base.ambience(ep/'audio'/'angin-halaman.wav')
    t['audio'].append(dict(file='audio/night-yard.wav',role='ambience',start=base.LENGTH,duration=NIGHT_LENGTH,gain=-1.))
    for k,v in [('project',p),('cast',people),('worlds',[w]),('treatment',t),('screenplay',src),('narrative',n)]:
        write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Pelita di Rumah\n\n'+src['brief']['premise']+'\n',encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--episode',required=True)
    p.add_argument('--bad',choices=('clock','light','carry','recap','silent'))
    args=p.parse_args();ep=episode(args.episode)
    if not untouched_story(ep):
        raise ValueError('Use a new init --living episode.')
    author(ep,args.bad)
