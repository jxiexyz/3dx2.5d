"""Original Riso art on a normal native hybrid episode; stills are sufficient."""
import argparse

from .manhwa_v8_study import data as prior
from kampung import kampung_riso, model


def data():
    p,c,w,t,d=prior()
    p['character_art']=kampung_riso.VERSION
    for a in c:
        m=a['id']
        if m not in kampung_riso.SOURCE_COLORS:
            continue
        col=kampung_riso.SOURCE_COLORS[m]
        a.update(skin=col['skin_base'],shirt=col['shirt_base'],bottom='#111112',
                 hair_color='#111112',shoe='#D2382C',
                 illustration=dict(version=kampung_riso.VERSION,model=m,hair_motion=.64 if m=='ika' else 0.0))
    return p,c,w,t,d


def author(ep):
    if not model.untouched_story(ep):raise ValueError('Use a freshly initialized local episode.')
    for k,v in zip(('project','cast','worlds','treatment','dialogue'),data()):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Kampung Riso · Jalan Setelah Angin\n\nUji desain untuk Rana dan Ika: langkah, jongkok, duduk, menoleh dan membawa barang. Arahan mulut tidak menambah audio.\n',encoding='utf-8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',required=True)
    author(model.episode(ap.parse_args().episode))
