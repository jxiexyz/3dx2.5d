"""A small stock phone scroll with authored text; no external app."""
import argparse
from .three_take_story import phone
from kampung import model
from kampung.style import ROOT,json_read


def data():
    cast,world,treatment=phone()
    c=cast[0]
    c['illustration']=dict(version='kampung_riso',model='rana',
                           palette=dict(skin_base=c['skin'],shirt_base=c['shirt']))
    w=world['handheld'][0]
    w['screen']=dict(title='Rute pulang',body=['Lewat pos ronda.','Pukul 23.50'])
    shot=treatment['shots'][0]
    shot.pop('take')
    shot.update(id='lihat_hp',type='insert',name='Membaca riwayat di ponsel',duration=4.125,
                camera=shot['camera'][:1],
                beat='The reader finds a route note and then a follow-up about the lamp.')
    shot['pov']['intent']='From his eyes, read the route note and a new message at the same held phone.'
    shot['pov']['hands'][0].update(show=[0.,4.125],screen=[.5,.50],distance=.294,side='left',
        screen_timeline=[
           dict(at=1.0,title='Pos ronda',body=['Tunggu di sana.','Jangan lewat bawah.'],
                scroll=dict(direction='up',duration=.5)),
           dict(at=2.70,title='Pesan masuk',body=['Lampunya mati.','Aku menyusul.'],brightness=.79),
        ])
    p={**json_read(ROOT/'configs/campaign.json'),'renderer':'threejs','fps':24,
       'palette':'rimba_night','captions':'off'}
    return p,cast,world,treatment


def author(ep):
    if not model.untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p,c,w,t=data()
    for k,v in zip(('project','cast','worlds','treatment'),(p,c,[w],t)):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Pesan dari Pos\n\nRaka menggulir catatan jalur pulang. Ia diminta menunggu di pos ronda. '
        'Pesan menyusul: lampu padam.\n',encoding='utf-8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',required=True)
    q=ap.parse_args();author(model.episode(q.episode))
