"""Opt-in, same-shot depot variant: direct dwelling footprints and a living lane."""
import argparse
from copy import deepcopy
from pathlib import Path

from kampung.model import episode, load, write
from kampung.style import json_read
from .environment_studio import fence, grow
from .ground_cover_story import rect
from .three_hamlet_story import house
from .three_set_life import author as original


def compose(world, *, hamlet=True):
    """Optional measured arrangement; arbitrary new worlds keep their own layout.

    Start with circulation, place dwellings against dry shoulders, then add
    borders and plants. Nothing is planned from the word 'village' alone.
    """
    w=deepcopy(world)
    if not hamlet:
        return w
    main=w['paths'][0]
    # Exhaust both directions into the shared local geography. The depot's
    # original forecourt and access around the right-hand post stay clear.
    main.update(points=[[3.54,-5.0],[2.73,4.17],[1.61,7.89],[2.87,10.5],[5.09,12.80],[9.08,15.47]],
                color='#aa8e68',width=1.22)
    main['endings']['end']['via']=[[15.5,17.32],[23.50,21.68],[34.5,24.68]]
    west=dict(id='gang_kebun',points=[[-2.33,3.9],[-4.19,5.0],[-6.45,5.11],[-9.45,5.23],[-12.91,6.21]],
              width=1.08,rise=.013,worn=True,color='#ad9069',
              endings=dict(start=dict(kind='continue',via=[[-.33,2.16],[.26,-1.30],[.70,-6.95]],
                   why='Continue past the foreground through the turning space outside the depot apron.'),
                   end=dict(kind='continue',via=[[-17.87,8.10],[-24.5,9.90],[-34.8,11.2]],
                   why='The track winds beyond these lower homes toward the far kitchen gardens.')))
    w['paths'].append(west)
    old=[o for o in w['objects'] if o['kind'] != 'neighbor_house']
    # The tree frames the corner, not the entire view of the next verandah.
    for o in old:
        if o['id']=='ketapang':o.update(at=[-3.95,8.74],spread=3.65)
        if o['id']=='tepi_jalan':o.update(at=[5.97,6.47],spread=2.9)
    houses=[
        house('rumah_teras_timur',[8.15,10.21],[3.53,2.86,2.47],-14.,'#b39a7b','#726353','hip',.59),
        house('rumah_jalan_belok',[14.40,22.12],[3.71,3.06,2.62],13.,'#a7a08a','#5c665f','gable',.48),
        house('rumah_di_batas_kebun',[20.18,25.62],[3.60,3.22,2.29],-12.,'#a4937c','#69625d','shed',.56),
        house('rumah_pagar_barat',[-8.45,8.09],[2.75,2.20,2.21],-12.,'#a79b81','#665f55','gable',.41),
        house('rumah_dapur_barat',[-12.63,11.37],[3.28,2.67,2.24],17.,'#bb9b79','#756450','hip',.36),
        house('rumah_atas_gang',[-18.52,15.36],[3.57,2.67,2.31],-5.,'#a9a283','#596053','shed',.62),
    ]
    old.extend(o for o in w['objects'] if o['id']=='serambi_lintasan')
    w['objects']=old+houses+[
        fence('batas_halaman_timur',5.09,9.20,-39.,1.57),
        fence('pagar_kebun_bawah',-7.21,7.30,-7.,1.61),
        fence('pagar_dapur',-10.21,8.88,12.,1.49),
        fence('pagar_atas',-13.16,10.05,12.,1.18),
    ]
    w['setting'].update(context='village',landmark='rumah_teras_timur',route=[main['id'],west['id']],
        cues=['batas_halaman_timur','pagar_kebun_bawah','ketapang'],
        settlement=dict(intent='hamlet',homes=[h['id'] for h in houses],
            why='A yard and a split of local lanes lead to independent homes on both sides of a working water depot.'))
    env=w['environment']
    env.update(seed=48,sculpt=dict(bounds=[[-38.,-10.],[37.,30.]],level=0.,spacing=1.04,
        relief=0.,slope=[0.,0.],forms=[
            dict(at=[-12.9,12.7],radii=[8.5,5.0],rise=.42),
            dict(at=[11.3,14.5],radii=[6.7,5.1],rise=.31),
            dict(at=[14.2,23.4],radii=[10.2,5.42],rise=.84)]),
        groves=[grow('pekarangan_pisang',10.84,8.22,1.34,1.01,'banana',2,[1.58,2.12],95),
                grow('daun_di_belakang',10.72,24.8,5.21,2.15,'broadleaf',5,[2.8,4.2],64),
                grow('batas_dusun',-21.40,19.40,3.20,2.13,'bamboo',3,[2.95,4.10],94)])
    ground=w['ground_cover']
    ground.update(density=.57,patch_scale=.85,
        regions=[rect(-5.75,3.45,-2.56,8.40),rect(2.87,4.52,6.30,9.75),
                 rect(5.85,8.10,11.63,13.42),rect(-13.85,6.75,-5.28,11.74),rect(-16.75,10.17,-13.12,13.23)],
        exclude=[rect(-2.02,5.47,2.05,8.52)])
    ground['grass'].update(color='#69794d',height=.16,lean=.72,clumps=[
       dict(at=[-1.39,4.62],height=.183,radius=.49),
       dict(at=[-.53,4.15],height=.148,radius=.39),
       dict(at=[4.13,5.36],height=.20,radius=.56),
       dict(at=[4.71,6.77],height=.16,radius=.66),
       dict(at=[5.78,7.80],height=.155,radius=.47),
       dict(at=[4.16,3.72],height=.12,radius=.32)])
    return w


def author(ep,before=False,source=None):
    original(ep,'depot')
    if source:
        # Exact authored source behind the previous delivered sample, not
        # the unrelated old 'plain' variant that omitted the resident.
        for stem in ('project','cast','worlds','treatment','components'):
            write(ep/(stem+'.json'),json_read(source/(stem+'.json')))
    if not before:
        raw=json_read(ep/'worlds.json')
        raw[0]=compose(raw[0])
        write(ep/'worlds.json',raw)
        p=json_read(ep/'project.json')
        p['settlement_gate']=True
        write(ep/'project.json',p)
        t=json_read(ep/'treatment.json')
        for s in t['shots']:
            s['settlement_view']=True
        write(ep/'treatment.json',t)
    return load(ep)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',required=True)
    ap.add_argument('--before',action='store_true')
    ap.add_argument('--source',type=Path)
    a=ap.parse_args()
    author(episode(a.episode),a.before,a.source)
