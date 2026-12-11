"""Make a reproducible character turn/pose sheet from the final scene renderer."""
import hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from .style import ROOT,json_read
from .model import write
from .render import Renderer
from .actor import VIEWS
from .character_v2 import enabled
from .character_v3 import enabled as styled_manhwa
from .manhwa_source import enabled as source_manhwa
from .manhwa_v8 import enabled as v8_manhwa
from .kampung_riso import enabled as riso

def manhwa(actor):return styled_manhwa(actor) or source_manhwa(actor) or v8_manhwa(actor) or riso(actor)

def key(t,at):
    return dict(t=t,at=at,ease='smooth')
def views():
    return [(v,face,'idle',1.0) for v,face in
            [('Depan','front'),('Kanan','right'),('Belakang','rear'),('Kiri','left')]]
POSES=[('Langkah','right','walk',1.05),('Menunjuk','right','point',1.1),
       ('Duduk','left','seated',1.0),('Rebah','right','sleep',1.0)]
P=dict(width=270,height=480,palette='rimba_day',captions='off')
def rehearsal(name,face,action,t,actor):
    # The real scene uses the same metric model and exact material paths.
    W=dict(id='studio_karakter',extent=31,wind=.0,objects=[],atmosphere=dict(moon_strength=0.,mist=.0))
    keys=[key(0,[0.,3.75])]
    event=dict(t=0.,act=action,face=face)
    if action=='walk':keys=[key(0,[-.55,3.75]),key(2.8,[.55,3.75])]
    if action=='seated':
        W['objects']=[dict(id='bangku',kind='bench',at=[0.,3.9],dimensions=[1.38,.46,.42],yaw=18.)]
        from .world import World
        from .poses import Support
        a=Support.create(W['objects'][0],World(W))
        keys=[key(0,list(a.contact_mark))];event['target']='bangku'
    if action=='sleep':
        W['objects']=[dict(id='dipan',kind='bed',at=[0.,4.03],dimensions=[2.28,.87,.41],yaw=0.)]
        from .world import World
        from .poses import Support
        a=Support.create(W['objects'][0],World(W))
        keys=[key(0,list(a.contact_mark))];event['target']='dipan'
    eye,look,lens=([0.,1.47,.50],[0.,.67,3.83],.64) if action=='sleep' else ([0.,1.24,.56],[0.,.81,3.69],.69)
    cam=[dict(t=0,eye=eye,look=look,lens=lens,anchor=.46)]
    shot=dict(id=name,world=W['id'],duration=2.8,camera=cam,
                actors=[dict(id=actor['id'],path=keys,acting=[event],contact='terrain')],type='medium')
    return W,shot

def render_cell(actor,row,palette,size=(270,480)):
    name,face,action,t,*angle=row
    W,s=rehearsal(name,face,action,t,actor)
    if angle:
        a=s['actors'][0]
        a.update(heading=180.-angle[0],contact='terrain')

    cfg=dict(P,palette=palette)
    r=Renderer(cfg,{actor['id']:actor},{W['id']:W})
    return r.frame(s,t,t,size)

def build(ep,actor,palette,compare=False,folder=None):
    out=folder or ep/'build'/'design';out.mkdir(parents=True,exist_ok=True)
    codes=[actor]
    if compare and manhwa(actor):
        previous={**actor['illustration'],'version':'organic_v2'}
        previous.pop('model',None);previous.pop('hair_motion',None);previous.pop('palette',None)
        codes=[dict(actor,illustration=previous),actor]
    elif compare and enabled(actor):codes=[{k:v for k,v in actor.items() if k!='illustration'},actor]
    elif compare:codes=[dict(actor,rig='legacy',pattern='plain' if actor.get('pattern')=='weave' else actor.get('pattern','plain'),
                           hair={'scarf':'long','short_part':'crop','short_wave':'crop'}.get(actor.get('hair'),actor.get('hair','crop'))),actor]
    rows=views()+POSES
    if enabled(actor) or manhwa(actor):
        qf,qr=(48.,136.) if manhwa(actor) else (45.,135.)
        turns=[('Front','front',0.),('Front 3/4','front',qf),('Profile','right',90.),
               ('Rear 3/4','rear',qr),('Rear','rear',180.)]
        rows=[(name,hint,'idle',1.,deg) for name,hint,deg in turns]+POSES
    blocks=(len(rows)+3)//4
    w=1257;rh=450;n=len(codes)*blocks
    sheet=Image.new('RGB',(w,118+n*rh),'#201c25');pen=ImageDraw.Draw(sheet)
    # Built-in font keeps the default design command independent of system fonts.
    font=lambda size:ImageFont.load_default(size=size)
    labels={'Depan':'Front','Kanan':'Right','Belakang':'Rear','Kiri':'Left','Langkah':'Walk',
            'Menunjuk':'Point','Duduk':'Seated','Rebah':'Reclined'}
    pen.text((27,14),actor['name']+' · character sheet',font=font(40),fill='#ffe8cf')
    pen.text((29,67),'Fixed inspection crop per pose · same renderer, set, camera, and actor height for each comparison',font=font(22),fill='#d5b8a3')
    cells=[]
    for block,g in enumerate(codes):
        for i,row in enumerate(rows):
            action=row[2];x=27+(i%4)*311;y=118+(block*blocks+i//4)*rh
            img=render_cell(g,row,palette,(405,720))
            # Inspection crops are locked per action, never fitted to a rig's own silhouette.
            # Use a full-width inset when the body is horizontal; shoes remain in view otherwise.
            region=(5,265,402,602) if action=='sleep' else (63,138,358,621) if action=='seated' else (71,123,333,594)
            crop=img.crop(region)
            crop.thumbnail((239,348),Image.Resampling.LANCZOS)
            img=Image.new('RGB',(239,348),'#272631')
            img.paste(crop,((239-crop.width)//2,(348-crop.height)//2))
            sheet.paste(img,(x,y))
            pen.rectangle((x,y,x+img.width,y+img.height),outline='#746278',width=1)
            pen.text((x,y+361),labels.get(row[0],row[0]),font=font(22),fill='#ffe8cf')
            pen.text((x,y+392),g.get('illustration',{}).get('version',g.get('rig','legacy'))+' · '+row[1]+' · '+action,font=font(15),fill='#d5b8a3')
            cells.append(dict(rig=g.get('rig','legacy'),face=row[1],action=action,time=row[3],yaw_degrees=row[4] if len(row)==5 else None,
                                  proof_sha256=hashlib.sha256(img.tobytes()).hexdigest()))
    name=actor['id'];p=out/(name+'.jpg')
    sheet.save(p,quality=93,subsampling=0)
    write(out/(name+'.json'),dict(actor=name,height_m=actor['height'],palette=palette,
                                    reference_scale='fixed per action',coverage=cells,path=str(p.relative_to(ep))))
    return p
