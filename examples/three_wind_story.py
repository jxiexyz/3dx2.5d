"""A fixed-lens yard: rooted branches bend as leaves and one slip move."""
import argparse

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import cam
from .three_hamlet_story import village


def stage(debris=True):
    cast,w,_=village()
    w['wind']=.035
    # One broad pulse, not constant movement. 90 degrees means motion towards +X.
    w['weather']=dict(profile='wind',direction=90.,seed=162,keys=[
        dict(t=0.,strength=.13),dict(t=.64,strength=.13),
        dict(t=1.75,strength=1.,ease='smooth'),dict(t=3.50,strength=1.),
        dict(t=4.65,strength=.14,ease='smooth'),dict(t=5.1,strength=.045,ease='smooth'),
    ])
    if debris:
        w['weather']['debris']=dict(seed=485,window=[.0,4.72],sources=[
            dict(kind='leaves',bounds=[[-2.06,2.85],[-.43,4.83]],count=20,size=.183,color='#794828'),
            dict(kind='leaves',bounds=[[-1.51,5.05],[-.22,5.72]],count=9,size=.166,color='#a97335'),
            dict(kind='leaves',bounds=[[-1.15,1.66],[-.59,2.46]],count=8,size=.169,color='#ad7431'),
            dict(kind='paper',at=[-.83,3.61],size=.29,color='#cab28c'),
        ])
    return cast,w,dict(shots=[dict(id='angin_melintas',world=w['id'],type='wide',duration=7.333333,
      name='Angin menyapu halaman',actors=[],focus='rumah_papan',
      camera=[cam(0.,[-.28,1.37,-.24],[.16,1.60,10.20],.46,.422)],
      beat='Hold the camera. Watch the eaves and trees for context; the leaves and forgotten paper lift with the same gust before they come to rest.')],audio=[])


def author(ep,debris):
    if not untouched_story(ep):raise ValueError('use a fresh episode created by main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    cast,w,t=stage(debris)
    for k,v in [('project',p),('cast',cast),('worlds',[w]),('treatment',t)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Angin Melintas\n\nDaun kering diam di tepi gang. Saat tajuk pohon membungkuk, daun dan secarik kertas lepas tersapu melintasi jalan. Keduanya turun lagi ketika angin reda.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    cmd.add_argument('--branches-only',action='store_true',help='Same camera, yard and weather; no loose pieces.')
    q=cmd.parse_args();author(episode(q.episode),not q.branches_only)
