"""One external recording, many pictures. Authored facts, never inferred origins."""
from .screenplay import frame_at

def clock(shots,fps):
    pos=0; offsets={}
    for shot in shots:
        n=round(shot['duration']*fps)
        offsets[shot['id']]=(pos,n,shot)
        pos+=n
    return offsets,pos


def audit(treat,fps,worlds,cast,story,beats,schedule):
    events=treat.get('continuity',{}).get('sounds',[])
    if not events:return []
    offsets,length=clock(treat['shots'],fps)
    rows=treat.get('audio',[]);seen=set();takes=set();out=[]
    def locate(ref,name):
        if ref['shot'] not in offsets:
            raise ValueError(f'cut sound {name}: missing reaction shot')
        n,d,s=offsets[ref['shot']];t=frame_at(ref['t'],fps)
        if not 0<=t<d:
            raise ValueError(f'cut sound {name}: reaction must fit a shown frame')
        return n+t,s
    def valid_source(ref,name):
        kind,ident=ref['kind'],ref['id'];w=ref.get('world')
        if kind=='prop':
            if w not in worlds or ident not in {o['id'] for o in worlds[w].get('objects',[])}:
                raise ValueError(f'cut sound {name}: source prop must exist in its specified world')
        elif w is not None or kind=='actor' and ident not in cast or kind=='world' and ident not in worlds:
            raise ValueError(f'cut sound {name}: unknown actor/world source or extraneous prop world')
    for e in events:
        name=e['id'];i=e['audio_cue']
        if name in seen or i in takes or not 0<=i<len(rows):
            raise ValueError(f'cut sound {name}: use a unique event with one existing recording row')
        seen.add(name);takes.add(i);clip=rows[i]
        if 'duration' not in clip:
            raise ValueError(f'cut sound {name}: explicitly bound the single audio take duration')
        a=frame_at(clip['start'],fps);b=frame_at(clip['start']+clip['duration'],fps)
        cut=e['across']
        if cut not in offsets or not 0<=a<offsets[cut][0]<b<=length:
            raise ValueError(f'cut sound {name}: the single recording must actually span the named cut')
        edit_frame=offsets[cut][0]
        before=(edit_frame/fps-clip['start'])-clip.get('fade_in',0.)
        after=clip['start']+clip['duration']-edit_frame/fps-clip.get('fade_out',0.)
        if min(before,after)<.045:
            raise ValueError(f'cut sound {name}: keep uninterrupted program audio across the cut, not a fade or a frame-edge coincidence')
        truth=e['source'];valid_source(truth,name)
        reveal=e['reveal'];beat=reveal['beat'];fact=reveal['fact']
        if story['release'].get(fact)!=beat or beat not in beats:
            raise ValueError(f'cut sound {name}: the audience fact must first release at the actual source reveal beat')
        proof=beats[beat];target=story['beats'][beat]['evidence']['target']
        proof_shot=offsets[proof['shot']][2]
        if (target['kind'],target['id'])!=(truth['kind'],truth['id']) or (
                truth['kind']=='prop' and proof_shot['world']!=truth['world']):
            raise ValueError(f'cut sound {name}: the reveal evidence must show the authored source')
        if proof['frame']<a:
            raise ValueError(f'cut sound {name}: source reveal comes before the sound')
        result=[]
        listeners=set()
        for h in e['hearing']:
            actor=h['actor'];r,s=locate(h['reaction'],name);guess=h.get('as_source')
            if actor in listeners or actor not in story['people'] or not any(ob['id']==actor and
                    ob.get('apparition',{}).get('stage')!='hidden' for ob in s['actors']) or s.get('pov',{}).get('observer')==actor:
                raise ValueError(f'cut sound {name}: each reaction requires a unique on-screen listener')
            listeners.add(actor)
            if not a<=r<min(b,proof['frame']):
                raise ValueError(f'cut sound {name}: the listener must react to the still-playing take before the intended reveal')
            if guess:valid_source(guess,name)
            if (actor in story['facts'][fact]['known_to'] or any(fact in story['knowledge'][k].get(actor,())
                  for k in story['order'] if beats[k]['frame']<=r)) and (not guess or guess!=truth):
                raise ValueError(f'cut sound {name}: claimed unknown/mistaken source contradicts this listener’s knowledge')
            result.append(dict(actor=actor,assumed_source=guess,reaction_frame=r,shot=s['id']))
        for call in schedule:
            if call['audio_cue']!=i or call['first_frame']>=proof['frame']:continue
            for entry in call.get('caption_spans',[]):
                ss=offsets[entry['shot']][2]
                c=ss['captions'][entry['index']]
                if entry['first_frame']<proof['frame'] and c.get('speaker','').casefold()==truth['id'].casefold():
                    raise ValueError(f'cut sound {name}: caption speaker label exposes the unreleased source')
        out.append(dict(event=name,recording_row=i,role=clip['role'],source=truth,hearing=result,
             reveal_fact=fact,reveal_beat=beat,reveal_frame=proof['frame'],cut_shot=cut,cut_frame=edit_frame,
             first_frame=a,end_frame_exclusive=b,seconds=[round(a/fps,3),round(b/fps,3)],intent=e['intent'],
             note='One episode-clock recording row; provenance and beliefs are authored, not recognized or spatially synthesized.'))
    return out


def verify_takes(ep,treat,schedule):
    """Inspect real local media before rendering any image for the new workflow."""
    import json
    import math
    import subprocess
    from .model import private_file
    rows=treat.get('audio',())
    selected={e['audio_cue'] for e in treat.get('continuity',{}).get('sounds',())}
    selected.update(s['audio_cue'] for s in schedule if s.get('end_shot'))
    for i in sorted(selected):
        row=rows[i];src=private_file(ep,row['file'])
        p=subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
             'stream=duration:format=duration','-of','json',str(src)],capture_output=True,text=True)
        if p.returncode:
            raise ValueError(f'cut sound: could not read local audio take {row["file"]}')
        raw=json.loads(p.stdout);stream=raw.get('streams',())
        available=next((float(d) for d in ((stream[0].get('duration') if stream else None),
              raw.get('format',{}).get('duration')) if d not in (None,'N/A')),None)
        if not stream or available is None or not math.isfinite(available):
            raise ValueError(f'cut sound: need a readable local audio track with duration in {row["file"]}')
        trim=row.get('trim',0.)
        if 'duration' in row:
            needed=trim+row['duration']
        else:
            # A permitted unbounded VO row still has to contain the entire declared line.
            needed=trim+max((s['seconds'][-1]-row['start'] for s in schedule if s['audio_cue']==i),default=0.)
        # Small tolerance is only for normal compressed packet duration rounding.
        if needed>available+.035 or trim>=available:
            raise ValueError(f'cut sound: the declared range exceeds the actual local take {row["file"]}')
