"""Original silent practice scene and a separately authored daytime carpentry set."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from kampung.stilt_stage import Deck
from .demo import cam,pos,behaviour,person
from .screenplay_stories import cast

def section(distance,half_width,crown,verge,wing):
    return dict(distance=distance,half_width=half_width,crown=crown,verge=verge,wing=wing)

def tree(id,x,z,h,sp,seed,kind='tree'):
    return dict(id=id,kind=kind,at=[x,z],height=h,spread=sp,seed=seed,stems=2 if kind=='tree' else 4)

def lamp(id,home,side,u,h,face,power=.9,radius=1.7):
    # at is the ordinary source asset hint; runtime computes physical point from mount.
    return dict(id=id,kind='practical',at=home['at'],height=h,intensity=power,radius=radius,
                mount=dict(building=home['id'],side=side,center=u,height=h,face=face))

def timber(id,at,day=False,yaw=0.):
    h=dict(id=id,kind='timber_house',at=at,yaw=yaw,dimensions=[4.62,3.98,2.45],
         elevation=.595,porch=1.13,stairs=dict(width=1.44,run=1.32,steps=4),wall='#a97955',
         roof='#46464b',timber=dict(door='open',door_width=1.20,door_height=2.12,wall_direction='horizontal',
                board_width=.238,board_strength=.64,floor_direction='along',trim='#805c44',windows=[
                    dict(side='right',center=.40,width=1.04,sill=.89,height=.89,state='open'),
                    dict(side='back',center=.93,width=.85,sill=.89,height=.80,state='shuttered')]))
    if day:
        h.update(wall='#b38961',roof='#575767',dimensions=[4.34,3.62,2.29],elevation=.46,porch=.84,
                 stairs=dict(width=1.12,run=1.05,steps=3))
        h['timber'].update(wall_direction='vertical',floor_direction='across',board_width=.29,
                           trim='#6b5343',board_strength=.59)
    return h

def fixture(day=False):
    home=timber('pondok_sadap' if day else 'rumah_ulin',[.32,10.7],day,-17. if day else 0.)
    d=Deck.from_obj(home)
    def coord(x,y,z):return list(d.point(x,y,z))
    def at(x,z):
        a,_,b=coord(x,0,z)
        return [a,b]
    def camera(t,a,b,l,anchor=.48,ease='linear'):
        return cam(t,coord(*a),coord(*b),l,anchor,ease)
    terrain=[section(0,.81,0,0,1.4),section(1.62,.83,.13,.30,1.5),
             section(3.67,.97,.29,.57,2.4),section(5.42,1.17,.16,.38,2.0),
             section(7.2,1.39,0,0,2.3)]
    if day:
        terrain=[section(0,.66,0,0,1.1),section(1.7,.79,.20,.15,1.35),
                 section(3.43,.86,.11,.29,1.1),section(5.6,1.15,0,0,1.64)]
    id='halaman_kebun' if day else 'beranda_ulin'
    plant=[(-4.75,-4.75,6.8,3.5,12,'tree'),(-5.80,-.10,8.2,4.0,44,'tree'),
           (-3.60,2.76,7.6,3.8,157,'bamboo'),(4.38,-1.12,6.5,2.9,319,'tree'),
           (6.1,4.2,8.8,3.9,332,'tree'),(-1.,6.3,9.2,4.8,557,'tree'),
           (-5.82,6.65,9.8,4.7,641,'tree'),(2.64,7.57,8.29,4.3,123,'tree'),
           (7.61,9.18,8.9,4.4,431,'bamboo'),(-4.37,9.3,9.7,4.5,142,'tree')]
    plants=[tree('pohon_'+str(i),*at(x,z),h,span,seed,k) for i,(x,z,h,span,seed,k) in enumerate(plant)]
    w=dict(id=id,extent=65,wind=.25 if not day else .17,
           atmosphere=dict(mist=.13,moon_yaw=26,moon_elevation=22,moon_strength=.43),
           setting=dict(context='home',landmark=home['id'],cues=['pohon_2'],
                        ridges=[dict(id='bukit_belakang',color='#363e46',crest=[
                            [-25.,.6,26.],[-15.,2.8,25.],[-7.,2.4,23.],[1.7,4.4,25.],
                            [12.3,2.8,22.],[18.5,2.08,26.],[26.8,.8,29.]])]),
           yard=dict(building=home['id'],sections=terrain,earth='#5d5845',trail='#9e7a53'),
           objects=[home,lamp('pelita_serambi',home,'front',-1.23,1.48,'outside',.99,2.40),
              lamp('pelita_kamar',home,'back',.32,1.41,'inside',.76,2.12),
              dict(id='bangku',kind='bench',at=at(1.38,.48),dimensions=[1.27,.40,.41],
                   material='#7b6850',yaw=home['yaw']+90),*plants],
           dressing=[dict(id='serambi',context='porch',building=home['id'],use='entry',finish='modest',
                     items=[dict(kind='water_jar'),dict(kind='reed_tray')],reason='Kendi di tepi serambi; tangga dan ambang sengaja kosong.')])
    who=cast('danu','Danu','#6b8375','short_part',1.63,'square')
    def actor(keys,events=None,heading=None):
        a=person('danu',[pos(t,*at(x,z),ee) for t,x,z,ee in keys],
                 *(events or [behaviour(0,'walk','rear')]))
        a.update(contact='terrain',step_m=.285)
        if heading is not None:a['heading']=heading
        return a
    def shot(id,n,k,d,c,actions,f,beat):
        return dict(id=id,name=n,type=k,world=w['id'],duration=d,camera=c,actors=actions,
                    focus=f,beat=beat,captions=[])
    opening=actor([(0.,-.15,d.base-2.25,'linear'),(.33,-.15,d.base-2.25,'linear'),
        (1.26,-.04,d.base-1.50,'smooth'),(2.62,.01,d.base-.05,'linear'),
        (3.86,.03,d.edge+.24,'linear'),(4.75,.04,d.edge+.75,'smooth')])
    if day:
        w['objects']=[q for q in w['objects'] if q['id']!='pelita_kamar']
        w['yard']['trail']='#957e5c'
        shots=[shot('buka_kebun','Jalan kebun dan pondok papan','establish',2.65,[
            camera(0,(-3.1,2.85,-9.5),(.1,1.90,-1.85),.58,.49),
            camera(2.65,(-2.72,2.81,-9.5),(.1,1.91,-1.78),.58,.49,'smooth')],
            [],home['id'],'Pondok kebun berdiri pada tanah yang naik sebelum tangga; potong hanya setelah lokasi terbaca.'),
            shot('ruang_kebun','Papan silang di dalam','medium',2.70,[
            camera(0,(-1.41,1.80,-1.34),(.49,1.45,1.43),.485,.444)],
            [actor([(0,.88,.49,'linear')],[behaviour(0,'idle','right')])],
            'danu','Pintu dan jendela tetap milik ruang yang sama; dinding belakang dan samping bertemu di sudut.')]
        return [who],w,dict(shots=shots,audio=[])
    porch=actor([(0.,.04,d.edge+.75,'linear'),(.82,.02,-d.hd-.18,'smooth'),(2.12,.02,-d.hd+.71,'linear'),
                 (2.77,.08,-d.hd+1.01,'smooth')],
                [behaviour(0,'walk','right'),behaviour(2.69,'idle','right')])
    room=actor([(0.,.08,-d.hd+1.01,'linear'),(1.23,.10,-d.hd+1.01,'linear'),
                (2.10,.22,-d.hd+.99,'smooth')],[dict(t=0.,act='idle',face='front'),
                dict(t=.38,act='look',face='front',glance=16.),dict(t=1.10,act='idle',face='front')],heading=12.)
    shots=[shot('jalan_pulang','Jalan tanah menuju lampu','establish',5.05,[
        camera(0,(-3.7,2.60,-9.15),(.08,1.66,-2.36),.56,.47),
        camera(5.05,(-3.25,2.64,-8.91),(.06,1.72,-2.19),.56,.47,'smooth')],
        [opening],home['id'],'Danu sudah terlihat berjalan pelan; lampu menempel di papan kiri pintu. Ia menyusuri jalan, menapak di undakan, dan sampai ke serambi.'),
        shot('pelita_ambang','Melewati pelita yang sama','medium',2.9,[
        camera(0,(-1.93,1.98,-4.47),(.03,1.71,-2.09),.49,.47)],
        [porch],'danu','Dari dekat, pelita yang sama tetap pada dinding saat Danu melewati ambang.'),
        shot('rumah_tenang','Jeda di dalam rumah','reverse',3.1,[
        camera(0,(1.46,1.94,1.59),(-.49,1.49,-1.26),.52,.46)],
        [room],'danu','Posisi tidak berubah pada cut. Danu berhenti dan menoleh sebentar ke arah jalur yang baru dilaluinya.')]
    treatment=dict(shots=shots,audio=[],entrances=[dict(actor='danu',building=home['id'],shot='jalan_pulang',
                  next='pelita_ambang',arrival='porch',practical='pelita_serambi')])
    return [who],w,treatment

def baseline(data):
    cast,w,t=deepcopy(data); y=w.pop('yard');t.pop('entrances',None)
    obj=w['objects'][0]
    d=Deck.from_obj(obj)
    p=lambda v:[d.point(0,0,v)[i] for i in (0,2)]
    obj['kind']='stilt_house';obj.pop('timber')
    w['paths']=[dict(id='jalan_lama',points=[p(d.base-y['sections'][-1]['distance']),p(d.base)],
                     width=y['sections'][0]['half_width']*2,rise=0.)]
    for o in w['objects']:
        if 'mount' in o:
            from kampung.timber import lamp_point
            mount=o.pop('mount');x,_,z=lamp_point(d,mount,0,0,.235)
            o['at']=[x,z]
    return cast,w,t

def editorial(day):
    from .editorial_story import spec
    quiet=dict(mode='silent')
    if day:
        title='Pondok di Kebun'
        beats=[
            spec('jalan','hook','Baca jalan sebagai satu bentuk dari tanah ke pondok.',
                 'Tangga terlihat sebagai ujung jalur, bukan bagian tanah yang mengambang.',[],quiet,
                 'buka_kebun',1.42,dict(kind='prop',id='pondok_sadap'),'Tangga dan dua sisi pondok.',.11),
            spec('bingkai','escalation','Amati bahwa lampunya tetap menapak pada dinding papan.',
                 'Pengait terlihat pada papan tegak, tidak dipasang di udara.',['jalan'],quiet,
                 'buka_kebun',1.93,dict(kind='prop',id='pelita_serambi'),'Badan lampu dan pengaitnya.',.015),
            spec('sudut','payoff','Uji dinding tertutup dari posisi interior.',
                 'Bukaan dan lantai masih sesuai pondok yang terlihat dari luar.',['jalan'],quiet,
                 'ruang_kebun',1.32,dict(kind='actor',id='danu'),'Danu menapak di lantai; papan dan jendela tetap terbaca.',.11,['jalan'])]
    else:
        title='Lampu di Beranda'
        beats=[
            spec('pulang','hook','Kenalkan beranda dan pelita sebelum memotong.',
                 'Jalan dan cahaya menunjuk pintu yang harus Danu dekati.',[],quiet,
                 'jalan_pulang',.23,dict(kind='prop',id='pelita_serambi'),'Lampu kecil menempel di papan.',.016),
            spec('ambang','escalation','Ikuti Danu melewati ambang, bukan melompati ruang.',
                 'Kaki beralih dari serambi ke rumah; lampu tidak berpindah.',['pulang'],quiet,
                 'pelita_ambang',1.14,dict(kind='actor',id='danu',activity='walk'),
                 'Danu, ambang, dan pelita masih satu ruang.',.13),
            spec('sampai','payoff','Tahan hasilnya sampai penonton tahu posisi Danu.',
                 'Danu diam di balik ambang; luar hanya terlihat melalui pintu.',['ambang'],quiet,
                 'rumah_tenang',1.00,dict(kind='actor',id='danu'),'Badan dan kaki di lantai; jalur terlihat dari celah pintu.',.16,['pulang'])]
    return dict(schema_version=1,title=title,tags=['kayu','rumah','jalur'],
                goal='Penonton tahu bagaimana jalan bertemu ruang rumah.',
                stakes='Tanpa ambang dan lampu yang mantap, perpindahan gambar akan terasa seperti pindah tempat.',
                question='Di mana jalan tanah berakhir dan ruang rumah mulai?',
                ending_image='Lantai papan menyambung dari ambang yang sama.',beats=beats)

def author(ep,day=False,old=False):
    if not untouched_story(ep):
        raise ValueError('start with main.py init')
    data=fixture(day)
    if old:data=baseline(data)
    people,w,t=data
    settings=json_read(ROOT/'configs/campaign.json')
    settings.update(palette='rimba_day' if day else 'rimba_night',captions='off')
    write(ep/'project.json',settings);write(ep/'cast.json',people);write(ep/'worlds.json',[w])
    write(ep/'treatment.json',t)
    if not old:write(ep/'editorial.json',editorial(day))
    (ep/'story.md').write_text(
        '# Pondok di Kebun\nPotret siang: pondok papan kebun punya lantai, sudut tertutup, dan jalan bersambung.\n' if day else
        '# Lampu di Beranda\nDanu pulang seorang diri. Dari jalan tanah, ia melihat pelita di dekat pintu rumah; cahaya kecil itu masih menyala. Dia naik tanpa buru-buru, terus melewati lampu yang sama dan berhenti sesampainya di dalam.\n',
        encoding='utf-8')

def main():
    cli=argparse.ArgumentParser();cli.add_argument('--episode',required=True)
    cli.add_argument('--day',action='store_true');cli.add_argument('--baseline',action='store_true')
    a=cli.parse_args();author(episode(a.episode),a.day,a.baseline)

if __name__=='__main__':main()
