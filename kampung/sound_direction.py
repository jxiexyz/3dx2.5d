"""Compile optional authored sound intent into the existing 48 kHz mixer."""
from array import array
from collections import Counter
from math import sqrt, isfinite
import re
import sys
import wave

RATE=48000
CEILING=.501187  # -6 dBFS pre-AAC; the decoded check has headroom for AAC overshoot.
BED_FUNCTIONS={'ambience','music','unease','riser','aftershock','supernatural_texture'}
PEAK_DB=-3.0


def frame_clock(treat,fps):
    from .cut_sound import clock
    return clock(treat['shots'],fps)


def _locate(point,clock,fps,label,end=False):
    info=clock.get(point['shot'])
    if not info:
        raise ValueError(f'sound direction {label}: unknown shot {point["shot"]}')
    n=round(point['t']*fps)
    if abs(n/fps-point['t'])>.0008 or not 0<=n<=info[1]-int(not end):
        raise ValueError(f'sound direction {label}: author a real frame within the shot (only a window end may use the far edge)')
    return info[0]+n


def inspect_stinger(ep,clip):
    """Require an onset close to the exact start of a trimmed, local PCM take."""
    from .model import private_file
    source=private_file(ep,clip['file'])
    trim=clip.get('trim',0.)
    offset=round(trim*RATE)
    if abs(trim*RATE-offset)>1.e-5:
        raise ValueError('stinger: trim must resolve to one exact 48 kHz sample')
    try:
        with wave.open(str(source),'rb') as record:
            channels=record.getnchannels()
            if record.getframerate()!=RATE or record.getsampwidth()!=2 or channels not in (1,2):
                raise ValueError('stinger: use 48 kHz PCM16 mono or stereo WAV, not an encoded delivery track')
            length=round(clip['duration']*RATE)
            if offset+length>record.getnframes():
                raise ValueError('stinger: the declared trim/duration exceeds the real local take')
            record.setpos(offset)
            samples=array('h',record.readframes(min(length,RATE//10)))
            if sys.byteorder!='little':
                samples.byteswap()
    except (wave.Error,EOFError) as e:
        raise ValueError('stinger: supply a readable PCM16 WAV with the transient at its trimmed start') from e
    level=10.**(clip.get('gain',-6.)/20.)/32768
    if max((abs(q) for q in samples),default=0)*level < .058:
        raise ValueError('stinger: the first 100 ms is not a clear authored impact at the scheduled gain')
    onset=next((i//channels for i,q in enumerate(samples) if abs(q)*level>=.018),None)
    if onset is None or onset>round(.004*RATE):
        raise ValueError('stinger: trim silence/slow buildup so the transient begins within 4 ms of the reveal; place suspense as a separate layer')
    return onset


def compile(ep,project,treat,bound=None,*,probe=True):
    spec=treat.get('sound_direction')
    if not spec:
        return None
    fps=project['fps']; clock,total=frame_clock(treat,fps)
    clips=treat.get('audio',[])
    records={};ids=set();stinger_frames=set();targeted={}
    voices=[]
    if bound:
        beats=bound[0]['beats'];proof=bound[2];schedule=bound[3]
        # Reservations are checked even in a timing-only dialogue rehearsal.
        spoken=[(r['first_frame'],r['end_frame_exclusive']) for r in schedule]
        voices=[(r['first_frame'],r['end_frame_exclusive']) for r in schedule if r['playback']=='external_vo']
    else:
        beats={};proof={}
        voices=[(round(c['start']*fps),round((c['start']+c.get('duration',total/fps-c['start']))*fps))
                for c in clips if c['role']=='vo']
        spoken=voices
    for row in spec.get('cues',()):
        ident=row['id'];i=row['audio'];fn=row['function']
        label=f'sound direction {ident}'
        if ident in ids or i in records or not 0<=i<len(clips):
            raise ValueError(f'{label}: use one unique ID per real audio row')
        ids.add(ident)
        clip=clips[i]
        if clip['role']=='vo':
            raise ValueError(f'{label}: keep imported speech on the existing VO track; only sound layers get this function/pan')
        if fn in ('stinger','impact','foley','clue') and clip['role']!='fx':
            raise ValueError(f'{label}: an impact, stinger, clue or Foley item must be a real FX row')
        if fn!='stinger' and 'reveal' in row:
            raise ValueError(f'{label}: reveal binding belongs to a stinger; use existing screenplay sound bindings for a diegetic clue')
        rec=dict(row,file=clip['file'],role=clip['role'],
                 start_sample=round(clip['start']*RATE),start_seconds=clip['start'])
        records[i]=rec
        if fn!='stinger':
            continue
        b=row.get('reveal')
        if b not in proof or beats[b]['channel'] not in ('image','body','environment') or b==bound[0]['order'][0]:
            raise ValueError(f'{label}: bind a turn to a later visible screenplay beat and real picture evidence')
        source=proof[b];f=source['frame'];anchor=round(f/fps*RATE)
        if f in stinger_frames:
            raise ValueError(f'{label}: use one primary stinger on that reveal frame, not a pile of competing hits')
        stinger_frames.add(f)
        if rec['start_sample']!=anchor:
            raise ValueError(f'{label}: hit must start on reveal frame {f} ({f/fps:.6f} s, sample {anchor}), not before or after')
        if not clip.get('duration') or clip.get('gain',-6.)>-6 or clip.get('fade_in',0.):
            raise ValueError(f'{label}: set explicit duration and gain at or below -6 dB; shape attack in the asset, not with a fade-in')
        attack_end=f+max(1,round(min(.14,clip['duration'])*fps))
        if any(begin<attack_end and f<end for begin,end in spoken):
            raise ValueError(f'{label}: a stinger attack overlaps a performed dialogue/narration cue; let one carry the moment')
        for j,other in enumerate(clips):
            if j==i or other['file']!=clip['file']:
                continue
            b0=round(other['start']*RATE)
            b1=b0+round(other.get('duration',total/fps-other['start'])*RATE)
            if b0<anchor and b1>anchor-round(.12*RATE):
                raise ValueError(f'{label}: the same hit asset already plays just before its reveal; remove the duplicate preroll')
        lag=inspect_stinger(ep,clip) if probe else None
        rec.update(reveal_frame=f,reveal_shot=source['shot'],reveal_sample=anchor,pcm_onset_samples=lag)
        targeted[i]=rec

    windows=[]
    for q in spec.get('dips',()):
        ident=q['id']
        if ident in ids:
            raise ValueError(f'sound direction {ident}: audio cue and mix window IDs must be unique')
        ids.add(ident)
        first=_locate(q['from'],clock,fps,ident)
        last=_locate(q['to'],clock,fps,ident,end=True)
        attack=round(q.get('attack',.12)*fps)
        release=round(q.get('release',.18)*fps)
        if last<=first or attack<1 or release<1 or attack+release>last-first:
            raise ValueError(f'sound direction {ident}: allow a positive dip on the edit with room for both fades')
        windows.append(dict(id=ident,first_frame=first,end_frame_exclusive=last,
               dB=q['dB'],attack_frames=attack,release_frames=release,intent=q['intent'],kind='authored_dip'))
    voice_db=spec.get('voice_duck_db',5.)
    if voice_db:
        # Overlapping and adjacent takes share a single hold. Do not pump the
        # bed on every cut; do not duck a film without recorded speech.
        merged=[]
        for a,b in sorted(voices):
            if merged and a<=merged[-1][1]+round(.14*fps):
                merged[-1][1]=max(merged[-1][1],b)
            else:
                merged.append([a,b])
        for j,(a,b) in enumerate(merged):
            # Permit virtual pre/post-roll outside the file so a line at the
            # first/last frame is already protected, not faded over its onset.
            first=a-round(.12*fps); end=b+round(.20*fps)
            att=a-first;rel=end-b
            if end-first>=att+rel:
                windows.append(dict(id=f'voice_{j+1}',first_frame=first,end_frame_exclusive=end,
                  dB=-voice_db,attack_frames=att,release_frames=rel,kind='recorded_voice',
                  intent='Protect imported speech; the timing comes from the existing screenplay/audio track, not automatic word recognition.'))
    eligible=sorted(i for i,c in enumerate(clips) if c['role'] in ('music','ambience')
                    or records.get(i,{}).get('function') in BED_FUNCTIONS)
    repeated=Counter(r['file'] for r in targeted.values())
    return dict(intent=spec['intent'],fps=fps,ceiling=CEILING,audio_rate=RATE,windows=windows,
                cues=list(records.values()),stingers=list(targeted.values()),eligible=eligible,
                repeated_stinger_assets=sorted(p for p,n in repeated.items() if n>1),
                note='Measured PCM start and authored picture evidence, not automatic scare, emotion, spatial, or speech recognition. No interval, required impact, or repeat schedule.')


def mix_filters(plan,i,clip):
    """Reusable stereo balance and the strongest of overlapping bed-dip requests."""
    pans={r['audio']:r['pan'] for r in plan['cues'] if 'pan' in r}
    filters=[]
    v=pans.get(i,0.)
    if v:
        l=sqrt(1.-max(0.,v));r=sqrt(1.-max(0.,-v))
        filters.append(f'pan=stereo|c0={l:.8f}*c0|c1={r:.8f}*c1')
    if i in plan['eligible']:
        fps=plan['fps'];start=clip['start'];end=start+clip.get('duration',float('inf'))
        env=[]
        for q in plan['windows']:
            a=q['first_frame']/fps
            b=q['end_frame_exclusive']/fps
            if a>=end or b<=start:
                continue
            x=q['attack_frames']/fps; y=q['release_frames']/fps
            amp=10.**(q['dB']/20.)
            # FFmpeg volume eval=frame: bed envelopes are control-rate. The
            # stinger uses adelay in samples, outside this attenuation.
            when=f'(t+{start:.9f})'
            ramp=f'max(0,min(1,min(({when}-{a:.9f})/{x:.9f},({b:.9f}-{when})/{y:.9f})))'
            env.append(f'1-{1-amp:.9f}*{ramp}')
        if env:
            expr=env[0]
            for e in env[1:]:
                expr=f'min({expr},{e})'
            filters.append(f"volume='{expr}':eval=frame")
    return filters


def export_peak(target):
    from .render import run
    log=run(['ffmpeg','-nostdin','-hide_banner','-nostats','-v','info','-i',str(target),
             '-vn','-map','0:a:0','-af','astats=metadata=0:reset=0','-f','null','-']).stderr
    numbers=[float(v) for v in re.findall(r'Peak level dB: (-?inf|-?\d+(?:\.\d+)?)',log)]
    if not numbers:
        raise ValueError('directed mix: cannot verify decoded peak')
    val=max(numbers)
    if val>PEAK_DB+.001:
        raise ValueError(f'directed mix: decoded peak {val:.2f} dBFS exceeds {PEAK_DB:g} dBFS headroom; lower the authored mix')
    return dict(decoded_sample_peak_dBFS=round(val,3) if isfinite(val) else None,
                max_decoded_sample_peak_dBFS=PEAK_DB,
                note='Digital sample-peak check after AAC, not a sound-pressure, loudness or listener-safety certification.')
