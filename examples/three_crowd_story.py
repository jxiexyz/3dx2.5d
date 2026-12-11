"""Two original crowd scenes staged for one real foreground actor."""
import argparse

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .bentang_alam import area,tree
from .continuity_rehearsal import box,prop
from .demo import behaviour,cam,person,pos
from .pov_story import setup
from .three_hamlet_story import house
from .timber_story import timber,lamp


def fence(id,at,span):
    return prop(id,at,[box('rail','#615049',[-span*.5,.45,-.063],[span*.5,.54,.063]),
                        *[box(f'post_{i}','#745641',[q-.045,0,-.063],[q+.045,.93,.063])
                          for i,q in enumerate((-span*.44,0.,span*.44))]])


def stage():
    cast,_,_=setup()
    host=timber('balai',[-5.94,10.65],True,12.)
    home=timber('rumah_pos',[5.56,14.0],True,-16.)
    def scenery(wid,quiet):
        house0=home if quiet else host
        w=dict(id=wid,extent=44,wind=.07,
            earth_material=dict(color='#8a7259',contrast=.39,damp=.16,scale=1.27,seed=223),
            atmosphere=dict(mist=.17,moon_strength=.26,moon_yaw=8),
            paths=[dict(id='jalan_masuk',points=[[-2.9,1.49],[-2.64,4.21],[-2.84,6.02],[-3.11,6.49]],
                        width=.83,rise=.02,worn=True,color='#a78764')],
            objects=[house0, lamp('lampu_pos',house0,'front',-.91,1.47,'outside',.81,1.62),
               fence('pagar_dekat',[-2.20,5.25],1.26) if quiet else fence('pagar_tangga',[-3.00,6.98],1.12),
               tree('tajuk_kiri',-5.5,5.88,6.3,4.3,seed=413),
               tree('tajuk_kanan',5.75,8.1,7.8,5.0,seed=116),
               tree('naung_belakang',-3.8,16.8,6.45,4.2,seed=175),
               tree('pohon_jauh',6.7,19.6,7.3,4.5,seed=371),
               house('rumah_jauh',[-5.04,20.57],[3.83,3.34,2.48],14.,
                     '#998276','#625e60','gable',.69),
               house('rumah_lain',[5.25,22.79],[3.70,3.68,2.63],-17.,
                     '#9a8c73','#5c625e','hip',.6)],
            ground_cover=dict(context='home_yard',seed=718,density=.62,patch_scale=.96,
                regions=[area(-7.,1.9,-3.1,13.2),area(3.52,4,7,18.5)],
                grass=dict(height=.13,lean=.68,color='#6e7559')))
        return w
    first=scenery('halaman_pos',True)
    second=scenery('lapangan_balai',False)
    focus=cast[0]['id']
    def actor(x,z,z1,d):
        a=person(focus,[pos(0,x,z),pos(d,x,z1)],behaviour(0,'walk','front'))
        a.update(heading=180.,contact='terrain',step_m=.329)
        return a
    dur=3.08333333
    s1=dict(id='warga_pos',world=first['id'],type='wide',name='Warga berkumpul di sore hari',duration=dur,
      actors=[actor(.72,5.29,3.77,dur)],focus=focus,palette='rimba_night',
      camera=[cam(0.,[-.71,2.07,.05],[.37,1.50,8.9],.46,.475),
              cam(dur,[-.29,2.11,.08],[.52,1.52,8.9],.46,.475,'smooth')],
      beat='The featured resident walks freely in front of the neighbors gathered beside the real porch.')
    d2=3.625
    s2=dict(id='arak_damai',world=second['id'],type='wide',name='Aksi damai di lapangan',duration=d2,
      actors=[actor(-1.42,4.61,3.59,d2)],palette='rimba_day',
      camera=[cam(0.,[-.91,2.28,1.24],[.18,1.60,11.1],.47,.448),
              cam(d2,[.09,2.29,1.06],[.31,1.55,10.8],.471,.467,'smooth')],
      beat='A calm public march in an ordinary open space; small plain signs travel with their holders.')
    crowds=[
      dict(id='warga_pos',world=first['id'],mode='residents',at=[-.63,9.09],count=29,columns=8,
           spacing=[.84,.94],heading=180.,look_at=[.34,8.12],seed=676,variation=.93,wardrobe='earth',keep_clear=['jalan_masuk']),
      dict(id='aksi_damai',world=second['id'],mode='peaceful_march',at=[.85,12.27],count=39,columns=8,
           spacing=[.80,.93],heading=180.,seed=331,variation=.88,signs=.37,
           travel=[dict(t=3.08333333,offset=[0,0]),dict(t=6.65,offset=[.14,-1.84])]),
    ]
    return cast,[first,second],dict(shots=[s1,s2],audio=[],crowds=crowds)


def author(ep, art='legacy'):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,'captions':'off'}
    c,w,t=stage()
    p['crowd_art']=art
    for label,value in [('project',p),('cast',c),('worlds',w),('treatment',t)]:
        write(ep/(label+'.json'),value)
    (ep/'story.md').write_text('# Warga di Balai\n\nDi halaman pos, warga berkumpul ketika lampu menyala. Dalam contoh kedua, warga berjalan tertib di lapangan dengan beberapa plakat tanpa logo. Raka tetap jadi fokus di depan; tak ada bentrok.\n',encoding='utf-8')


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--episode',required=True)
    cmd.add_argument('--art',choices=('legacy','kampung_riso'),default='legacy')
    q=cmd.parse_args();author(episode(q.episode),q.art)
