"""One lane that continues, and a small T where two authored routes actually meet."""
import argparse
from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import cam
from .ground_cover_story import rect
from .three_hamlet_story import village
from .timber_story import tree


def branch_zone():
    clay=dict(brick=[.24,.113],joint=.012,relief=.014,color='#a87658')
    main=dict(id='jalan_utara',points=[[0.,-4.5],[0.,4.8],[0.,18.4]],width=1.6,rise=.034,paving=clay)
    arm=dict(id='jalan_kebun',points=[[-6.2,6.1],[-.8,6.1]],width=1.12,rise=.034,paving=clay,
             endings=dict(end=dict(kind='join',route=main['id'],why='The garden path meets the full west side of the brick lane.')))
    world=dict(id='simpang_kebun',extent=36.,
      earth_material=dict(color='#9d7a51',contrast=.42,damp=.10,scale=1.25),
      paths=[main,arm],objects=[tree('mangga_simpang',2.81,8.26,5.53,2.9,56),
                                tree('jambu_dekat',-3.85,10.58,5.30,2.8,80),
                                tree('pohon_jauh',3.68,15.93,6.76,3.1,73)],
      ground_cover=dict(context='garden',regions=[rect(-6.18,1.0,3.80,13.86)],density=.59,seed=107,
                        patch_scale=.84,grass=dict(height=.147)),
      setting=dict(context='custom',landmark='jalan_utara',cues=['jalan_kebun','mangga_simpang']))
    d=1.583333
    shot=dict(id='sambungan_t',world=world['id'],type='insert',name='Simpang kebun menyatu',duration=d,
       actors=[],beat='Inspect the two physically joined paving edges; there is no painted grass gap.',
       camera=[cam(0.,[.91,3.53,3.32],[-.31,.13,6.52],.54,.47),
               cam(d,[.69,3.52,3.44],[-.43,.13,6.59],.54,.47,'smooth')])
    return world,shot


def fixture(extend=True):
    cast,w,t=village(True)
    r=w['paths'][0]
    r['points']=[[0.,3.45],[0.,6.8],[.37,10.93]]
    if extend:
        r['endings']=dict(
           start=dict(kind='continue',why='The lane curves away beyond the left edge in the reverse.',
              via=[[0.,-.35],[0.,-4.2],[-.64,-7.9],[-3.40,-10.75],[-7.60,-13.45],
                   [-14.,-15.20],[-22.,-16.65],[-31.55,-17.30]]),
           end=dict(kind='continue',why='Continue around the back of the far house, never through its walls.',
              via=[[.34,16.10],[.65,19.8],[.81,23.8],[1.11,25.6],[2.50,27.10],[4.42,27.90],[5.70,28.10]]))
    t['shots'][0]['beat']='Introduce the same hamlet. Keep walking line and far right bend physically connected.'
    t['shots'][1]['beat']='In reverse, the same line continues past the old start mark rather than stopping in view.'
    b,s=branch_zone()
    t['shots'].append(s)
    return cast,[w,b],t


def author(ep,active):
    if not untouched_story(ep):raise ValueError('use a fresh episode created by main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    cast,w,t=fixture(active)
    for k,v in [('project',p),('cast',cast),('worlds',w),('treatment',t)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Gang Tidak Putus\n\nJalan melewati rumah, berbelok, dan tetap tersambung saat dilihat dari balik. Di kebun, dua jalur benar-benar bertemu.\n',encoding='utf-8')


if __name__=='__main__':
    q=argparse.ArgumentParser(description=__doc__)
    q.add_argument('--episode',required=True)
    q.add_argument('--cap',action='store_true',help='Ground control without extensions; the unrelated T example remains the same.')
    opts=q.parse_args();author(episode(opts.episode),not opts.cap)
