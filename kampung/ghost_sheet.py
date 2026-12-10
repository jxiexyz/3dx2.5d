"""Turnaround and face studies from the same apparition art used in final video."""
import hashlib
from PIL import Image,ImageDraw,ImageFont

VIEWS=(('Depan',[0.,-1.]),('Kanan',[-1.,0.]),('Belakang',[0.,1.]),('Kiri',[1.,0.]))


def frame(art, palette, view, close=None, duration=1.0):
    from .render import Renderer
    scene=dict(id='ruang_rehearsal',extent=21,wind=0,objects=[],
               atmosphere=dict(moon_strength=0.,mist=0.))
    _,delta=view; x,z=delta
    # Lock all metric cameras across the cast; do not rescale silhouettes by design.
    eye_height=1.66 if close else 1.25
    aim_height=1.57 if close else 1.02
    rad=1.03 if close else 3.23
    actor=dict(id=art['id'],heading=180.,path=[dict(t=0,at=[0.,5.25])],
               acting=[dict(t=0.,act='idle',face='front',expression=close or 'still')])
    shot=dict(id='studio',world=scene['id'],duration=2,type='reveal',
              actors=[actor],camera=[dict(t=0,eye=[x*rad,eye_height,5.25+z*rad],
                                    look=[0.,aim_height,5.25],lens=.66,anchor=.49)])
    project=dict(width=432,height=768,fps=30,palette=palette,captions='off')
    return Renderer(project,{art['id']:art},{scene['id']:scene}).frame(shot,duration,duration)


def build_sheet(ep,actor,pal,folder=None):
    from .model import write
    out=folder or ep/'build'/'design';out.mkdir(parents=True,exist_ok=True)
    canvas=Image.new('RGB',(1260,900),'#201e25'); pen=ImageDraw.Draw(canvas)
    font=lambda n:ImageFont.load_default(size=n)
    main='#eedcc7'; smaller='#bbb4ac'
    labels={'Depan':'Front','Kanan':'Right','Belakang':'Rear','Kiri':'Left',
            'Diam':'Still','Pilu':'Sorrow','Mengancam':'Menace','Terkunci':'Hushed'}
    pen.text((32,20),actor['name']+' · apparition design',font=font(36),fill=main)
    pen.text((35,72),f"{pal}  ·  {actor['height']:.2f} m  ·  {actor['ghost']['form']}  ·  {actor['ghost']['motion']}",font=font(20),fill=smaller)
    sections=[]
    for index, view in enumerate(VIEWS):
        img=frame(actor,pal,view)
        crop=img.crop((78,103,355,653))
        crop.thumbnail((238,348),Image.Resampling.LANCZOS)
        x=35+index*307; y=116
        canvas.paste(crop,(x+(238-crop.width)//2,y))
        pen.text((x+14,y+359),labels[view[0]],font=font(22),fill=main)
        sections.append(dict(view=view[0],look='full',hash=hashlib.sha256(img.tobytes()).hexdigest()))
    for index,(name,expr) in enumerate((('Diam','still'),('Pilu','sorrow'),('Mengancam','menace'),('Terkunci','hushed'))):
        img=frame(actor,pal,VIEWS[0],expr)
        crop=img.crop((91,199,341,499));crop.thumbnail((238,286),Image.Resampling.LANCZOS)
        x=35+index*307;y=546
        canvas.paste(crop,(x+(238-crop.width)//2,y))
        pen.text((x+12,y+297),labels[name],font=font(20),fill=main)
        sections.append(dict(view='Depan',look=expr,hash=hashlib.sha256(img.tobytes()).hexdigest()))
    path=out/(actor['id']+'.jpg');canvas.save(path,quality=94,subsampling=0)
    write(out/(actor['id']+'.json'),dict(actor=actor['id'],palette=pal,height_m=actor['height'],
          fixed_camera=True,coverage=sections,path=str(path.relative_to(ep))))
    return path
