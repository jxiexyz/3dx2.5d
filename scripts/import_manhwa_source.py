"""Reviewed one-time offline port; no general SVG evaluator."""
import argparse,hashlib,json,re
from pathlib import Path
from xml.etree import ElementTree as E
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('source',type=Path)
ap.add_argument('--out',type=Path,required=True)
args=ap.parse_args()
src=args.source
raw=src.read_bytes()
assert b'<!' not in raw and b'href' not in raw and b'<script' not in raw
root=E.fromstring(raw)
tag=lambda el:el.tag.split('}')[-1]
assert hashlib.sha256(raw).hexdigest()=='86da2f061460a854f0bbd1f62f76b48566b1452677eb604500e2955c1706dbd3'
gr={}
for x in root[0]:
 assert tag(x) in ('linearGradient','radialGradient')
 info={k:float(v) for k,v in x.attrib.items() if k!='id'}
 info['radial']=tag(x)=='radialGradient'
 info['stops']=[[float(t.get('offset',0)),t.get('stop-color'),float(t.get('stop-opacity',1))] for t in x]
 gr[x.get('id')]=info
def paint(v):
 if v in ('none',):return v
 if v.startswith('url(#') and v.endswith(')'):
  k=v[5:-1];assert k in gr
  return k
 assert re.fullmatch(r'#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?',v)
 return v
def shape(e,flip=False):
 a=e.attrib
 out=dict(f=paint(a['fill']),s=paint(a['stroke']),w=float(a.get('stroke-width',1.65)))
 if tag(e)=='ellipse':
  out['o']=[float(a[k]) for k in ('cx','cy','rx','ry')]
  if flip:out['o'][0]=240.-out['o'][0]
 else:
  assert tag(e)=='path'
  letters=re.findall(r'[MLQCZ]|[-+]?(?:\d*\.\d+|\d+)',a['d'])
  assert ''.join(letters)==re.sub(r'[\s,]+','',a['d'])
  it=iter(letters);out['p']=[]
  for l in it:
   v=[float(next(it)) for _ in range({'M':2,'L':2,'Q':4,'C':6,'Z':0}[l])]
   if flip:v[::2]=[240.-x for x in v[::2]]
   out['p'].append([l,*v])
 return out
views={}
for i,g in enumerate(a for a in root if any(k.get('data-part')=='legs' for k in a)):
 actor=('rana','ika')[i//3];view=('front','side','rear')[i%3]
 o=views.setdefault(actor,{})[view]=[]
 for layer in g:
  section=layer.get('data-part')
  for j,item in enumerate(layer):
   if section in ('hair_back','head_and_front_hair'):
    kind='backhair' if section=='hair_back' else 'face'
   elif section=='legs':
    if view=='side':kind=('leg1','leg0','leg0','leg0','shoe1','shoe0','shoe0')[j]
    else:kind='trousers' if j<=5 else 'shoe0' if j<8 else 'shoe1'
   else:
    if view=='side':kind=('neck','neck','torso','torso','torso','sleeve0','sleeve0',
       'arm0','arm0','arm0','torso')[j]
    else:kind='neck' if j<2 else 'arm0' if j<5 else 'arm1' if j==5 else 'torso'
   if tag(item)=='g':
    assert item.get('transform')=='translate(240 0) scale(-1 1)'
    o.extend([kind,shape(q,True)] for q in item)
   else:
    o.append([kind,shape(item)])
# Record counts double as an explicit preservation ledger for the supplied lower-body art.
assert sum(k.startswith(('leg','shoe','trousers')) for a in views.values() for v in a.values() for k,_ in v)==54
args.out.write_text(
 json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),grad=gr,views=views),separators=(',',':'))+'\n')
print('authored paths:',sum(len(v) for a in views.values() for v in a.values()),'lower:',54)
