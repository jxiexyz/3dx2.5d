"""Original locked-eye optical zoom: one shot, from the place to Raka's quiet reaction."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.npc import compile_blueprints
from .dialogue_story import BLUEPRINT,create_world
from .demo import cam,person,pos,behaviour

def setup():
    cast,_=compile_blueprints(dict(schema_version=1,people=[deepcopy(BLUEPRINT['people'][0])]))
    w=create_world()
    actor=person('raka',[pos(0,-.53,8.01)],behaviour(0,'idle','front'),
                 dict(t=6.97,act='look',face='front',glance=9.))
    actor.update(heading=148.,contact='terrain')
    shot=dict(id='jarak_ke_raka',name='Dari pelataran ke Raka',world=w['id'],type='establish',duration=8.9,
              palette='rimba_day',focus='raka',
              beat='Baca tempat dulu. Perbesar lensa dengan tenang sampai ekspresi Raka bisa terbaca, tanpa menggeser tripod atau melompat ke posisi baru.',
              camera=[cam(0,[.16,1.62,3.57],[-.53,1.55,8.01],.385,.42)],
              zoom=dict(start=1.28,end=7.08,to_lens=2.98,screen=[.50,.380],
                        target=dict(kind='actor',id='raka',anchor='head')),
              actors=[actor],captions=[])
    return cast,w,shot

def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_day'
    cast,w,s=setup()
    write(ep/'project.json',p);write(ep/'cast.json',cast)
    write(ep/'worlds.json',[w]);write(ep/'treatment.json',dict(shots=[s],audio=[]))
    (ep/'story.md').write_text("""# Dari Pelataran ke Raka
Rumah bilik berdiri di ujung jalan. Raka berhenti sebelum undakan. Raka menoleh kecil ke arah jalan setelah terdengar sesuatu. Ia diam sedikit lebih lama daripada biasanya. Setelah tempat dikenali, zoom perlahan membawa perhatian dari rumah ke wajahnya.
""",encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))
if __name__=='__main__':main()
