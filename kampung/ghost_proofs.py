"""Native, still-only diagnostics from the episode's actual renderer."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from . import ghost,ghost_stage
from .ghost_registry import Registry,state_recipe
from .model import private_file,validate,ids,write,source_hash
from .render import Renderer
from .style import ROOT,json_read
from .world import World
from .zoom import view

FACING=(('Depan',(0.,-1.)),('Samping',(-1.,0.)),('Belakang',(0.,1.)))


def run(ep,character,palette=None):
    registry=Registry.load(ep)
    c=json_read(private_file(ep,'cast.json'));validate('cast',c);cast=ids(c,'ghost proof cast')
    registry.verify_cast(cast)
    if character not in cast or not ghost.is_ghost(cast[character]):
        raise ValueError('ghost-proof requires an existing apparition cast ID')
    g=cast[character];form=g['ghost']['form']
    profile_id=g['ghost'].get('species',{'bound_shroud':'pocong','loose_veil':'rambut_panjang'}.get(form))
    p=registry.rows[profile_id]
    source=json_read(private_file(ep,'project.json'));validate('project',source)
    active_palette=palette or source['palette']
    if active_palette not in json_read(ROOT/'configs'/'palettes.json'):
        raise ValueError('unknown ghost proof palette')
    fps=source['fps']
    cfg={**source,'width':1080,'height':1920,'palette':active_palette,'captions':'off','script_gate':'cinematic'}
    backdrop=dict(id='ghost_studio',extent=32.,wind=0.,objects=[],
                  earth_material=dict(color='#63574b',contrast=0.),atmosphere=dict(mist=0.,moon_strength=0.))
    world=World(backdrop)
    out=ep/'build'/'ghost'/'proofs'/character;out.mkdir(exist_ok=True,parents=True)
    digest=[]
    def build(id,az,mode,t,*,close=False,far=False,move=False):
        stage=state_recipe(p,mode,.25 if mode not in ('hidden','full') else 0.,
                    1.25 if mode in ('faint','partial','soft','distant') else 2.05)
        a=dict(id=character,heading=180.,path=[dict(t=0.,at=[0.,7.])],
                acting=[dict(t=0.,act='idle',face='front',expression=stage['expression'])],
                apparition=stage['apparition'])
        if move:
            motion=g['ghost']['motion']
            if motion=='hop':
                a['path']=[dict(t=0.,at=[-.35,7.]),dict(t=.30,at=[-.35,7.]),
                           dict(t=.84,at=[.09,7.],ease='smooth'),dict(t=2.10,at=[.09,7.],ease='hold')]
            elif motion=='drift':
                a['path']=[dict(t=0.,at=[-.40,7.]),dict(t=1.77,at=[.40,7.],ease='smooth'),
                           dict(t=2.10,at=[.40,7.],ease='hold')]
            if motion!='still':a['acting'][0]['act']='haunt'
        anc=ghost.anchors(world,g,a,t,t)
        mx,mz=0.,7.
        eye_y=anc['head'][1] if close else (1.48 if form=='detached_head' else 1.27)
        aim=anc['head'][1] if close else (1.44 if form=='detached_head' else .94)
        d=(1.15 if form=='detached_head' else 1.17) if close else (3.0 if form=='detached_head' else 3.5)
        lens=1.22 if close and form=='detached_head' else .85 if close else .82
        if far:d,lens=max(5.1,g['height']*4.65),.60
        x,z=az
        s=dict(id=id,world=backdrop['id'],duration=2.12,type='reveal',actors=[a],
             camera=[dict(t=0,eye=[mx+x*d,eye_y,mz+z*d],look=[mx,aim,mz],lens=lens,anchor=.475)])
        ghost_stage.check(s,a,g,fps);ghost.verify(s,a,g,world,fps)
        return s

    def encode(r,kind,name,s,t,label,crop=None):
        t=round(t*fps)/fps
        a=s['actors'][0];state=ghost_stage.presentation(a,t,True)
        pic=r.frame(s,t,t,subtitles=False)
        anc=ghost.anchors(world,g,a,t,t)
        c=view(1080,1920,s,t,world,cast,t)
        proportion=abs(c.point(anc['base'])[1]-c.point(anc['crown'])[1])/1920
        if a['apparition'].get('fragment')=='distant' and proportion>.16+1e-7:
            raise ValueError('ghost-proof: distant view must satisfy the production distant-scale cap')
        assert pic.size==(1080,1920)
        digest.append(dict(sheet=kind,cell=name,frame=round(t*fps),time=t,aspect='9:16',
                  state=dict(show=state[0],fragment=state[1],alpha=state[2]),
                  root=list(anc['base']),shape_fraction=proportion,pixels_sha256=sha256(pic.tobytes()).hexdigest()))
        if crop=='portrait':
            xx,yy=c.point(anc['head']);crop=round(xx)-292,round(yy)-263,round(xx)+292,round(yy)+287
        if crop is None:crop=(244,430,828,1510) if form=='detached_head' else (259,375,826,1580)
        return label,pic.crop(crop)

    with Renderer(cfg,cast,{backdrop['id']:backdrop}) as r:
        design=[encode(r,'design',str(i),build('angle_'+str(i),d,'full',.75),.75,n) for i,(n,d) in enumerate(FACING)]
        for i,(n,d) in enumerate(FACING):
            if i==2:break
            design.append(encode(r,'design','detail_'+str(i),build('detail_'+str(i),d,'close',.75,close=True),.75,
                         'Muka · '+n,crop='portrait'))
        if g['ghost']['motion']=='hop':
            stages=(.29,.56,1.05); prove_description='Tumpuan, puncak, mendarat'
        elif g['ghost']['motion']=='drift':
            stages=(.34,.94,1.67);prove_description='Geser ke samping tanpa menapak'
        else:
            stages=(.34,.94,1.67);prove_description='Diam di satu titik'
        moves=[encode(r,'design','motion_'+str(i),build('motion',(-.40,-.9165),'full',t,move=True),t,
                     f'{t:.2f} dtk',crop=(104,426,976,1510)) for i,t in enumerate(stages)]
        timing=[
            ('Tersembunyi','hidden',.73,False,False),('Samar dari jauh','faint',.73,False,p['stage']['hint']=='distant'),
            ('Tampak sebagian','partial',.73,False,False),('Siluet lembut','soft',.73,False,False),
            ('Jauh','distant',.73,False,True),('Tampak utuh','full',.73,False,False),
            ('Dekat / ekspresi','close',.73,True,False),('Mulai menghilang','fade',1.94,False,False),
            ('Tatapan mengancam','threat',.73,True,False)]
        state=[encode(r,'states',mode+str(i),build('state_'+str(i),FACING[0][1],mode,t,close=close,far=far),t,n,
                      crop='portrait' if close else None) for i,(n,mode,t,close,far) in enumerate(timing)]
    f=lambda x:ImageFont.truetype(str(ROOT/'kampung/assets/fonts/OpenSans-Bold.ttf'),x)
    cream='#f6e9d7'; hint='#c8b9a9';bg='#211d24'
    def page(dim,title,sub):
        c=Image.new('RGB',dim,bg);d=ImageDraw.Draw(c)
        d.text((22,15),title,font=f(34),fill=cream);d.text((23,65),sub,font=f(20),fill=hint)
        return c,d
    def panel(c,d,thing,x,y,w,h):
        label,image=thing;image.thumbnail((w,h),Image.Resampling.LANCZOS)
        bg=Image.new('RGB',(w,h),'#302a33');bg.paste(image,((w-image.width)//2,(h-image.height)//2));c.paste(bg,(x,y))
        d.text((x+6,y+h+4),label,font=f(19),fill=cream)
    renderer=cfg.get('renderer','legacy')
    board,d=page((1080,1435),g['name']+' · Bentuk dan Gerak','Render asli '+renderer+' · bukan gambar gagasan')
    for j,a in enumerate(design[:3]):panel(board,d,a,22+j*348,106,337,420)
    for j,a in enumerate(design[3:]):panel(board,d,a,22+j*524,568,510,350)
    d.text((23,966),prove_description,font=f(23),fill=cream)
    for j,a in enumerate(moves):panel(board,d,a,22+j*348,1009,337,368)
    board.save(out/'shape-motion.jpg',quality=94,subsampling=0)
    board,d=page((1080,1580),g['name']+' · Kondisi Penampakan','Sampel uji terpisah; bukan izin menampilkan hantu lebih awal.')
    for j,a in enumerate(state):panel(board,d,a,22+(j%3)*348,106+(j//3)*478,337,430)
    board.save(out/'states.jpg',quality=94,subsampling=0)
    report=dict(actor=character,renderer=renderer,source_hash=source_hash(ep),
                definition_hash=registry.hashes[profile_id],profile=p,provenance=registry.coverage[profile_id],
                proof=digest,files=[dict(name=n,sha256=sha256((out/n).read_bytes()).hexdigest())
                for n in ('shape-motion.jpg','states.jpg')],
                limits='Native still diagnostics only; no auditory, full motion-quality, folklore or editorial approval.')
    write(out/'receipt.json',report)
    return out/'receipt.json'
