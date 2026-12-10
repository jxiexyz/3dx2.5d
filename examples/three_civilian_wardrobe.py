"""Two market-goers, one continuous walk, three views of the same civilian items."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.npc import compile_blueprints
from kampung.style import ROOT,json_read
from .demo import behaviour,cam,person,pos
from .dialogue_story import BLUEPRINT
from .three_crowd_story import stage as town, fence
from .continuity_rehearsal import box,prop
from .timber_story import tree


def layers(kind,col,trim,hat,head,edge):
    return dict(outer=dict(kind=kind,color=col,trim=trim),
                headwear=dict(kind=hat,color=head,trim=edge))


def custom_parcel():
    return dict(kind='custom',mount='left_hand',size=[.32,.17,.30],color='#9a7755',parts=[
        dict(id='paper',bounds=[[-.49,-.93,-.49],[.49,-.24,.49]]),
        dict(id='fold',color='#c2a176',bounds=[[-.39,-.30,-.515],[.39,-.23,.515]]),
        dict(id='handle_l',color='#70513e',bounds=[[-.29,-.26,-.07],[-.21,.0,.07]]),
        dict(id='handle_r',color='#70513e',bounds=[[.21,-.26,-.07],[.29,.0,.07]]),
        dict(id='grip',color='#70513e',bounds=[[-.29,-.035,-.07],[.29,.04,.07]])])


def stage():
    b=deepcopy(BLUEPRINT['people'][0])
    b.update(wardrobe=layers('jacket','#436866','#9e8d68','brim_hat','#9e7a51','#604f47'))
    n=deepcopy(b);n.update(id='nia',name='Nia',role='Market seller headed home',stage='dewasa',height=1.57,build='ringan',
      face_shape='round',hair='tie',garment='skirt',wardrobe=layers('apron','#795d66','#a98b81','headwrap','#9a826b','#744c48'))
    n['colors']={**n.get('colors',{}),'shirt':'#918273','bottom':'#5b6460'}
    cast,_=compile_blueprints(dict(schema_version=1,people=[b,n]))
    _,ws,_=town()
    w=deepcopy(ws[1]);w['id']='gang_pasaran'
    w['objects'] += [
      fence('pagar_samping',[-2.0,5.96],1.41),
      tree('pohon_pasaran',3.64,7.76,7.1,3.76,201),
      tree('pohon_dagangan',-4.12,3.09,6.24,4.6,237),
      prop('lapak_pasar',[3.24,2.47],[
        *[box('tiang'+str(i),'#766147',[x-.044,0,z-.044],[x+.044,2.14,z+.044])
          for i,(x,z) in enumerate(((-.94,-.54),(.94,-.54),(-.94,.54),(.94,.54)))],
        dict(id='naungan',kind='polygon',color='#686859',points=[
             [-1.12,2.17,-.68],[1.12,2.17,-.68],[1.12,2.38,.68],[-1.12,2.38,.68]]),
        box('meja','#977759',[-.94,.73,-.48],[.94,.83,.48]),
        box('kotak_kertas','#a09070',[-.28,.84,-.17],[.24,1.06,.15]),
        box('rak_bawah','#75614c',[-.93,.17,-.40],[.93,.26,.39])]),
    ]
    lead=cast[0]['id']
    def walk(id,x,z,finish,d):
        a=person(id,[pos(0,x,z),pos(d,x,finish)],behaviour(0,'walk','rear'))
        a.update(heading=0.,contact='terrain',step_m=.34)
        return a
    def shot(id,mode,d,z,end,eyes,aim,lens,name):
        return dict(id=id,world=w['id'],name=name,type=mode,duration=d,
          camera=[cam(0.,eyes,aim,lens,.448)],focus=lead,
          actors=[walk(lead,-.57,z,end,d),walk('nia',.64,z+.22,end+.22,d)],
          beat='One continuous walk home with the same outfit and civilian items; no outfit change at the cut.')
    a=shot('depan','wide',2.125,5.25,6.45,[.21,1.37,9.73],[-.08,1.10,5.95],.55,'Jaket dan celemek dari depan')
    b2=shot('samping','wide',2.0,6.45,7.61,[-4.14,1.45,4.91],[.08,1.16,7.37],.66,'Bawaan dari samping melewati pagar')
    e=shot('belakang','reverse',2.4583333,7.61,9.12,[-.32,1.54,3.70],[.14,1.05,8.36],.57,'Tas yang sama dari belakang')
    look=[
        dict(wardrobe=layers('vest','#6f6d52','#a28b66','cap','#716258','#a88b68'),
             carry=dict(kind='basket',mount='right_hand',color='#9b774b')),
        dict(hair='tie',garment='skirt',wardrobe=layers('apron','#986757','#76534a','headwrap','#665a77','#9b877a'),
             carry=dict(kind='bundle',mount='torso',color='#b09468')),
        dict(wardrobe=layers('jacket','#666d80','#9a9286','brim_hat','#a28059','#695745'),
             carry=dict(kind='backpack',mount='back',color='#6e784f')),
        dict(wardrobe=dict(outer=dict(kind='vest',color='#9a7864',trim='#7b5f49')),
             carry=dict(kind='tote',mount='left_hand',color='#867e56')),
        dict(garment='shorts',wardrobe=dict(headwear=dict(kind='cap',color='#8e674f')),
             carry=dict(kind='bottle',mount='right_hand',color='#6b877e')),
        dict(hair='scarf',wardrobe=dict(outer=dict(kind='jacket',color='#7a645d',trim='#a08872')))
    ]
    treats=dict(shots=[a,b2,e],audio=[],carry_items=[
        dict(id='ransel_raka',owner=lead,kind='backpack',mount='back',color='#956348',trim='#59463f',size=[.33,.17,.38]),
        dict(id='paket_raka',owner=lead,**custom_parcel()),
        dict(id='keranjang_nia',owner='nia',kind='basket',mount='right_hand',color='#b18f5e',trim='#765e43')],
        crowds=[dict(id='warga_pasar',world=w['id'],mode='residents',at=[.74,12.7],count=15,columns=6,
           spacing=[.84,.90],heading=180.,seed=575,wardrobe='earth',looks=look)])
    return cast,[w],treats


def author(ep):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,'palette':'rimba_day','captions':'off'}
    c,w,t=stage()
    for label,value in [('project',p),('cast',c),('worlds',w),('treatment',t)]:
        write(ep/(label+'.json'),value)
    (ep/'story.md').write_text('# Pulang dari Pasar\n\nRaka dan Nia pulang melewati pagar pendek. Ransel, paket kertas, dan keranjang tetap melekat pada orang yang sama saat kamera melihat mereka dari depan, samping dan belakang. Warga di belakang punya pakaian dan bawaan sendiri. Bukan cerita sejarah.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    q=cmd.parse_args();author(episode(q.episode))
