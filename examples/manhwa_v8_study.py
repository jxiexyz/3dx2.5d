"""Native V8 motion and expression proof, using the real Hybrid scene/rig."""
import argparse
from .manhwa_source_study import data as source_study
from kampung import model


def data():
    p,c,w,t,d=source_study()
    p['character_art']='manhwa_v8'
    for a in c:
        if a['id'] not in ('rana','ika'):continue
        ika=a['id']=='ika'
        a['illustration']=dict(version='manhwa_v8',model=a['id'],hair_motion=1. if ika else 0.)
        a.update(height=1.61 if ika else 1.69,build=1.,face_shape='oval',portrait_age='adult',
              skin='#FFF5EF' if ika else '#FFF1E9',shirt='#A4C6CF' if ika else '#E6C4A1',
              bottom='#101011',hair_color='#101011',blink_offset=12)
    for s in t['shots']:
        if s['id']=='jawab':
            k=s['camera'][0]
            k['lens']*=1.22
            k['eye'][0]=.31
            k['eye'][2]=7.54
        if s['id']=='jeda_ika':
            # Face close enough to sample the independent portrait contour.
            k=s['camera'][0];k['lens']*=1.16
            x,z=s['actors'][0]['path'][0]['at']
            k['eye'][0]=x+.22;k['look'][0]=x-.04
    return p,c,w,t,d


def author(ep):
    if not model.untouched_story(ep):raise ValueError('Use a freshly initialized local episode.')
    for k,v in zip(('project','cast','worlds','treatment','dialogue'),data()):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# V8 · Jalan Setelah Angin\n\nLatihan karakter asli V8: langkah, lari, jongkok, duduk, bertukar pandang dan membawa barang. Anotasi mulut tidak menambah audio.\n',encoding='utf-8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--episode',required=True)
    author(model.episode(ap.parse_args().episode))
