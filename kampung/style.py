"""Procedural skies and clean tonal grading. No synthetic raster grain."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageColor

ROOT=Path(__file__).resolve().parents[1]
def json_read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def colour(v): return ImageColor.getrgb(v) if isinstance(v,str) else v
def tint(a,b,t): return tuple(round(x+(y-x)*t) for x,y in zip(colour(a),colour(b)))
def palette(name):
    raw=json_read(ROOT/"configs/palettes.json")[name]
    return {k:colour(v) if isinstance(v,str) and v.startswith('#') else v for k,v in raw.items()}

@lru_cache(maxsize=6)
def vignette_mask(w,h):
    y,x=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    return np.clip(((x*.70)**2+((y-.025)*.88)**2-.15),0,1.2).astype(np.float32)

def sky(w,h,p,horizon,turn):
    v=np.linspace(0,1,h,dtype=np.float32)
    stop=float(np.clip(horizon/h,.28,.63))
    c=np.stack([np.interp(v,[0,stop*.57,stop,1],(a,b,c,c))
        for a,b,c in zip(p['sky_top'],p['sky_mid'],p['sky_horizon'])],axis=1).astype(np.float32)
    xs=np.linspace(-1.,1.,w,dtype=np.float32)[None,:]
    dawn=np.exp(-((xs+.46+turn*.4)**2)*2.5-((v[:,None]-stop+.05)**2)*54)*8
    arr=np.stack([np.broadcast_to(c[:,i:i+1],(h,w))+dawn*(1,.7,.49)[i] for i in range(3)],axis=-1)
    return Image.fromarray(np.clip(arr,0,255).astype("uint8"))

def grade(frame,p):
    w,h=frame.size
    atten=1-vignette_mask(w,h)*p['vignette']
    a=np.asarray(frame,np.float32)*atten[:,:,None]
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
