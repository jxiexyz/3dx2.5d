"""Reusable proof of bare dirt, short grass, and authored clearances on one metric set."""
import argparse

from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .demo import cam
from .timber_story import fixture,tree


def rect(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d]]

def _land_take(id,title,w,eye,look,next_eye,focus):
    return dict(id=id,name=title,world=w,type='wide',duration=2.4,actors=[],focus=focus,
        camera=[cam(0.,eye,look,.43,.465),cam(2.4,next_eye,look,.43,.465,'smooth')],
        beat='Keep the same worn access and growth edges readable as the camera changes position.',
        captions=[])

def property(id,x,z,w,d,h,top):
    return dict(kind='authored',id=id,at=[x,z],parts=[dict(id='plinth',kind='box',color=top,
                 points=[[-w*.5,0.,-d*.5],[w*.5,h,d*.5]])])

def make(context):
    if context=='cemetery':
        wid='tpu_teduh'
        graves=[property(f'pemeriksaan_{ix}_{iz}',ix,iz,.72,1.58,.17,'#827f71')
                for ix in (-3.15,-1.81,1.81,3.15) for iz in (11.1,13.2,15.3)]
        w=dict(id=wid,extent=38,earth_material=dict(color='#957451',damp=.34,contrast=.31,scale=1.30),
               paths=[dict(id='lorong',points=[[0.,4.],[0.,10.],[0.,18.]],width=1.64,rise=.023,color='#918a70')],
               setting=dict(context='custom',landmark='penanda_lorong',cues=["lorong"]),
               objects=[property('penanda_lorong',-1.18,9.15,.41,.33,.78,'#828979'),*graves,
                        tree('teduh_left',-5.31,10.35,8.,4.45,53),tree('teduh_right',5.56,15.81,9.,3.8,49)])
        # Keep all grave footprints explicitly clear, not just the named lane.
        for i,ob in enumerate(graves):ob['id']=f'batu_{i:02d}'
        w['ground_cover']=dict(context='cemetery',regions=[rect(-6.,5.,6.,17.5)],seed=803,
           exclude=[rect(x-.49,z-.89,x+.49,z+.89) for ob in graves for x,z in [ob['at']]],
           density=.62,patch_scale=.98)
        w['ground_cover']['exclude'].append(rect(-1.44,8.92,-.91,9.39))
        a=[_land_take('masuk','Akses utama TPU',wid,[.82,2.75,4.81],[.0,1.27,12.8],[.97,2.66,5.26],'penanda_lorong'),
           _land_take('balik','Lorong dari dalam',wid,[.88,2.61,14.57],[.0,1.06,10.22],[.65,2.65,14.49],'penanda_lorong')]
        return fixture(True)[0],w,dict(shots=a,audio=[])
    people,w,t=fixture(context=='garden'); h=w['objects'][0]
    t.pop("entrances",None)
    x,z=h['at']
    w['earth_material']=dict(color='#a37c50',damp=.22,scale=1.23,contrast=.38)
    if context=='garden':
        w['ground_cover']=dict(context=context,density=.66,patch_scale=1.17,seed=901,
                                regions=[rect(x-8,z-10.3,x+7,z+1.4)])
        t['shots']=t['shots'][:1]
    else:
        w['ground_cover']=dict(context=context,density=.62,patch_scale=1.08,seed=221,
                               regions=[rect(x-7,z-8.9,x+6.5,z+1.3)])
        t['shots']=t['shots'][:1]
    t['shots'].append(_land_take('sisi','Baca bekas jalan dari sisi yang sama',w['id'],
                            [x+4.75,2.65,z-5.10],[x-.42,1.36,z-2.07],[x+4.53,2.65,z-5.3],h['id']))
    return people,w,t

def author(ep,context,cover=True):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode created by main.py init')
    cast,w,t=make(context)
    if not cover:w.pop('ground_cover')
    project=json_read(ROOT/'configs/campaign.json')
    project.update(captions='off',palette='rimba_day',fps=24)
    for n,v in [('project',project),('cast',cast),('worlds',[w]),('treatment',t)]:write(ep/(n+'.json'),v)
    (ep/'story.md').write_text(f'# Tanah yang dipakai orang ({context})\n\nLihat tanah terbuka, akses utama, dan rumput tumbuh di luar tapak yang sering dilalui.\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    p.add_argument('--context',choices=('home_yard','garden','cemetery'),required=True)
    p.add_argument('--bare',action='store_true',help='Exact same shot and world without optional ground cover.')
    a=p.parse_args()
    author(episode(a.episode),a.context,not a.bare)
