"""Offline import of the owner-supplied V8 drawings, never executed as Python.

Only the audited asset's literal assignments, geometry, and SVG painting order
are read. No paths, images, font or stylesheet references enter runtime.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

PYTHON_SHA256 = '17230ebb059edf954e55df86d11b997af8f431ad3f813e420742cd6d86a2820e'
SVG_SHA256 = '8154677afc35011bc0aa6648bb158ba878df391250d759baf48c0ef694781427'
VIEWS = tuple(f'{who}_{view}' for who in ('rana','ika') for view in ('front','side','back','detail'))
PAINT = re.compile(r'#[a-fA-F0-9]{6}\Z')
GEOMETRY = re.compile(r'[MLQCZmlqcz\d.\s,\-+]+\Z')
ROOT = Path(__file__).resolve().parent.parent
NS = '{http://www.w3.org/2000/svg}'
MAX_BYTES = 2400000


def payload(path, signature):
    if path.stat().st_size>MAX_BYTES:
        raise ValueError('V8 source exceeds the audited input limit')
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=signature:
        raise ValueError('asset digest does not match the exact audited V8 attachment')
    return raw.decode('utf-8')


def literals(text):
    wants = {'ASSETS','COLOR_REGIONS','PALETTES','INK','PAPER'}
    # AST materializes only a fixed set of data assignments. Calls, imports,
    # module body and the CLI in the attachment are never evaluated.
    table={}
    for n in ast.parse(text).body:
        if not isinstance(n,ast.Assign) or len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):
            continue
        key=n.targets[0].id
        if key in wants:table[key]=ast.literal_eval(n.value)
    if set(table)!=wants or tuple(table['ASSETS'])!=VIEWS:
        raise ValueError('unexpected V8 literal inventory')
    return table


def import_document(python, svg):
    data=literals(payload(python,PYTHON_SHA256))
    text=payload(svg,SVG_SHA256)
    if re.search(r'<!|\bhref\b|<script|<style',text,flags=re.I):
        raise ValueError('V8 art cannot contain references, entities or executable markup')
    root=ET.fromstring(text)
    approved={'svg','rect','text','ellipse','g','defs','linearGradient','stop','path'}
    if any(not n.tag.startswith(NS) or n.tag[len(NS):] not in approved for n in root.iter()):
        raise ValueError('unsupported SVG node')
    groups={n.get('id'):n for n in root.iter(NS+'g') if n.get('id') in VIEWS}
    out={}
    for key,spec in data['ASSETS'].items():
        svg=groups[key];defs={};parts=[]
        originals={'gray':spec['gray'],'ink':spec['ink']}
        if 'detail' not in key:originals['paper']=spec['paper']
        for kind,shapes in data['COLOR_REGIONS'][key].items():originals[kind+'-color']=shapes
        for tag,row in spec['features'].items():
            for role,paths in row.items():originals[tag+'-'+role]=paths
        def parse(n,opacity=1.):
            ident=n.get('id','')
            kind=n.tag[len(NS):]
            if kind in ('g','defs'):
                if set(n.attrib)-{'id','opacity'}:
                    raise ValueError('unexpected transform in a character source view')
                for child in n:parse(child,opacity*float(n.get('opacity','1')))
            elif kind=='linearGradient':
                if set(n.attrib)!={'id','x1','y1','x2','y2'} or not ident.startswith(key+'-'):
                    raise ValueError('unexpected internal gradient')
                role=ident.removeprefix(key+'-').removesuffix('-gradient')
                expected=data['PALETTES'][key.split('_')[0]]
                vals=[stop.get('stop-color') for stop in n]
                if vals==[expected[role+'_light'],expected[role+'_shadow']]:
                    defs[role]=[float(n.get(k)) for k in ('x1','y1','x2','y2')]+vals
                else:raise ValueError('Python/SVG palette mismatch')
            elif kind=='path':
                if set(n.attrib)-{'id','d','fill','fill-rule'} or not ident.startswith(key+'-'):
                    raise ValueError('unexpected vector paint attributes')
                role=ident.removeprefix(key+'-')
                paint=n.get('fill')
                if not (PAINT.fullmatch(paint) or paint in [f'url(#{key}-{k}-gradient)' for k in defs]):
                    raise ValueError('invalid local color reference')
                path=n.get('d')
                if not GEOMETRY.fullmatch(path):
                    raise ValueError('unsupported or non-vector path data')
                if role!='sclera' and path!=' '.join(originals.pop(role)):
                    raise ValueError(f'Python/SVG contour mismatch: {key}/{role}')
                if paint.startswith('url'):paint=paint.removeprefix(f'url(#{key}-').removesuffix('-gradient)')
                parts.append([role,paint,round(opacity,3),path])
            else:raise ValueError('unexpected element inside a character drawing')
        parse(svg)
        if originals:raise ValueError(f'no SVG data for {key}/{list(originals)}')
        out[key]=dict(width=spec['width'],height=spec['height'],paints=parts,gradients=defs)
        if key.endswith('_detail'):
            # Original Python-only silhouette matte. The SVG artwork is on
            # a white plate; keep the Python geometry, not that raster.
            paper=' '.join(spec['paper'])
            if not GEOMETRY.fullmatch(paper):raise ValueError('invalid original portrait matte')
            out[key]['paper_matte']=paper
    return dict(format=1,svg_sha256=SVG_SHA256,python_sha256=PYTHON_SHA256,views=out)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('python',type=Path)
    cli.add_argument('svg',type=Path)
    cli.add_argument('--out',type=Path,default=ROOT/'kampung'/'character_assets'/'manhwa_v8.json')
    a=cli.parse_args()
    data=import_document(a.python,a.svg)
    a.out.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=True)+'\n',encoding='utf-8')
    print(len(data['views']),'exact original vector drawings; no external references.')
