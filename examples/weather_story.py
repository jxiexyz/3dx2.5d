"""Optional optical/weather study. New scene setup, original local nonvoice sound."""
import argparse
from copy import deepcopy
from math import tau
from pathlib import Path
import wave
import numpy as np

from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam
from .ground_cover_story import rect
from .timber_story import fixture

FPS=24
FRAMES=(48,52,60,60,91,52)

def data():
    cast,home,_=fixture(False)
    bedrock=[o for o in home['objects'] if not o['id'].startswith('pohon_') or o['id'] in ('pohon_0','pohon_2','pohon_3','pohon_6','pohon_7')]
    home['objects']=bedrock
    home['setting']['cues']=[]
    home['objects'][0]['wall']='#ac7b57'
    home['earth_material']=dict(color='#9e7655',damp=.33,contrast=.36,scale=1.34,seed=887)
    home['ground_cover']=dict(context='home_yard',regions=[rect(-7.,1.42,6.1,11.2)],density=.76,seed=808)
    home['wind']=0.
    home['atmosphere']['moon_strength']=0.
    home['atmosphere']['mist']=.07
    lamp='rumah_ulin'
    bounds=[[-15.,-.8],[15.,31.]]
    compass=-39.
    common=dict(bounds=bounds,direction=compass,seed=3491)
    storm_start=sum(FRAMES[:4])/FPS
    trigger=storm_start+1.09
    specs={'cerah':None,
           'mendung':dict(profile='overcast',strength=1.,seed=177),
           'hujan':dict(profile='rain',strength=1.,**common),
           'angin':dict(profile='wind',strength=1.,direction=79.,seed=111),
           'badai':dict(profile='storm',strength=1.,**common,lightning=[
                dict(t=trigger,at=[-.85,34.],height=19.7,energy=.97,bolt=True)])}
    worlds=[]
    for key,spec in specs.items():
        w=deepcopy(home);w['id']='beranda_'+key
        if spec:w['weather']=spec
        worlds.append(w)
    # Axial but not straight-on views give the sky space above a fixed eave.
    ex=[cam(0,[2.03,2.02,2.62],[.35,3.38,10.04],.475,.475)]
    storm=[cam(0,[2.06,2.03,2.77],[.31,3.50,10.16],.473,.475)]
    inside=[cam(0,[.23,1.86,10.92],[.25,1.58,7.47],.441,.475)]
    keys=list(specs)+['berteduh']
    titles=['Cerah · dasar','Mendung · tanpa hujan','Hujan · di luar rumah',
            'Angin kencang · tanpa hujan','Badai · hujan, angin, petir','Berteduh · hujan di balik ambang']
    shots=[]
    for i,(k,label,f) in enumerate(zip(keys,titles,FRAMES)):
        camera=storm if k=='badai' else inside if k=='berteduh' else ex
        shots.append(dict(id=k,name=label,world='beranda_'+('badai' if k=='berteduh' else k),
                          duration=f/FPS,actors=[],camera=camera,type='wide' if k!='berteduh' else 'medium',
                          focus=lamp,beat=label,captions=[],
                          palette='rimba_night' if k in ('badai','berteduh') else 'rimba_day'))
        if k=='berteduh':shots[-1].pop('focus')
    return cast,worlds,shots,{'storm_start':storm_start,'trigger':trigger}

def _write(path,s):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,48000,0,'NONE','not compressed'))
        w.writeframes(np.clip(s*32767,-32000,32000).astype('<i2').tobytes())

def _sound(ep,cues):
    # Original environmental Foley only. Leave headroom for imported speech.
    r=np.random.default_rng(731); folder=ep/'audio';result=[]
    t0=cues['storm_start']
    for key,start,seconds,gain,fade in [('angin',sum(FRAMES[:3])/FPS,FRAMES[3]/FPS+.03,-2,.38),
        ('hujan',sum(FRAMES[:2])/FPS,FRAMES[2]/FPS+.03,-3,.28),
        ('badai',t0,(FRAMES[4]+FRAMES[5])/FPS,-2,.38),
        ('guntur',cues['trigger']+.64,2.15,2,.075)]:
        duration=min(seconds,sum(FRAMES)/FPS-start)
        t=np.arange(round(duration*48000))/48000
        base=np.arange(0.,duration+.015,.0016 if key=='guntur' else .0011)
        noise=np.interp(t,base,r.normal(0,1,len(base)))
        if key=='guntur':
            bumps=.63+.37*np.sin(t*7.9+.4)
            pre=np.minimum(1.,t/.09)*np.exp(-1.76*t)
            y=pre*(.146*np.sin(t*tau*(47.+3*t))+.037*np.sin(t*tau*(79.-2*t))+
                   .025*bumps*noise)
        elif key=='angin':
            y=noise*.052*(.60+.34*np.sin(t*4.1))
        else:
            y=noise*(.056 if key=='hujan' else .081)*(.86+.10*np.sin(t*3.1))
        _write(folder/(key+'.wav'),y)
        result.append(dict(file='audio/'+key+'.wav',role='fx' if key=='guntur' else 'ambience',
                 start=start,duration=duration,gain=gain,fade_in=fade,fade_out=.21))
    return result

def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a new episode made by main.py init')
    c,w,s,info=data()
    p=json_read(ROOT/'configs/campaign.json')
    p.update(fps=FPS,palette='rimba_day',captions='off')
    for k,v in [('project',p),('cast',c),('worlds',w),('treatment',dict(shots=s,audio=_sound(ep,info)))]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Empat cuaca di beranda\n\nSatu rumah menunjukkan cuaca dari tempat aman. Pergantian ini studi gambar, bukan satu pagi nyata.\n',encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--episode',required=True)
    author(episode(parser.parse_args().episode))
