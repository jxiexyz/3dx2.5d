"""Two selectable, non-voice proof setups for the real production gate."""
import argparse
from copy import deepcopy
from .narrative_rehearsals import author as narrative_trail
from .ghost_story import BLUEPRINT_GHOST
from kampung.ghost import build_cast
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read

def author(ep,form):
    narrative_trail(ep,'trail')
    cast=json_read(ep/'cast.json');world,=json_read(ep/'worlds.json');tr=json_read(ep/'treatment.json')
    n=json_read(ep/'narrative.json');s=json_read(ep/'screenplay.json')
    # No real speech needed for this staging proof. The earlier light change survives.
    s['narration']={'mode':'none'};s['cues']=[];n['voices']=[];n['lines']=[]
    shots=tr['shots'];shots[1]['captions']=[]
    a=deepcopy(shots[2]['actors'][0]);a['path'][0]['at']=[1.17,10.82]
    # Early slots never show internal features; the living subject remains the
    # story's focus. One painted tree trunk can still occlude it in the normal pass.
    a['apparition']=dict(stage='glimpse',start=.67,end=1.73,fragment='edge_left' if form=='pocong' else 'hem')
    shots[0]['actors'].append(a)
    # Keep landscape architecture and clues the same across both views.
    s['scenes'][0]['cast'].append('simpul')
    n['scenes'][0]['wants'].append(dict(actor='simpul',goal='Remain unrecognized while holding a familiar marker.'))
    n['beats'][0]['hints'].append('ada_penjaga')
    n['guards'][0]['hints']=[dict(beat='lampu_memanggil',reason='A fragment at the edge of the path is uncertain; no face or full shape yet.')]
    n['beats'][0]['reason']='Orient on the listener and the marker; only a momentary uncertain edge beyond them.'
    n['beats'][1]['reason']='Let the ribbon, warmer light and empty frame distinguish the earlier moment without speech.'
    n['scenes'][1]['timeline_bridge']='A cut to warmer earlier light and the ribbon isolates the known marker before returning to the cold night.'
    if form=='rambut_panjang':
        spec=deepcopy(BLUEPRINT_GHOST['ghosts'][1]);spec['id']='simpul';spec['name']='Bayang Kain'
        loose,_=build_cast(dict(schema_version=1,ghosts=[spec]))
        cast=[c for c in cast if c['id']!='simpul']+loose
        # Demonstrate a second rig and a full shape only after a motivated,
        # stable mid-shot emergence, not another hard reveal cut.
        shots[2]['actors'][0]['apparition']=dict(stage='reveal',start=.32,end=2.70,entry='emerge')
        s['scenes'][2]['beats'][0]['evidence']['time']=.50
        n['apparitions'][0]['reason']='Full recognition waits for a brief local emergence after an empty hold on the same mark.'
    s['brief']['title']='Di Sela Bambu' if form=='pocong' else 'Ujung Kain'
    for path,obj in [('cast',cast),('worlds',[world]),('treatment',tr),('narrative',n),('screenplay',s)]:
        write(ep/(path+'.json'),obj)
    (ep/'story.md').write_text('# '+s['brief']['title']+'\n\nRanting, arah pandang, dan sepotong bentuk lebih dulu. Baru setelah petunjuknya jelas bentuk muncul utuh.\n',encoding='utf-8')

def main():
    cmd=argparse.ArgumentParser();cmd.add_argument('--episode',required=True)
    cmd.add_argument('--form',required=True,choices=('pocong','rambut_panjang'))
    args=cmd.parse_args();ep=episode(args.episode)
    if not untouched_story(ep):raise ValueError('use init --cinematic first')
    author(ep,args.form)

if __name__=='__main__':main()
