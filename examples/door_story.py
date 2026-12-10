"""Two original scenes: a door you can really open, and a differently hung leaf that closes."""
import argparse
import math
from copy import deepcopy
from pathlib import Path
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from kampung import door
from kampung.motion import ease
from .timber_story import fixture as timber_set
from .demo import cam,pos,person,behaviour
from .editorial_story import spec

FPS=30

def fixture(day=False):
    cast,w,_=timber_set(day)
    host=w['objects'][0]
    host['timber']['hinge']=dict(side='right' if day else 'left',swing='outward' if day else 'inward',
                                initial=52. if day else 0.,handle_height=1.087,color='#936944')
    w['earth_material']=dict(color='#a98259' if day else '#9d754f',damp=.55 if day else .16,
                             contrast=.68,scale=1.10,seed=332 if day else 226)
    d=Deck.from_obj(host);leaf=door.from_stage(d);front=-d.hd
    def coord(x,y,z):return list(d.point(x,y,z))
    def at(x,z):
        a,_,b=coord(x,0,z)
        return [a,b]
    def camera(t,a,b,l,anchor=.47,e='linear'):
        return cam(t,coord(*a),coord(*b),l,anchor,e)
    def actor(keys,events,heading=None):
        return dict(person('danu',[pos(t,*at(x,z),s) for t,x,z,s in keys],*events),
                    contact='terrain',step_m=.272,heading=d.yaw*180/math.pi if heading is None else heading)
    def shot(id,n,k,dur,c,actions,f,beat):
        return dict(id=id,name=n,type=k,world=w['id'],duration=dur,camera=c,actors=[actions],
                    focus=f,beat=beat,captions=[])
    first,end=(26,100) if day else (21,86)
    init,goal=(52.,0.) if day else (0.,78.)
    def blocking(angle):
        sign=1 if leaf.side==1 else -1
        x,y,z=leaf.handle(angle,'outside')
        u,v=d.inverse(x,z); angle_r=math.radians(angle)
        if not day:
            return u+.048+.24*math.sin(angle_r)-.072*math.sin(math.pi*angle/78.),v-.205*math.cos(angle_r)-.107
        return u-sign*.048+sign*.165*math.sin(angle_r),v-.201*math.cos(angle_r)-.123
    P=blocking(init)
    Q=blocking(goal)
    samples=[]
    for i in range(13):
        f=first+(end-first)*i/12
        a=init+(goal-init)*ease(i/12,'smooth')
        samples.append((f/FPS,*blocking(a),'linear'))
    def link(operator,start,end):
        return dict(world=w['id'],building=host['id'],actions=[dict(
                         start=dict(shot=operator,t=start/30),end=dict(shot=operator,t=end/30),
                         angle=goal,by=dict(actor='danu',hand='right' if day else 'left',face='outside'))])
    if day:
        # Opposite hinge, outward swing, different light and soil moisture.
        # Danu makes a slow short adjustment as he draws the handle to the jamb,
        # then steps back. The action never places him through the leaf.
        door_shot=shot('tutup','Menutup daun ke jamb','medium',4.8,[
            camera(0,(-2.27,1.87,-4.76),(-.11,1.60,-2.7),.51)],
            actor([(0,*P,'linear'),*samples,(3.83,*Q,'linear'),
                (4.64,-.53,front-.74,'smooth')],
               [behaviour(0,'idle','left'),behaviour(first/30,'walk','left'),
                behaviour(3.31,'idle','left'),behaviour(3.86,'walk','left')],heading=-8.),
            'danu','Danu menarik gagang dari sisi luar lalu mundur. Engsel kanan; daun menutup ke rangka.')
        return cast,w,dict(shots=[door_shot],audio=[],doors=[link('tutup',first,end)])
    # Keep the character and the closed door in the first geography shot.
    wide=shot('tanah','Jalan pulang','establish',4.8,[
        camera(0,(-3.58,2.61,-9.16),(-.04,1.64,-2.49),.55),
        camera(4.8,(-3.10,2.59,-8.85),(-.04,1.73,-2.44),.55,e='smooth')],
        actor([(0,.23,d.base-2.34,'linear'),(.31,.23,d.base-2.34,'linear'),
               (1.26,.12,d.base-1.5,'smooth'),(2.42,.06,d.base-.10,'linear'),
               (3.79,.06,d.edge+.25,'smooth'),(4.56,*P,'smooth')],
              [behaviour(0,'walk','rear'),behaviour(4.57,'idle','rear')]),
        host['id'],'Lampu di kiri sudah menyala. Jalan cokelat naik perlahan menuju tangga dan daun pintu yang masih tertutup.')
    # One uninterrupted picture of hand reaching and pushing.
    open_it=shot('buka','Tangan pada gagang','medium',4.6,[
        camera(0,(-1.68,1.90,-4.73),(.07,1.57,-1.73),.64,.463),
        camera(1.05,(-1.51,1.90,-4.70),(.06,1.58,-1.73),.64,.463,e='smooth'),
        camera(3.15,(.02,1.94,-4.69),(-.13,1.58,-1.81),.64,.463,e='smooth'),
        camera(4.60,(.13,1.95,-4.64),(-.15,1.58,-1.80),.64,.463,e='smooth')],
        actor([(0,*P,'linear'),*samples,(3.13,*Q,'linear'),
              (3.83,.28,front+.77,'smooth'),(4.36,.34,front+1.32,'smooth')],
              [behaviour(0,'idle','left'),behaviour(first/30,'walk','left'),
               behaviour(2.89,'idle','left'),behaviour(3.12,'walk','left'),behaviour(4.35,'idle','left')],heading=5.),
        'danu','Danu menjangkau gagang, mendorong daun baru melewati jalur kosong dan masuk tanpa melompati ambang.')
    arrived=shot('balik','Pintu tetap terbuka','reverse',2.5,[
        camera(0,(1.64,1.95,.98),(-.43,1.57,-2.12),.493,.468)],
        actor([(0,.34,front+1.32,'linear')],[dict(t=0.,act='idle',face='front'),
               dict(t=.46,act='look',face='front',glance=-16)],heading=7.),
        'danu','Sudut rumah bagian dalam. Danu sudah di lantai dalam dan daun yang baru dibuka masih terbuka.')
    t=dict(shots=[wide,open_it,arrived],audio=[],doors=[link('buka',first,end)],
           entrances=[dict(actor='danu',building=host['id'],shot='tanah',next='buka',arrival='porch',practical='pelita_serambi')])
    return cast,w,t

