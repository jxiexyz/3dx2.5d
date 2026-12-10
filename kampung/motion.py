"""Time tracks. Continuous paths are authored in metres and sampled by frame."""
import math

def clamp(x, lo=0., hi=1.):
    return max(lo,min(hi,x))

def mix(a,b,t):
    return a+(b-a)*t

def ease(t, name):
    t=clamp(t)
    if name=="hold": return float(t>=1)
    if name=="smooth": return t*t*(3-2*t)
    return t

def sample(keys, t, field, default=None):
    if not keys: return default
    if t<=keys[0]['t']: return keys[0].get(field,default)
    for a,b in zip(keys,keys[1:]):
        if t<=b['t']:
            u=ease((t-a['t'])/(b['t']-a['t']),b.get('ease','linear'))
            x,y=a.get(field,default),b.get(field,default)
            if isinstance(x,list):return [mix(m,n,u) for m,n in zip(x,y)]
            if isinstance(x,(int,float)):return mix(x,y,u)
            return y if u>=1 else x
    return keys[-1].get(field,default)

def distance(keys, t):
    """Monotone path distance; no reversed foot-cycle after direction changes."""
    d=0.
    for a,b in zip(keys,keys[1:]):
        if t<=a['t']:break
        pa=sample((a,b),min(t,b['t']),"at")
        d+=math.dist(pa,a['at'])
    return d

def action_at(actor,t):
    acts=actor.get('acting',[])
    matches=[a for a in acts if a['t']<=t]
    a=matches[-1] if matches else {'act':'idle','face':'front','t':0.}
    return a

def soft_event(t, after, length):
    u=clamp((t-after)/max(length,.001))
    return min(ease(u*3,'smooth'),ease((1-u)*3,'smooth'))
