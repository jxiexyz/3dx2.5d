"""Offline importer for the reviewed owner-supplied SIMPLE v2 drawing.

This is not a general Python or SVG loader. Verify the known bytes before
compiling just the reviewed geometry declarations (no input imports/main).
The production renderer opens only the exported inert, bounded path data.
"""
import argparse
import ast
import hashlib
import json
import math
from itertools import count
from pathlib import Path
import re
from xml.etree import ElementTree as ET

SHA = '644c541994326b6296bdd58bd0ffc37a5424b598585e7892f194bd454d58f74c'
FUNCTIONS = set('''_ctrl spline sym mx rot_rect eye face_front neck plaster arm_front
strap legs_front feet_front sarung_band cowlick jepit shift_part front side back detail'''.split())
CONSTANTS = {'INK', 'INK_RISO', 'WHITE', 'ACCENT', 'ACCENT_DK', 'PLASTER', 'PAL', 'LW', 'MISREG'}
PAINT = re.compile(r'#[0-9A-Fa-f]{6}|none')
PATH = re.compile(r'[MLCAZ0-9.\s-]+')
SHIFT = re.compile(r'translate\(([\d.]+) ([\d.]+)\)')


def drawings(src):
    if hashlib.sha256(src).hexdigest() != SHA:
        raise ValueError('Only the reviewed KitKampung Simple v2 reference is supported')
    scope = {
        '__name__': 'reviewed_riso_geometry',
        '__builtins__': {'__build_class__': __build_class__, 'abs': abs, 'len': len, 'range': range,
                         'reversed': reversed, 'bool': bool, 'list': list},
        'math': math,
    }
    parsed = ast.parse(src)
    allowed = []
    for node in parsed.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in CONSTANTS:
            allowed.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS:
            allowed.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == 'Pen':
            allowed.append(node)
    for node in ast.walk(ast.Module(body=allowed, type_ignores=[])):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise ValueError('Only audited geometry declarations are permitted')
        if isinstance(node, ast.Attribute) and node.attr.startswith('__'):
            raise ValueError('Introspection is not permitted')
    scope['_uid'] = count()
    scope['dict'] = dict
    exec(compile(ast.Module(body=allowed, type_ignores=[]), '<reviewed riso geometry>', 'exec'), scope)
    return {f'{actor}_{angle}': scope[angle](actor, actor == 'ika')
            for actor in ('rana', 'ika') for angle in ('front', 'side', 'back', 'detail')}


def clean_svg(body):
    groups = []
    root = ET.fromstring('<root>'+body+'</root>')
    if len(root) not in range(7, 13):
        raise ValueError('unexpected group count')
    for group in root:
        if (group.tag != 'g' or set(group.attrib) != {'id'} or
                not re.fullmatch(r'[a-z][a-z-]+', group.attrib['id'])):
            raise ValueError('unknown Riso group')
        paths = []
        for e in group:
            ok = {'d','fill','stroke','stroke-width','stroke-linejoin','stroke-linecap','transform'}
            a = e.attrib
            if e.tag != 'path' or not set(a) <= ok or len(e):
                raise ValueError('bad Riso path')
            if not PATH.fullmatch(a['d']) or not PAINT.fullmatch(a['fill']) or not PAINT.fullmatch(a.get('stroke','none')):
                raise ValueError('bad path/paint')
            off = SHIFT.fullmatch(a.get('transform','translate(0 0)'))
            if not off or max(map(float,off.groups())) > 4:
                raise ValueError('bad offset')
            width = float(a.get('stroke-width','0'))
            if not 0 <= width <= 6:
                raise ValueError('bad line weight')
            paths.append([a['d'], a['fill'], a.get('stroke','none'),width,*map(float, off.groups())])
        groups.append([group.attrib['id'], paths])
    return groups


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('ledger', type=Path)
    ap.add_argument('--reference-dir', type=Path,
                    help='Optionally export per-view, source-exact clean SVG drawings for QA')
    args = ap.parse_args()
    base = drawings(args.source.read_bytes())
    payload = dict(source_sha256=SHA, views={k:clean_svg(v) for k,v in base.items()})
    args.ledger.write_text(json.dumps(payload,separators=(',',':'))+'\n',encoding='utf-8')
    if args.reference_dir:
        args.reference_dir.mkdir(parents=True, exist_ok=True)
        for name, item in base.items():
            s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="566" viewBox="0 -12 200 566">'
                 + item + '</svg>')
            (args.reference_dir/(name+'.svg')).write_text(s,encoding='utf-8')


if __name__ == '__main__':
    main()
