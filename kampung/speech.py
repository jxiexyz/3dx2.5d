"""Local speech performance. Authored visemes supply articulation; imported PCM only gates silence."""
from bisect import bisect_right
from dataclasses import dataclass
import json
import math
import subprocess
import numpy as np
from .motion import clamp,ease

# Aperture, relative lip width, pucker, upper teeth visibility. 'Rest' and deliberate
# labial contact are distinct, but neither is an open-mouthed pose.
SHAPES={
    'rest':(0.,1.,0.,0.), 'closed':(0.,.87,.20,0.), 'small':(.31,.95,.02,0.),
    'open':(.91,1.10,.05,.15), 'wide':(.44,1.38,0.,.33),
    'round':(.72,.69,.86,0.), 'teeth':(.27,1.09,.02,.70)
}
REST=SHAPES['rest']
HOP=.01
RATE=8000

def optional(ep):
    from .model import private_file,validate
    p=ep/'dialogue.json'
    if not p.exists() and not p.is_symlink():return None
    path=private_file(ep,'dialogue.json')
    raw=json.loads(path.read_text(encoding='utf-8'),
                   parse_constant=lambda const: (_ for _ in ()).throw(ValueError(f'dialogue: disallowed {const}')))
    validate('dialogue',raw)
    return raw

def offsets(treat,fps):
    frame=0; starts={}
    for s in treat['shots']:
        starts[s['id']]=frame/fps
        frame+=round(s['duration']*fps)
    return starts,frame/fps

def verify(raw,project,cast,treat):
    if raw is None:return
    from .model import ids
    starts,length=offsets(treat,project['fps'])
    clips=treat.get('audio',[]); shots=ids(treat['shots'],'shots')
    lines=ids(raw['lines'],'dialogue')
    groups={}
    for x in lines.values():
        ident=x['id'];s=shots.get(x['shot'])
        if not s or s['type']=='black':raise ValueError(f'{ident}: dialogue needs a known, visible shot')
        who=x['speaker']; actor=next((a for a in s['actors'] if a['id']==who),None)
        if who not in cast:raise ValueError(f'{ident}: unknown dialogue speaker {who}')
        if x.get('visibility')!='offscreen' and (not actor or cast[who].get('rig')!='illustrated' or s.get('pov',{}).get('observer')==who):
            raise ValueError(f'{ident}: on-camera dialogue needs an illustrated speaker staged in this shot')
        if not x['text'].strip():raise ValueError(f'{ident}: keep spoken words (not blank text)')
        dur=round(s['duration']*project['fps'])/project['fps']
        start,end=x['start'],x['end']
        if not 0<=start<end<=dur+1e-6 or end-start<.098:
            raise ValueError(f'{ident}: line timing must fit the exported shot and last at least 0.10 s')
        marks=x['visemes']
        if marks:
            if marks[0]['t']!=0. or marks[-1]['t']>=end-start-.003 or any(
               b['t']-a['t']<.032-1e-8 for a,b in zip(marks,marks[1:])):
                raise ValueError(f'{ident}: visemes must start at 0, rise by at least 32 ms, and end inside the line')
            if not any(k['shape'] not in ('rest','closed') for k in marks):
                raise ValueError(f'{ident}: no visible viseme poses in on-camera line')
        if x['source']=='external_vo':
            i=x['audio_cue']
            if i>=len(clips) or clips[i]['role']!='vo':
                raise ValueError(f'{ident}: audio_cue must index a real treatment audio row with role vo')
            clip=clips[i];a=starts[s['id']]+start;b=starts[s['id']]+end
            earliest=clip['start'];latest=earliest+clip.get('duration',length-earliest)
            if a<earliest-1e-6 or b>latest+1e-6:
                raise ValueError(f'{ident}: line lies outside its external VO timeline (check shot offset and audio trim/start)')
        members=groups.setdefault(s['id'],[])
        for prev in members:
            if start>=prev['end']-1e-8 or end<=prev['start']+1e-8:continue
            if who==prev['speaker'] or not(x.get('allow_crosstalk') and prev.get('allow_crosstalk')):
                raise ValueError(f'{ident}: overlapping dialogue needs separate speakers with allow_crosstalk on both lines')
            if (x['source']==prev['source']=='external_vo' and x['audio_cue']==prev['audio_cue']):
                raise ValueError(f'{ident}: overlapping speakers need two isolated external VO cues, not one mixed track')
        members.append(x)

