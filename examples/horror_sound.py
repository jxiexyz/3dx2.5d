"""Original local nonvoice horror mix: clue, contrast, reveal, aftermath."""
import argparse
from array import array
from math import exp, sin, tau
from random import Random
import sys
import wave

from kampung.model import episode, untouched_story, write
from kampung.style import json_read
from kampung.sound_direction import RATE
from . import ghost_staging_rehearsal
from .demo import pos


def _save(file,length,design):
    samples=array('h')
    for j in range(round(length*RATE)):
        v=design(j/RATE)
        samples.append(round(32767*min(.99,max(-.99,v))))
    if sys.byteorder!='little':
        samples.byteswap()
    with wave.open(str(file),'wb') as h:
        h.setparams((1,2,RATE,0,'NONE','not compressed'))
        h.writeframes(samples.tobytes())


def assets(folder,duration,quiet):
    rng=Random(816);a=b=c=0.
    def yard(t):
        nonlocal a,b
        x=rng.uniform(-1.,1.)
        a=.988*a+.012*x
        b=.84*b+.16*x
        side=(t+.86)%1.91
        grass=.012*exp(-((side-.18)/.105)**2)*b
        life=(.83+.17*sin(tau*.32*t))
        return min(1.,t*24,(duration-t)*8)*(.17*a*life+grass)
    def wood(t):
        nonlocal c
        c=.63*c+.37*rng.uniform(-1.,1.)
        hit=lambda x: (min(1.,x/.013)*exp(-x*10.) if x>0 else 0.)
        rub=(sin(tau*(175*t+42*t*t))+.19*sin(tau*346*t))*.11
        return (.21*c+rub)*(hit(t)+.54*hit(t-.16))*.65*(1.-min(1.,t/.46))
    def uneven(t):
        a=min(1.,t/.65)*min(1.,max(0.,(2.86-t)/.29))
        return a*(.073*sin(tau*72*t)+.054*sin(tau*104.3*t)+.035*sin(tau*112.1*t))*.54
    def impact(t):
        nonlocal a,b
        x=rng.uniform(-1,1)
        a=.82*a+.18*x;b=.43*b+.57*a
        onset=min(1.,t/.0025)
        click=.22*b*exp(-t*58.)
        thud=.53*sin(tau*(124*t-250*t*t))*exp(-t*16.5)
        wood=.21*sin(tau*262*t)*exp(-t*45.)
        return onset*(thud+wood+click)*min(1.,max(0.,(.58-t)/.07))
    def tail(t):
        return min(1.,t/.12)*(.117*sin(tau*(108*t+2.8*sin(tau*.65*t)))+
             .087*sin(tau*126*t)+.029*sin(tau*241*t))*exp(-t*2.93)*min(1.,max(0.,(1.58-t)/.17))
    _save(folder/'semilir-kebun.wav',duration,yard)
    _save(folder/'pita-kayu.wav',.46,wood)
    _save(folder/'luruh-rendah.wav',2.86,uneven)
    if not quiet:
        a=b=0.
        _save(folder/'benturan-pendek.wav',.58,impact)
        _save(folder/'gaung-redam.wav',1.58,tail)