def editorial(day=False):
    if day:return None
    q=dict(mode='silent')
    return dict(schema_version=1,title='Pintu yang Menunggu',tags=['rumah','pintu','tanah'],
                goal='Ikuti pulang Danu dari halaman sampai masuk.',stakes='Lihat daun menutup jalur lalu dibuka oleh orangnya.',
                question='Bagaimana Danu masuk ke pintu rumah yang tertutup?',ending_image='Dari balikan, daun tetap terbuka.',
                beats=[
          spec('kenal','hook','Kenalkan rumah dan pelita di samping daun yang tertutup.',
               'Tahu jalur pulang dan letak pintu.',[],q,'tanah',.33,
               dict(kind='prop',id='pelita_serambi'),'Pelita di samping daun.',.016),
          spec('dorong','escalation','Tahan saat tangan mendorong daun.',
               'Jalur fisik menjadi cukup lebar.',['kenal'],q,'buka',1.72,
               dict(kind='actor',id='danu'),'Tangan, panel, dan rangka di gambar yang sama.',.14),
          spec('akhir','payoff','Lihat keadaan pintu dari sisi dalam.',
               'Orang sudah di balik ambang dan daun tidak menutup sendiri.',['dorong'],q,'balik',.88,
               dict(kind='actor',id='danu'),'Tubuh, lantai, dan daun terbuka terbaca.',.14,['kenal'])])

def author(ep,day=False):
    if not untouched_story(ep):
        raise ValueError('start with main.py init')
    people,w,t=fixture(day)
    project=json_read(ROOT/'configs/campaign.json')
    project.update(palette='rimba_day' if day else 'rimba_night',captions='off')
    write(ep/'project.json',project);write(ep/'cast.json',people);write(ep/'worlds.json',[w]);write(ep/'treatment.json',t)
    if not day:write(ep/'editorial.json',editorial())
    (ep/'story.md').write_text('# Pintu yang Menunggu\n\nDanu menyusuri tanah ke rumah. Di beranda, ia menekan gagang dan mendorong daun dengan tangan, lalu melangkah masuk. Dari dalam, pintu masih terbuka.' if not day else
        '# Menutup pintu pondok\n\nPondok kebun selepas gerimis. Danu menurunkan gagang dan menarik daun ke rangka dari luar, lalu melepaskan tangan.',
        encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--episode',required=True);parser.add_argument('--day',action='store_true')
    o=parser.parse_args();author(episode(o.episode),o.day)
if __name__=='__main__':main()
