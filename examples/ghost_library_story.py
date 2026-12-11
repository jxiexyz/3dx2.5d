"""An original fiction proof: a familiar marker no longer feels safe."""
import argparse
from copy import deepcopy
from kampung import model,ghost
from kampung.ghost_registry import Registry,state_recipe
from kampung.style import ROOT,json_read
from .demo import cam,pos
from .dressing_story import k as prop
from .narrative_rehearsals import trail

BLUEPRINT=dict(schema_version=1,ghosts=[
    dict(id='simpul',name='Kuyang di Ujung Palang',preset='kuyang',
         role='Gives a passing shadow at the recognizable gate, then glides into clear view across the path.'),
    dict(id='tudung',name='Pocong Tudung Rapat',preset='pocong_tudung_rapat',
         role='An uncast family variant for independent shape and cloth proof.')
])


def author(ep):
    if not model.untouched_story(ep):raise ValueError('use a fresh initialized episode')
    old,w,ss,screen,_,n=trail()
    r=Registry.load(ep)
    newer,_=ghost.build_cast(BLUEPRINT,r)
    cast=[x for x in old if x['id']!='simpul']+newer
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='rimba_night',script_gate='cinematic',renderer='threejs',fps=24,captions='off')
    # A real foreground post shares this world, so cloth/hair is not drawn over it.
    w['objects'].append(prop('tiang_rimbun','authored',.06,9.18,parts=[
        dict(id='inti',kind='box',color='#594537',points=[[-.059,-.035,-.09],[.059,2.55,.09]])]))
    ss[0]['duration']=2.08
    start=deepcopy(ss[2]['actors'][0]);start['path']=[pos(0.,.51,10.12)]
    start['acting'][0].update(act='idle',expression='still')
    st=state_recipe(r.rows['kuyang'],'soft',.67,1.55)
    start['apparition']=st['apparition'];ss[0]['actors'].append(start)
    ss[0]['beat']='Dani melihat tiang dan pita. Seperti ada jejak gelap di baliknya.'
    reveal=ss[2];a=reveal['actors'][0]
    a['path']=[pos(0.,.51,10.12),pos(2.16,1.26,10.37,'smooth')]
    a['acting']=[dict(t=0.,act='haunt',face='front',expression='still'),
                 dict(t=1.27,act='haunt',face='front',expression='menace')]
    stage=state_recipe(r.rows['kuyang'],'fade',.32,2.89)
    a['apparition']=stage['apparition']
    reveal['camera']=[cam(0.,[-.37,1.50,8.03],[.63,1.52,10.15],.78,.48)]
    reveal['name']='Dari balik kayu, kepala terbang terbaca utuh'
    reveal['beat']='Rambut dan bayang-bayang menggantung, tanpa tubuh manusia. Dani tak meneruskan langkah.'
    # Keep the handmade post/marker framing locked while the subject crosses it.
    # An actor-following direction rig would override this physical comparison.
    reveal.pop('direction',None)
    screen['narration']={'mode':'none'};screen['cues']=[];ss[1]['captions']=[]
    n['voices']=[];n['lines']=[]
    screen['brief'].update(title='Bayang di Palang',premise='Dani mengenali pita di palang kebun. Yang melintas di belakangnya bukan orang pulang.',
        promise='Sebuah gerak yang semula bisa dianggap daun berubah menjadi sesuatu yang tidak mau Dani ikuti.')
    screen['characters'][1].update(want='Melewati batas tanpa mendekati Dani.')
    screen['questions'][0]['question']='Apa yang bergerak di belakang palang ketika jalan tampak kosong?'
    screen['facts'][1]['statement']='Bentuk kepala terbang melintas di balik tiang, tanpa sosok manusia yang berjalan.'
    screen['scenes'][0]['cast'].append('simpul')
    n['scenes'][0]['wants'].append(dict(actor='simpul',goal='Melintas tak dikenali sampai melewati tiang.'))
    n['scenes'][1]['timeline_bridge']='The knot in warmer light reminds Dani where the familiar boundary was.'
    n['scenes'][1]['handoff']='When the camera returns to the post, let the outline contradict his familiar memory.'
    n['scenes'][2]['experience']='Let the separate head become legible once, then share Dani’s decision to turn back.'
    n['scenes'][2]['turn']['after']='Dani goes back to the familiar path rather than following the gliding form.'
    n['scenes'][2]['wants'][1]['goal']='Cross the far side of the post at one measured pace.'
    n['beats'][0]['reason']='Dani and the known path are the focus; only a fragment passes near the post.'
    n['beats'][0]['hints'].append('ada_penjaga')
    n['beats'][1]['reason']='Recognize the ribbon by its two ends and shifts in evening light; there is no spoken explanation.'
    n['beats'][2]['reason']='Open the space beside the post long enough to register the detached head, then let it recede.'
    n['apparitions'][0]['reason']='Hold the full form until the cut back to the marked boundary; let it clear the real foreground.'
    n['guards'][0]['hints']=[dict(beat='lampu_memanggil',reason='A low-contrast edge contains no face or definite identity.')]
    b=screen['scenes'][2]['beats'][0]
    b.update(action='Kepala yang melayang melewati sisi tiang. Dani membaca bentuknya tanpa mendekat.')
    b['director_note']='A controlled outline and quiet position change; no imitation of folklore harm.'
    b['evidence']['time']=.5
    b['evidence']['must_read']='Bentuk terpisah dari tubuh baru jelas setelah melintas di sisi tiang.'
    b['closes'][0]['outcome']='Yang bergerak bukan orang yang berjalan pulang; Dani membatalkan langkah.'
    for key,v in [('project',p),('cast',cast),('worlds',[w]),('treatment',dict(shots=ss,audio=[])),
                  ('screenplay',screen),('narrative',n),('ghost',BLUEPRINT)]:
        model.write(ep/(key+'.json'),v)
    (ep/'story.md').write_text('# Bayang di Palang\n\nDani ingat pita yang ia ikat sendiri. Ia menahan langkah ketika bentuk yang tak dikenali melintas di balik tiang. Tidak ada penuturan yang mengumumkannya.\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--episode',required=True)
    args=parser.parse_args();author(model.episode(args.episode))
