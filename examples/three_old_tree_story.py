"""Distinct large woody trees mixed with normal green scenery, not a palette swap."""
import argparse
from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .three_ground_story import site_data
from .timber_story import tree


def _walker(z0,z1,d):
    p=person('sita',[pos(0,-.09,z0),pos(d,-.09,z1)],behaviour(0.,'walk','rear'))
    p.update(heading=0.,step_m=.32,contact='terrain')
    return p


def setup(old=True):
    cast,worlds,_=site_data(True)
    home,trail=worlds[:2]
    a=tree('nangka_tua',-1.88,5.42,7.8,4.85,191)
    b=tree('randu_tua',2.31,7.78,8.25,4.85,132)
    if old:
        a['old_growth']=dict(diameter=1.12,root_reach=1.10,branch_scale=1.20,crown='sparse',bark='#896048')
        b['old_growth']=dict(diameter=.92,root_reach=1.27,branch_scale=1.04,crown='sparse',bark='#947055')
        # Only the authored clumps of this drier tree are muted ochre. All
        # existing green trees remain unchanged in the same frame.
        b['leaf_color']='#767051'
    home['objects'].append(a); trail['objects'].append(b)
    home['wind']=.31;trail['wind']=.42
    home['setting']['cues']=['jalur_bata','pagar_bambu',a['id']];trail['setting']['cues'].append(b['id'])
    d=2.83
    s1=dict(id='nangka_di_gang',type='wide',name='Batang dan akar di tepi gang',world=home['id'],
            duration=d,actors=[_walker(4.34,6.27,d)],focus=a['id'],
            camera=[cam(0.,[-3.63,1.61,.59],[-1.35,2.23,5.64],.51,.452),
                    cam(d,[-3.11,1.68,1.16],[-.97,2.28,6.16],.51,.452,'smooth')],
            beat='The path-side trunk is brown and broad in the foreground; the green house-side trees stay some distance behind.')
    d=2.66
    s2=dict(id='randu_di_lereng',type='wide',name='Akar mengikuti tanah menanjak',world=trail['id'],
            duration=d,actors=[_walker(6.21,8.05,d)],focus=b['id'],
            camera=[cam(0.,[-2.47,1.97,3.44],[1.40,2.79,8.17],.49,.455),
                    cam(d,[-2.14,2.11,3.92],[1.52,2.87,8.49],.49,.455,'smooth')],
            beat='The exposed roots follow the slope; a drier crown contrasts with the green canopy rather than replacing it.')
    return cast,[home,trail],dict(shots=[s1,s2],audio=[])


def write_episode(ep,old):
    if not untouched_story(ep):raise ValueError('use a fresh episode created by main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','palette':'rimba_day','fps':24,'captions':'off'}
    cast,w,t=setup(old)
    for k,v in [('project',p),('cast',cast),('worlds',w),('treatment',t)]:write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Dua Pohon Tua\n\nDi tepi gang dan di lereng, pohon tua menunjukkan umur lewat batang, cabang dan akar, bukan dengan mengubah seluruh pepohonan jadi cokelat.\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',required=True)
    parser.add_argument('--regular',action='store_true',help='Same worlds, lens and position with the earlier regular tree shape as control.')
    q=parser.parse_args()
    write_episode(episode(q.episode),not q.regular)
