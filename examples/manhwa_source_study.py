"""Author the full-body reference V3 motion study into a fresh episode."""
import argparse
from .manhwa_study import native_data
from kampung import model

def data():
    p,c,w,t,d=native_data()
    for a in c:
        if a['id'] not in ('rana','ika'):continue
        ika=a['id']=='ika'
        a['illustration'].update(version='manhwa_v3_source',model=a['id'])
        a['illustration'].pop('shirt_fit',None)
        a.update(height=1.61 if ika else 1.69)
    return p,c,w,t,d

def author(ep):
    if not model.untouched_story(ep):raise ValueError('Use a freshly initialized episode.')
    for k,v in zip(('project','cast','worlds','treatment','dialogue'),data()):
        model.write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# V3 reference motion study\n\nSource vector outfits in the terrain, turn, crouch and close acting studies. Speech is manual viseme guidance, without a voice recording.\n',encoding='utf-8')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',required=True)
    author(model.episode(ap.parse_args().episode))
