"""Compile human-authored character blueprints into ordinary reusable cast rows."""
import hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from .style import ROOT,json_read
from .model import ids,private_file,validate,write
from .composition import check_overlays
from .design_review import build,render_cell,views

def compile_blueprints(doc):
    validate('npc',doc)
    library=json_read(ROOT/'configs'/'npc-presets.json')
    people=ids(doc['people'],'NPC blueprint')
    cast=[];notes=[]
    for ident,b in people.items():
        name=b['name'].strip();purpose=b['role'].strip()
        if not name or len(purpose)<5:
            raise ValueError(f'{ident}: name the person and state their role in the scene')
        stage=library['stages'][b['stage']]
        height=b.get('height',stage['height'])
        if not stage['range'][0]<=height<=stage['range'][1]:
            lo,hi=stage['range']
            raise ValueError(f'{ident}: choose {lo:.2f}–{hi:.2f} metres for this illustrated rig stage')
        outfit=library['outfits'][b['outfit']]
        art=dict(id=ident,name=name,rig='illustrated',height=height,
                 build=b.get('build_value',library['builds'][b['build']]),
                 portrait_age=stage['portrait_age'],hair=b['hair'],face_shape=b['face_shape'],
                 skin=library['complexions'][b['complexion']],hair_color=library['hair_colors'][b['hair_tint']],
                 blink_offset=int.from_bytes(hashlib.sha256(ident.encode()).digest()[:2],'little')%141,
                 **outfit)
        for key in ('garment','pattern','brow_shape','wardrobe'):
            if key in b:art[key]=b[key]
        art.update(b.get('colors',{}))
        cast.append(art)
        notes.append(dict(id=ident,role=purpose,stage=b['stage'],outfit=b['outfit'],height_m=height))
    validate('cast',cast)
    check_overlays(cast)
    return cast,notes

def _roster(out,cast,notes,pal):
    # Equal camera/lens and crop across characters, never auto-resized per height.
    w=806; rows=232
    img=Image.new('RGB',(w,101+len(cast)*rows),'#1e2325');d=ImageDraw.Draw(img)
    font=lambda size:ImageFont.load_default(size=size)
    d.text((19,14),'Episode cast · height in meters',font=font(29),fill='#f6e7ce')
    d.text((20,58),pal+' · fixed camera and crop for every character',font=font(14),fill='#cbd2c8')
    for j,(actor,note) in enumerate(zip(cast,notes)):
        y=100+j*rows
        d.text((22,y+4),f"{actor['name']} · {actor['height']:.2f} m",font=font(18),fill='#f6e7ce')
        d.text((22,y+29),note['stage']+' · '+note['outfit'],font=font(13),fill='#cbd2c8')
        for i,row in enumerate(views()):
            tile=render_cell(actor,row,pal,(270,480))
            crop=tile.crop((68,81,202,399)).resize((81,192),Image.Resampling.LANCZOS)
            x=220+i*136
            img.paste(crop,(x,y+2))
            d.text((x,y+200),row[0],font=font(14),fill='#f6e7ce')
    path=out/'roster.jpg';img.save(path,quality=94,subsampling=0)
    return path

def create(ep,blueprint,pal=None,apply=False):
    doc=json_read(private_file(ep,blueprint))
    cast,notes=compile_blueprints(doc)
    project=json_read(private_file(ep,'project.json'));validate('project',project)
    pal=pal or project['palette']
    if pal not in json_read(ROOT/'configs'/'palettes.json'):raise ValueError(f'unknown palette: {pal}')
    target=private_file(ep,'cast.json')
    original=json_read(target)
    if apply:
        validate('cast',original)
        found=set(ids(original,'cast'))&{b['id'] for b in cast}
        if found:raise ValueError('NPC never replaces existing cast IDs: '+', '.join(sorted(found)))
        validate('cast',original+cast)
    out=ep/'build'/'npc';out.mkdir(exist_ok=True,parents=True)
    # Do not overwrite previously approved cast just to produce a sheet.
    write(out/'cast-fragment.json',cast)
    sheet=_roster(out,cast,notes,pal)
    paths=[str(build(ep,a,pal,folder=out/'turnarounds').relative_to(ep)) for a in cast]
    if apply:
        write(target,original+cast)
    write(out/'receipt.json',dict(people=notes,apply=apply,roster=str(sheet.relative_to(ep)),turnarounds=paths))
    return sheet