def _pcm(ep,clip,limit):
    from .model import private_file
    path=private_file(ep,clip['file'])
    # Only material needed by reviewed cues; no network, TTS, model, or transcription.
    cmd=['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file,pipe','-ss',str(clip.get('trim',0.)),
         '-i',str(path),'-t',f'{limit+.050:.6f}','-map','0:a:0','-vn','-af',
         'aresample=8000','-ac','1','-ar',str(RATE),'-c:a','pcm_f32le','-f','f32le','pipe:1']
    try:
        res=subprocess.run(cmd,check=True,capture_output=True,timeout=90)
    except FileNotFoundError as exc:raise ValueError('install FFmpeg to check externally recorded VO') from exc
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
        raise ValueError(f"{clip['file']}: failed to read local VO audio") from exc
    a=np.frombuffer(res.stdout,dtype='<f4')
    if len(a)/RATE<limit-.028:
        raise ValueError(f"{clip['file']}: actual external VO is shorter than the dialogue references after audio trim")
    n=int(.010*RATE)
    energy=np.pad(np.square(np.nan_to_num(a,nan=0.,posinf=0.,neginf=0.)),
                  (n,n*2))
    sums=np.concatenate(([0.],np.cumsum(energy,dtype=np.float64)))
    centers=np.arange(0,len(a)+2*n,n)
    lo=np.maximum(0,centers-n//2);hi=np.minimum(len(sums)-1,lo+3*n)
    rms=np.sqrt(np.maximum(1e-14,(sums[hi]-sums[lo])/max(1,3*n)))
    return 20*np.log10(rms)

@dataclass
class Cue:
    data:dict
    audio_offset:float
    levels:object

    def __post_init__(self):
        self.times=tuple(p['t'] for p in self.data['visemes'])

    def gain(self,shot_t):
        if self.levels is None:return 1.
        u=(self.audio_offset+shot_t)/HOP
        i=min(len(self.levels)-1,max(0,math.floor(u)))
        db=self.levels[i]+(self.levels[min(i+1,len(self.levels)-1)]-self.levels[i])*max(0.,min(1.,u-i))
        low=self.data.get('silence_db',-46.)
        return ease(clamp((db-low)/10.),'smooth')

    def value(self,t):
        x=self.data
        if not self.times or not x['start']<=t<x['end']:return REST
        dt=t-x['start'];j=bisect_right(self.times,dt)-1
        a=x['visemes'][max(0,j)]
        b=x['visemes'][j+1] if j+1<len(self.times) else None
        def scaled(key):
            a,w,p,j=SHAPES[key['shape']]
            return (min(1.,a*key.get('strength',1.)),w,p,j)
        cur=scaled(a)
        stop=b['t'] if b else x['end']-x['start']
        nxt=scaled(b) if b else REST
        span=min(.061,max(.026,(stop-a['t'])*.44))
        q=ease(clamp((dt-stop+span)/span),'smooth')
        blend=ease(clamp(dt/.034),'smooth')*self.gain(t)
        return tuple(rest+(old+(after-old)*q-rest)*blend for rest,old,after in zip(REST,cur,nxt))

class Track:
    def __init__(self,cues):
        self.shots={}
        for cue in cues:
            x=cue.data
            self.shots.setdefault(x['shot'],{}).setdefault(x['speaker'],[]).append(cue)

    def sample(self,shot,actor,t):
        # Outside opt-in shots use the original facial acting exactly.
        if shot not in self.shots:return None
        for cue in self.shots[shot].get(actor,()):
            if cue.data['start']<=t<cue.data['end']:return cue.value(t)
        return REST

    def checks(self,project,cast,worlds,treat):
        from .zoom import view as shot_view
        from .character_art import joints
        from .world import World
        shots={s['id']:s for s in treat['shots']}; checks=[]; reports=[]; wcache={}
        starts,_=offsets(treat,project['fps'])
        for shot,actors in self.shots.items():
            s=shots[shot];wid=s['world']
            if wid not in wcache:wcache[wid]=World(worlds[wid])
            w=wcache[wid]
            for who,cues in actors.items():
                actor=next((a for a in s['actors'] if a['id']==who),None)
                for cue in cues:
                    x=cue.data;off=x.get('visibility')=='offscreen'; count=0;drawn=0;quiet=0
                    for j in range(13):
                        t=x['start']+(x['end']-x['start'])*(j+.5)/13
                        g=cue.gain(t)
                        if g<.11:quiet+=1
                        if off:continue
                        c=shot_view(1080,1920,s,t,w,cast,starts[shot]+t)
                        m,_,_=joints(w,cast[who],actor,t,c)
                        pt=c.point(m['head']);pp=c.pixels(m['hip'])
                        if pt and .015*c.width<pt[0]<.985*c.width and .025*c.height<pt[1]<.97*c.height:
                            count+=1
                            if m['head_view']!='rear' and not m['closed'] and pp and pp*m['height']>=94:drawn+=1
                    def add(code,msg):checks.append(dict(shot=shot,code=code,message=f"{x['id']}: {msg}"))
                    if not off and drawn<5:
                        add('SPEECH_NOT_READABLE','Speaker is rear-facing, too small, or out of frame; review or intentionally mark offscreen.')
                    if cue.levels is not None and quiet>=10:
                        add('SPEECH_MOSTLY_SILENT','VO samples are mostly below threshold; check recorded timing or threshold.')
                    reports.append(dict(id=x['id'],shot=shot,speaker=who,source=x['source'],visible_intent=not off,
                                         framed_samples=count,readable_samples=drawn,below_threshold_samples=quiet,
                                         mode='authored visemes + audio silence only' if cue.levels is not None else 'silent timing rehearsal'))
        return checks,reports

def prepare(ep,project,cast,worlds,treat):
    raw=optional(ep)
    if not raw:return Track([])
    verify(raw,project,cast,treat)
    starts,_=offsets(treat,project['fps'])
    clips=treat.get('audio',[]); needed={}
    for x in raw['lines']:
        if x['source']!='external_vo':continue
        i=x['audio_cue']; far=starts[x['shot']]+x['end']-clips[i]['start']
        needed[i]=max(needed.get(i,0.),far)
    levels={i:_pcm(ep,clips[i],limit) for i,limit in needed.items()}
    cues=[]
    for x in raw['lines']:
        if x['source']=='external_vo':
            i=x['audio_cue']; cues.append(Cue(x,starts[x['shot']]-clips[i]['start'],levels[i]))
        else:cues.append(Cue(x,0.,None))
    return Track(cues)
