"""Three original authored locations, not engine presets or production templates."""
from argparse import ArgumentParser
from kampung.model import episode, untouched_story, write
from kampung.style import ROOT, json_read
from .demo import cam, pos, person, behaviour
from .screenplay_stories import cast, take

FPS=24

def area(x,z,u,v):
    return [[x,z],[u,z],[u,v],[x,v]]

def cover(seed,regions,density=.55,scale=1.18):
    return dict(context='trail',seed=seed,density=density,patch_scale=scale,regions=regions)

def tree(id,x,z,h,s,kind='tree',seed=242,**opts):
    return dict(id=id,kind=kind,at=[x,z],height=h,spread=s,seed=seed,
                stems=7 if kind=='bamboo' else 2,**opts)

def rock(id,x,z,w,d,h,seed=22,color='#777c64'):
    return dict(id=id,kind='outcrop',at=[x,z],dimensions=[w,d,h],seed=seed,color=color)

def ridge(id,z,levels,color):
    xs=(-59,-41,-27,-16,-6,3,13,23,35,49,63)
    # Rounded interstitial shoulders, without turning every hill into the
    # same hand-coded triangle. The extra points still belong to world geometry.
    crest=[]
    for j,(x,y) in enumerate(zip(xs,levels)):
        crest.append([x,y,z+(j%3)*2.3])
        if j+1<len(xs):
            b=levels[j+1];prev=levels[max(0,j-1)];after=levels[min(j+2,len(xs)-1)]
            crest.append([.5*(x+xs[j+1]),.5*(y+b)+.055*(y+b-prev-after),
                          z+.5*((j%3)+((j+1)%3))*2.3])
    return dict(id=id,crest=crest,color=color)

def path(id,p,width=1.17,color='#8a765c'):
    return dict(id=id,points=p,width=width,rise=.015,color=color)

def river(variation=False):
    sections=[dict(along=z,center=x,width=w) for z,x,w in (
        (-10,-.64,5.25),(-2,-.82,5.5),(4,-.24,5.4),(8,0.,5.1),(12,.7,4.65),
        (18,2.92,4.30),(23,5.45,4.85),(31,4.0,6.8),(42,.8,8.4),(49,-.9,9.4))]
    wet=dict(id='arus_cilegok',mode='river',sections=sections,flow=.91,reflection=.24,
             seed=202,level=.031,ripple=.59,color='#526e6d')
    bridge=dict(id='jembatan_ulin',ends=[[-4.5,7.86],[4.7,7.86]],width=1.62,rise=.82,
                color='#69503b',rails=True,posts=True)
    trees=[tree(f'pepohonan_{i}',x,z,h,s,k,102+i*20) for i,(x,z,h,s,k) in enumerate([
        (-4.34,-.7,8.10,4.5,'tree'),(-6.1,4.8,7.0,5.,'tree'),(6.7,5.,8.15,4.02,'bamboo'),
        (-3.65,11.8,5.2,3.55,'tree'),(5.2,12.7,6.75,3.99,'tree'),(-4.9,17.1,7.3,5.4,'tree'),
        (9.41,17.9,8.61,4.7,'tree'),(.2,19.9,4.4,3.2,'bamboo'),(9.8,25.8,7.90,6.5,'tree'),
        (-1.,26.6,7.60,5.8,'tree'),(-9.48,25.5,8.8,6.8,'tree'),(13.,26.,6.6,4.3,'tree')])]
    stones=[rock('batu_hulu',-3.82,12.34,1.3,1.2,.54),rock('batu_hilir',4.85,4.5,1.73,1.23,.71,26),
            rock('batu_ambang',5.3,9.1,.89,.82,.45,21)]
    ways=[path('kiri',[[-8.6,4.2],[-6.8,6.32],[-4.54,7.86]],1.28),
          path('kanan',[[4.72,7.86],[6.7,8.09],[9.,13.8]],1.24)]
    w=dict(id='cilegok',extent=80,wind=.13,paths=ways,objects=[*trees,*stones],
           atmosphere=dict(mist=.12),ground_cover=cover(191,[area(-7,2,-3.0,12),area(3.0,2,7,15),area(-6,11,-1.5,25)],.70,1.22),landform=dict(water=wet,bridge=bridge),
           setting=dict(context='river',landmark='arus_cilegok',cues=['jembatan_ulin','batu_hulu'],route=['kiri','kanan'],
             ridges=[ridge('hulu_jauh',49,[7.,9.,14.,17.,18.,14.,7.,10.,13.,10.,6.],'#526858'),
                     ridge('hulu_dekat',34,[3.,5.,9.,12.,7.,4.,4.,8.,10.,8.,4.],'#466555')]))
    if variation:
        # Same geometry API, a post-free low crossing, reversed current and no rails.
        w['id']='cilegok_balik'
        wet.update(flow=-.58,seed=264,ripple=.38)
        bridge.update(rise=.63,width=1.26,posts=False,rails=False)
    return w

