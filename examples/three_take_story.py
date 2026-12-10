"""Two optional unbroken takes: character-eye clue or a physical opening reveal."""
import argparse
from copy import deepcopy

from kampung.model import episode,untouched_story,write
from kampung.style import ROOT,json_read
from .continuity_rehearsal import box,prop
from .demo import cam
from .pov_story import setup
from .three_hamlet_story import village
from .timber_story import lamp,timber


def mark(purpose,intent,**options):
    return dict(purpose=purpose,intent=intent,**options)


def phone():
    cast,w,shots=setup()
    a=deepcopy(shots[1]['actors'][0])
    home=timber('rumah_ulin',[0.,13.1])
    w['objects']=[home]+[o for o in w['objects'] if o['kind'] in ('tree','bamboo')]
    w['objects'].append(lamp('pelita_teras',home,'front',1.24,1.43,'outside',.92,1.58))
    w.pop('dressing',None)
    w['handheld']=[dict(id='ponsel_raka',kind='phone',color='#303d3c',
                        screen=dict(title='23.50',body=['Cek lampu','di teras.']))]
    eye=[.16,1.55,8.24]
    low=[-.015,.23,10.0]
    high=[1.24,1.77,10.85]
    s=dict(id='tatapan_raka',world=w['id'],name='Lihat dari mata Raka: HP ke pelita',type='wide',
      duration=5.25,actors=[a],
      camera=[cam(0.,eye,low,.72,.46),cam(2.125,eye,low,.72,.46),
              cam(3.167,eye,high,.70,.44),cam(4.32,eye,high,.70,.44)],
      take=dict(stages=[
         mark('detail','Hold the lit phone long enough to read the short message.'),
         mark('hold','Keep the floor behind the held screen until the viewer has read it.'),
         mark('redirect','The hand lowers as the eye rises to the actual mounted lamp.',
              screen=[.58,.447],target=dict(kind='prop',id='pelita_teras'),
              cue=dict(kind='beat',at=2.125),hide_before=True),
         mark('hold','Settle on the actual lamp and preserve the geography of the doorway.',
              screen=[.58,.447],target=dict(kind='prop',id='pelita_teras'))
      ]),
      pov=dict(observer='raka',intent='From his eyes, read the time and reminder first, then look from the phone to the actual lamp on the porch.',
               hands=[dict(side='left',item='ponsel_raka',screen=[.45,.50],distance=.328,show=[0,3.0],reveal=.67)]),
      beat='Raka notices that the lamp is still on long after it should be out. No cut, just the phone lowering and the eye lifting.')
    return cast,w,dict(shots=[s],audio=[])


def exterior():
    cast,w,_=village()
    # A frayed red cloth on a tapered marker, not a painted square.
    def surface(id,color,*points):return dict(id=id,kind='polygon',color=color,points=list(points))
    w['objects'].append(prop('pita_gang',[-1.02,3.41],[
       box('patok','#624936',[-.072,0.,-.06],[.065,1.435,.064]),
       surface('muka_kayu','#8c6b48',[-.069,.035,-.064],[.049,0.,-.064],[.055,1.427,-.064],[-.013,1.459,-.064],[-.059,1.405,-.064]),
       surface('urat_kayu','#745639',[-.030,.42,-.067],[-.027,.90,-.067],[-.014,1.37,-.067],[-.016,.87,-.067]),
       surface('pita_lilit','#9f4939',[-.078,1.29,-.066],[.074,1.31,-.075],[.073,1.372,-.074],[-.074,1.363,-.067]),
       surface('lipat_pita','#b65b44',[-.019,1.355,-.086],[-.158,1.44,-.099],[-.184,1.408,-.123],[-.111,1.321,-.131],[-.016,1.326,-.121]),
       surface('knot','#973d32',[-.041,1.334,-.117],[.055,1.363,-.151],[.073,1.319,-.152],[.023,1.288,-.144]),
       surface('ujung_pita','#a54535',[.035,1.326,-.118],[.112,1.256,-.144],[.195,1.191,-.157],[.158,1.182,-.157],
                                   [.167,1.159,-.157],[.102,1.180,-.167],[.083,1.151,-.174],[.065,1.238,-.152],[.005,1.296,-.121]),
       surface('lipatan','#85392c',[.031,1.32,-.150],[.119,1.230,-.168],[.174,1.182,-.170],[.104,1.215,-.167])]))
    same=dict(kind='prop',id='pita_gang',part='ujung_pita')
    cabin=dict(kind='prop',id='rumah_papan')
    intro=dict(id='pita_ke_rumah',world=w['id'],name='Penanda merah ke gang dan rumah',type='establish',
      duration=7.25,actors=[],
      camera=[cam(0.,[-1.03,1.34,2.44],[-1.02,1.34,3.30],.75,.41),
              cam(.67,[-1.03,1.34,2.44],[-1.02,1.34,3.30],.75,.41),
              cam(3.45,[-.52,2.57,-1.42],[.03,1.46,9.10],.435,.43),
              cam(4.25,[-.42,2.63,-1.87],[.17,1.50,10.12],.42,.43),
              cam(5.88,[.06,2.53,-1.25],[2.0,1.67,9.30],.52,.45),
              cam(6.85,[.06,2.53,-1.25],[2.0,1.67,9.30],.52,.45)],
      captions=[dict(start=4.25,end=5.83,text='Di rumah ini',words=[
          dict(t=4.25,text='Di'),dict(t=4.58,text='rumah'),dict(t=5.27,text='ini')])],
      take=dict(stages=[
        mark('detail','Start on the red family marker fixed to the lane post.',target=same),
        mark('hold','Let the marker read as a red cloth, not a random flashing pixel.',target=same),
        mark('reveal','Back away in world space to show the planted lane leading to the homes.'),
        mark('reveal','Hold moving slowly enough to connect the footpath and the actual porch.'),
        mark('redirect','The authored place introduction motivates attention to this specific home.',
             target=cabin,screen=[.56,.50],cue=dict(kind='caption_word',caption=0,word=0)),
        mark('hold','Let the audience finish reading the door and wall, without a cut.',target=cabin,screen=[.56,.50])
      ]),
      beat='See the tied marker, then the village lane it marks, then the one occupied house after the cue. The words are timed subtitles only.')
    return cast,w,dict(shots=[intro],audio=[])


def author(ep,variant):
    if not untouched_story(ep):raise ValueError('use a fresh episode from main.py init')
    is_eye=variant=='phone'
    c,w,t=phone() if is_eye else exterior()
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_night' if is_eye else 'rimba_day','captions':'off' if is_eye else 'burn'}
    for label,value in [('project',p),('cast',c),('worlds',[w]),('treatment',t)]:
        write(ep/(label+'.json'),value)
    text=('# Pukul 23.50\n\nRaka melihat pengingat di ponselnya. Dari tempat yang sama, ia menurunkan HP lalu mengangkat mata ke pelita teras yang masih menyala.\n'
          if is_eye else '# Tanda di Gang\n\nPita merah menandai gang tempat ia dulu pulang. Gang terlihat lebih dulu sebelum perhatian berpindah ke satu rumah.\n')
    (ep/'story.md').write_text(text,encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--episode',required=True)
    p.add_argument('--variant',choices=('phone','exterior'),default='phone')
    q=p.parse_args();author(episode(q.episode),q.variant)