def author(ep,quiet=False,early=False):
    ghost_staging_rehearsal.author(ep,'pocong')
    src=json_read(ep/'screenplay.json')
    n=json_read(ep/'narrative.json')
    t=json_read(ep/'treatment.json')
    project=json_read(ep/'project.json')
    fps=project['fps']
    shots={s['id']:s for s in t['shots']}
    shots['jalan']['duration']=3.5
    actor=next(a for a in shots['jalan']['actors'] if a['id']=='dani')
    actor.update(heading=0.,contact='terrain',step_m=.29,
                 path=[pos(0,-.47,7.43),pos(1.65,-.47,8.43),pos(3.5,-.47,8.43)],
                 acting=[dict(t=0,act='walk',face='rear'),dict(t=1.65,act='look',face='rear',glance=12.)])
    frag=next(a for a in shots['jalan']['actors'] if a['id']=='simpul')
    frag['apparition'].update(start=1.72,end=2.30)
    shots['pita']['duration']=3.75
    shots['penjaga']['duration']=2.75
    shots['penjaga']['actors'][0]['apparition']['end']=2.64
    shots['tidak_lewat']['duration']=3.5
    shots['tidak_lewat']['actors'][0]['heading']=0.
    reach=round(shots['jalan']['duration']*fps)+round(shots['pita']['duration']*fps)
    length=sum(round(s['duration']*fps) for s in t['shots'])/fps
    src['brief'].update(title='Bukan Simpulku',duration_s=length)
    src['scenes'][-1]['beats'][-1]['evidence']['hold']=.65
    n['language']='id-ID'
    # Do not place a stinger in the hint or on every apparition. The same
    # cut can be played silently except for the altered ambience.
    t['audio']=[
        dict(file='audio/semilir-kebun.wav',role='ambience',start=0.,duration=length,gain=-7.),
        dict(file='audio/pita-kayu.wav',role='fx',start=4.22,duration=.46,gain=-9.),
        dict(file='audio/luruh-rendah.wav',role='music',start=4.35,duration=2.86,gain=-11.)]
    q=[
        dict(id='kebun_biasa',audio=0,function='ambience',intent='Keep a quiet dry air bed so we recognize the normal place before it thins.'),
        dict(id='pita_meraba',audio=1,function='clue',pan=-.43,intent='A small authored wood/ribbon clue near the viewed marker. This is not a warning strike.'),
        dict(id='rasa_ganjil',audio=2,function='unease',pan=.16,intent='A short harmonic pressure layer without a countdown or a second preview of the reveal.')]
    if not quiet:
        t['audio'].extend([
            dict(file='audio/benturan-pendek.wav',role='fx',start=(reach-int(early))/fps,duration=.58,gain=-9.),
            dict(file='audio/gaung-redam.wav',role='fx',start=reach/fps+.10,duration=1.58,gain=-10.)])
        q.extend([dict(id='lihat_dulu',audio=3,function='stinger',reveal='bayang_pasangan',pan=.08,
             intent='One bounded hit only when the full figure is first visible. No preview onset or follow-up jab.'),
            dict(id='akhir_redam',audio=4,function='aftershock',pan=.25,
             intent='Let an indistinct short ring ease into the quieter held aftermath, not a repeat of the hit.')])
    t['sound_direction']=dict(intent='Ordinary air, one spatial clue, unease and subtraction, then the evidence and a quiet consequence.',
       cues=q,dips=[dict(id='kurangi_udara',intent='Let the marker comparison breathe; remove competing bed energy, not the wood clue.',
          **{'from':dict(shot='pita',t=2.50),'to':dict(shot='penjaga',t=1.),
             'dB':-24.,'attack':.26,'release':.44}),
          dict(id='sisa_sunyi',intent='Keep the chosen route feeling empty after the figure is gone.',
            **{'from':dict(shot='penjaga',t=2.0),'to':dict(shot='tidak_lewat',t=round(3.25*fps)/fps),
               'dB':-13.,'attack':.27,'release':.55})])
    assets(ep/'audio',length,quiet)
    for key,value in [('treatment',t),('screenplay',src),('narrative',n)]:
        write(ep/(key+'.json'),value)
    (ep/'story.md').write_text('# Bukan Simpulku\n\nDani mengenali jalur dan pita yang pernah ia pasang. Bentuk yang sama membuatnya memilih pulang lewat arah lain.\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--episode',required=True)
    p.add_argument('--quiet',action='store_true',help='Use a quiet full reveal with no stinger or ring.')
    p.add_argument('--early',action='store_true',help='Intentional one-frame prering failure for the real reveal gate.')
    a=p.parse_args();ep=episode(a.episode)
    if not untouched_story(ep):
        raise ValueError('Use a fresh init --cinematic episode.')
    author(ep,a.quiet,a.early)