def lake(variation=False):
    frame=[[-14.,6.8],[-8.,4.8],[5.,4.4],[11.8,7.7],[15.,14.9],[12.1,24.2],[5.2,28.],
           [-7.4,27.6],[-14.9,20.4],[-17.2,13.]]
    w=dict(id='telaga',extent=84,wind=.12,atmosphere=dict(mist=.16,moon_strength=.61,moon_yaw=-27),
        landform=dict(water=dict(id='cermin_telaga',mode='lake',outline=frame,level=.027,seed=373,
            reflection=.64,ripple=.31,color='#52686a')),
        objects=[
            tree('pohon_dekat',-5.1,3.8,7.3,4.4,'bamboo',119),
            tree('pohon_tanjung',13.,8.6,6.5,4.37,'tree',196),
            tree('pohon_belakang',16.75,17.,5.6,4.18,'tree',277),
            tree('pohon_seberang',-14.7,26.5,6.8,4.67,'tree',121),
            tree('pohon_seberang_kecil',-11.6,26.8,4.7,3.44,'tree',343),
            tree('pohon_sela',8.5,28.8,5.7,3.89,'tree',88),
            rock('batu_telaga',4.92,3.37,2.25,1.45,.71,51,'#646a60'),
            rock('batu_gagang',8.97,5.1,1.4,1.03,.53,81,'#777968'),
            rock('batu_kiri',-3.3,4.05,1.22,.75,.44,21,'#6e7562'),
            rock('batu_tepi',2.84,3.71,1.16,.74,.38,67,'#656a60'),
            *[tree(f'pepohonan_telaga_{i}',x,z,h,s,'tree',98+i*36)
              for i,(x,z,h,s) in enumerate([
                (-13.4,25.4,3.1,4.3),(-8.8,29.0,4.15,4.7),(-4.6,28.8,3.49,4.3),
                (1.1,30.3,4.6,5.1),(7.8,29.7,4.3,5.2),(11.8,27.9,3.7,4.5),
                (15.76,19.98,4.1,4.0),(16.2,23.85,5.9,5.71),(13.7,28.1,5.4,4.7)])]],
        ground_cover=cover(272,[area(-13.7,-.5,11.2,3.8),area(12.,5.,18.,24.),area(-15.,26.,15.,33.)],.55,1.29),
        paths=[path('bibir_telaga',[[-8.,3.65],[-3.1,3.02],[.13,2.77],[4.54,2.46],[8.1,3.2]],.84,'#918069')],
        setting=dict(context='lake',landmark='cermin_telaga',cues=['batu_telaga','pohon_tanjung'],
          route=['bibir_telaga'],ridges=[
           ridge('sabuk_jauh',78,[9,12,19,28,34,26,30,22,19,13,11],'#7b8181'),
           ridge('rusuk_barat',53,[10,12,14,19,16,19,14,13,18,18,16],'#65736d'),
           ridge('kawah_balik',37,[5,8,12,12,10,8,8,15,18,20,14],'#53655e')]))
    if variation:
        w['id']='telaga_hening'
        w['landform']['water'].update(reflection=.21,ripple=.13)
        for v in w['landform']['water']['outline']:
            v[1]+=1.1  # Move the physical shoreline; all nearby chosen props stay on dry land.
        w['objects'][1]['at']=[14.4,10.5]
        w['objects'][5]['at']=[10.1,30.2]
        # A still pool and a rising shore can share one projected world. Keep
        # each near-water terrain vertex beneath the single water surface.
        w['landform']['terrain']=dict(x=[-25.,-15.,-6.,3.,12.,22.],
            z=[-3.,1.,4.,6.,15.,24.,30.,34.,42.],max_grade=.62,color='#77765d',
            heights=[[v]*6 for v in (.28,.19,.009,0.,0.,0.,0.,.26,1.47)])
    return w

