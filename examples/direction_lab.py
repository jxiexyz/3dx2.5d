"""Additional actual camera proof: a shared master, shoulder view, and a dolly zoom."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.npc import compile_blueprints
from kampung.style import ROOT,json_read
from .dialogue_story import BLUEPRINT
from .dressing_story import forest
from .demo import cam,person,pos,behaviour

def author(ep):
    if not untouched_story(ep):
        raise ValueError('use a fresh episode from main.py init')
    p=json_read(ROOT/'configs/campaign.json');p['palette']='rimba_day'
    cast,_=compile_blueprints(dict(schema_version=1,people=deepcopy([BLUEPRINT['people'][0],BLUEPRINT['people'][-1]])))
    w=forest()
    def mark(id,x,z,heading):
        a=person(id,[pos(0,x,z)],behaviour(0,'idle','front'))
        a.update(heading=heading,contact='terrain');return a
    a=[mark('raka',.56,9.42,-134.),mark('iwan',-.64,8.17,46.)]
    def shot(id,name,t,typ,beat,dir):
        return dict(id=id,world=w['id'],name=name,type=typ,beat=beat,duration=t,
                    direction=dir,camera=[cam(0,[-3.3,1.61,6.70],[-.17,1.31,8.21],.59,.46)],
                    actors=deepcopy(a),captions=[])
    a1=shot('dua_tokoh','Hubungan dua orang',1.85,'establish','Tunjukkan dua tokoh dan arah jalur sebelum mendekat.',
            dict(intent='Establish who faces whom and the open trail while leaving room for a conversation.',emotion='calm',
                 angle='profile',side='right',size='two_shot',movement='locked',
                 target=dict(kind='actor',id='raka'),secondary='iwan',
                 continuity='Both actors hold the same marks across the three shots and share the same path.'))
    a2=shot('lewat_bahu','Di balik bahu Iwan',1.93,'ots','Ambil sisi Iwan; Raka menjadi fokus, bukan bahu.',
            dict(intent='Show Raka through Iwan’s shoulder instead of losing who is listening.',emotion='curiosity',
                 angle='over_shoulder',observer='iwan',side='left',size='medium',movement='locked',
                 target=dict(kind='actor',id='raka'),
                 continuity='Iwan remains in front of the eye; Raka keeps his planted position and facing.'))
    a3=shot('latar_berubah','Raka tenang, latar berubah',2.88,'medium','Gerakkan perspektif ketika Raka mengerti apa yang barusan ia lihat.',
            dict(intent='Use a restrained dolly zoom once, so Raka stays in perceptual focus while depth opens up behind him.',
                 emotion='concern',angle='eye',size='medium_close',movement='dolly_zoom',amount=.45,
                 range=[.28,2.49],target=dict(kind='actor',id='raka'),
                 continuity='Hold Raka at the same position across the cut; only the camera path and lens change.'))
    write(ep/'project.json',p);write(ep/'cast.json',cast);write(ep/'worlds.json',[w])
    write(ep/'treatment.json',dict(shots=[a1,a2,a3],audio=[]))
    (ep/'story.md').write_text('# Jalur yang Sama\nIwan menunggu jawaban Raka di tepi jalur bambu. Raka baru menyadari arah jalan yang mereka bicarakan. Ini latihan arah kamera tanpa dialog terdengar.\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    author(episode(p.parse_args().episode))
if __name__=='__main__':main()