def mountain(variation=False):
    grid=dict(x=[-21.,-9.,-4.,1.,6.,12.,21.],z=[-3.,3.,8.,13.,19.,27.,37.],
       heights=[[.15,.08,.11,.24,.21,.13,.02],[.12,.26,.40,.63,.61,.38,.19],
                [.20,.60,.93,1.43,1.66,1.22,.49],[.30,1.28,1.66,2.29,2.72,2.04,.99],
                [.45,1.92,2.61,3.47,3.95,3.,1.58],[.67,2.83,3.95,4.82,5.19,4.06,2.14],
                [1.30,3.91,5.28,6.43,6.44,5.19,3.41]],
       color='#746c51',max_grade=.56)
    trail=path('jalan_punggung',[[-2.92,2.42],[-.65,6.25],[.45,8.95],[.45,11.1],
                 [-1.91,16.12],[-.81,19.5],[2.70,23.80],[2.55,27.5]],1.21,'#98896d')
    foliage=[tree(f'cantigi_{j}',x,z,h,s,'tree',36+j*112,
                 leaf_color='#52654e',stem_color='#625b47') for j,(x,z,h,s) in enumerate([
        (-4.73,3.32,3.1,3.12),(3.6,7.29,3.7,3.7),(-3.9,12.94,2.3,2.76),
        (3.0,15.,2.34,2.45),(-5.62,19.8,3.25,4.0),(-8.32,24.9,3.1,3.26),
        (7.89,24.6,2.75,3.19),(-4.07,24.2,2.8,3.64),(4.58,21.38,1.6,2.0),(12.3,28.,2.03,2.4)])]
    stones=[rock('batu_punggung',2.6,10.92,2.14,1.47,1.21,32,'#787868'),
       rock('batu_turun',-2.5,8.5,1.3,1.28,.69,23,'#7e806b'),
       rock('penanda_puncak',.88,22.64,.78,.65,.71,10,'#757967'),
       rock('batu_ujung',5.4,17.97,1.96,1.25,1.24,77,'#727865')]
    w=dict(id='punggung',wind=.24,extent=85,atmosphere=dict(mist=.22),landform=dict(terrain=grid),
        ground_cover=cover(83,[area(-12.,2.75,-1.,25),area(.4,5.28,9.,22.),area(-8.5,17.6,7.1,31.)],.73,1.32),
        paths=[trail],objects=[*foliage,*stones],setting=dict(context='mountain',landmark='puncak_dua',
         cues=['batu_punggung','jalan_punggung'],route=['jalan_punggung'],ridges=[
          ridge('puncak_jauh',76,[11,19,24,27,36,31,23,32,35,26,17],'#858587'),
          ridge('puncak_dua',49,[7,9,10,16,27,18,14,21,24,17,14],'#697b72'),
          ridge('punggung_dekat',38,[5,6,8,11,15,11,7,10,16,13,8],'#5c6f5e')]))
    if variation:
        w['id']='punggung_lain'
        w['objects'][0]['at']=[-4.9,5.1]
        grid['heights']=[[y*.77 for y in row] for row in grid['heights']]
        trail['points']=[[-2.92,2.42],[-.65,6.25],[.45,8.95],[.43,11.1],
                         [-.95,15.1],[-1.5,19.5],[.81,24.5],[1.7,27.5]]
    return w

def motion(id,seq):
    a=person(id,[pos(t,x,z,'linear') for t,x,z in seq],behaviour(0,'walk','rear'))
    a.update(contact='terrain',step_m=.34)
    return a

def stage(variation=False):
    r,l,m=river(variation),lake(variation),mountain(variation)
    a,b,c='bayu','nila','darma'
    cast_rows=[cast(a,'Bayu','#798068','crop',1.63,'square'),
               cast(b,'Nila','#967159','tie',1.60,'oval'),cast(c,'Darma','#837441','short_part',1.72,'tapered')]
    shots=[]
    def camera(d,e,k,ee=None,kk=None,lens=.49,a=.48):
        return [cam(0,e,k,lens,a),cam(d,ee or e,kk or k,lens,a,'smooth')] if ee else [cam(0,e,k,lens,a)]
    def add(w,key,cue,kind,d,actors,keys,*,palette='rimba_day',focus=None):
        shots.append(take(w,key,cue,kind,d,actors,keys,focus,palette=palette))
    d=2.25
    add(r,'sungai_sisi','Ikuti alur sungai ke jembatan; Bayu sudah bergerak.', 'establish',d,
        [motion(a,[(0,-3.91,7.86),(d,-1.11,7.86)])],
        camera(d,[4.85,2.60,.59],[-.12,1.02,11.4],[4.52,2.66,.65],[.02,1.1,11.06],.518))
    add(r,'jembatan','Lihat kaki, papan dan arus di bawahnya.', 'wide',2.25,
        [motion(a,[(0,-1.11,7.86),(2.25,1.72,7.86)])],
        camera(2.25,[-1.14,1.91,3.05],[.49,.99,8.5],[-.89,1.93,3.17],[.70,1.0,8.5],.500))
    add(l,'tepi_telaga','Batu tepi dan pegunungan yang memagari air tenang.', 'establish',2.,
        [motion(b,[(0,-.81,2.81),(2.,.22,2.80)])],
        camera(2.,[.05,2.65,-2.14],[.54,.46,22.6],[.42,2.55,-2.03],[.64,.61,22.6],.535,.46))
    add(l,'riak_telaga','Lihat pantulan dari tanjung; air tetap memiliki batas.', 'wide',1.75,[],
        camera(1.75,[10.5,2.36,5.85],[2.03,.74,20.45],[10.26,2.31,5.80],[1.95,.69,20.59],.505,.44),
        palette='rimba_night')
    add(m,'jalur_atas','Punggung dan tikungan memberi tujuan pendaki.', 'establish',2.25,
        [motion(c,[(0,-1.45,4.93),(2.25,-.10,7.58)])],
        camera(2.25,[-.42,2.18,1.38],[.90,2.75,20.],[-.16,2.26,1.59],[.84,2.63,20.0],.540,.426))
    add(m,'langkah_naik','Jalan mendaki membuat batu yang sama bergeser relatif terhadap puncak.', 'medium',2.25,
        [motion(c,[(0,-.10,7.58),(2.25,.44,10.55)])],
        camera(2.25,[-1.44,2.43,5.52],[.22,2.48,10.61],[-1.55,2.68,6.27],[.57,2.83,12.1],.47,.492),focus=c)
    if variation:
        # In a shade study, frame a new shoreline angle and raise the ascent view.
        shots[2]['camera']=camera(2.,[-4.67,2.43,.23],[.41,1.76,18.87],lens=.493,a=.453)
        shots[4]['camera']=camera(2.25,[.38,2.46,.05],[-.31,2.74,20.],lens=.516,a=.445)
        shots[3]['palette']='late_dusk'
    return cast_rows,[r,l,m],shots

def author(ep,variation=False):
    if not untouched_story(ep):
        raise ValueError('Start from a fresh main.py init episode.')
    actors,worlds,shots=stage(variation)
    p=json_read(ROOT/'configs/campaign.json')
    p.update(fps=FPS,palette='rimba_day')
    for k,v in [('project',p),('cast',actors),('worlds',worlds),('treatment',dict(shots=shots,audio=[]))]:
        write(ep/(k+'.json'),v)
    (ep/'story.md').write_text('# Bentang Yang Dilewati\n\nSungai berarus, telaga hening, dan lereng yang sedang didaki. Tiga lokasi yang berbeda, dua pandang per lokasi.\n',encoding='utf-8')

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--episode',required=True);p.add_argument('--variation',action='store_true')
    a=p.parse_args()
    author(episode(a.episode),a.variation)
