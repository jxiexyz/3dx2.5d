"""Original KitKampung rehearsals: make sources, never a review or approval."""
import argparse
from copy import deepcopy
from kampung.model import episode,write,untouched_story
from kampung.style import ROOT,json_read
from .screenplay_stories import drama,horor

def scene(id,experience,goals,before,after,handoff,mode,actor=None,**opts):
    p=dict(mode=mode,reason='The frame limits attention to the information this moment can use.')
    if actor:p['actor']=actor
    return dict(id=id,experience=experience,wants=[dict(actor=a,goal=g) for a,g in goals],
                turn=dict(before=before,after=after),handoff=handoff,perspective=p,**opts)

def beat(id,lead,reason,rhythm,**opts):return dict(id=id,lead=lead,reason=reason,rhythm=rhythm,**opts)

def room(weak=False):
    cast,w,shots,s,spoken=drama()
    reply=next(x for x in shots if x['id']=='jawab_ibu')
    reply['actors']=[deepcopy(reply['actors'][0])]
    reply['actors'][0]['acting'].append(dict(t=.62,act='look',face='front',glance=-12))
    reply['focus']='mira'
    reply['beat']='Ibu bicara dari luar frame; Mira berhenti menyiapkan jawaban.'
    acts=s['scenes'][0]['beats']
    answer=acts[2];answer['action']='Mira menahan jawaban saat dengar suara Ibu dari luar bingkai.'
    answer['evidence'].update(target=dict(kind='actor',id='mira',activity='look'),must_read=answer['action'])
    s['cues'][0]['playback'].pop('viseme_line')
    spoken=spoken[1:]
    lines=[
        dict(id='teh_untukmu',placement='offscreen',purpose='connect',
             adds='Menawarkan perhatian dengan menunjuk satu cangkir, tanpa menagih anak agar tinggal.',
             pronunciation=[dict(word='anget',guide='a-nget; jangan dibakukan jadi hangat')]),
        dict(id='belum_tidur',placement='onscreen',purpose='deflect',
             adds='Mira mengaku kaget tanpa menjelaskan rasa salahnya; keputusan berikutnya terlihat saat duduk.'),
    ]
    voices=[dict(speaker='mira',identity='Mira, anak dewasa yang hendak singgah sebentar.',
                 register='Bahasa Indonesia akrab ke Ibu, ujung kalimat ringan; tidak seperti baca berita.',
                 context='Jaga kalimat tipis dan tidak menyebut rasa bersalah secara eksplisit.'),
            dict(speaker='ibu',identity='Ibu Wardah, mengajak lewat perhatian sehari-hari.',
                 register='Suara sederhana dan cepat kecil; jangan menekankan bahwa Mira telat.')]
    if weak:
        title='Mira duduk di bangku setelah kalimatnya habis.'
        acts[-1]['action']=title
        acts[-1]['evidence']['must_read']=title
        s['narration']=dict(mode='third_person',voice='pengisah')
        s['cues'].append(dict(id='jelaskan_duduk',channel='narration',beat='duduk',speaker='pengisah',text=title,display='caption',
            timing=dict(shot='pilih_duduk',start=2.58,end=4.29),playback=dict(kind='timing_only'),
            delivery=dict(intent='Menyebut apa yang dilakukan Mira.',emotion='Biasa saja',intensity=.2,pace='ordinary',volume='normal')))
        shots[-1]['captions'].append(dict(start=2.58,end=4.29,text=title))
        lines.append(dict(id='jelaskan_duduk',placement='narrator',purpose='context',
                          adds='Dimaksudkan untuk menjelaskan apa yang baru saja terjadi.'))
        voices.append(dict(speaker='pengisah',identity='Narator luar yang tak tampak pada frame.',
                           register='Tutur santai, tanpa intonasi penyiar.'))
    n=dict(schema_version=1,language='id-ID',scenes=[scene(
        'bilik_sore','Rasakan perubahan dari singgah terburu-buru menjadi diterima tanpa diminta.',
        [('mira','Tidak berlama-lama atau membebani Ibu.'),('ibu','Mengajak anak duduk tanpa meminta secara langsung.')],
        'Mira mengira rumah sudah sepi.', 'Mira menemukan ada waktu yang masih disiapkan untuknya.',
        'Akhiri pada bangku yang kini terisi, bukan kalimat yang menerangkan keputusan.', 'limited','mira')],
        beats=[
            beat('sampai_sore','environment','Orientasikan rumah dan arah kembali, jangan mulai dari penjelasan.', 'orientation'),
            beat('cangkir_lebih','visual','Berikan bukti bahwa dua orang mungkin masih akan duduk di sini.', 'uncertainty',hints=['teh_disimpan']),
            beat('jawaban','offscreen_dialogue','Yang dibutuhkan adalah suara dari orang terdekat dan wajah yang mendengarnya.','discovery'),
            beat('duduk','action','Pilihan terlihat melalui tubuh, bukan lewat klaim narator.','resolution'),
        ],voices=voices,lines=lines)
    return cast,w,shots,s,spoken,n

def trail():
    cast,w,shots,s,spoken=horor()
    old=s['scenes'][0]; b1,b2,b3,b4=old['beats']
    b1['because']=['kenal_tanda'];b2['because']=[];b3['because'].append('lampu_memanggil')
    b1['at']=0.;b2['at']=0.;b3['at']=0.;b4['at']=6.
    b3['evidence']['time']=0.0
    shots[2]['actors'][0]['apparition']=dict(stage='reveal',start=0,end=2.72,entry='cut')
    shots[2]['direction']['size']='full'
    s['scenes']=[
        dict(old,id='near_the_border',clock=2407,cast=['dani'],shots=['jalan'],beats=[b1]),
        dict(old,id='earlier_the_knot',clock=3,cast=['dani'],shots=['pita'],beats=[b2]),
        dict(old,id='actual_border',clock=2409,shots=['penjaga','tidak_lewat'],beats=[b3,b4])]
    s['brief'].update(title='What the Knot Knows',perspective='Dani remembers touch, then the camera returns to what he can see.',
        structure=['nonlinear','slow_burn'],hook='anomaly',
        promise='A marker Dani tied for his own hand appears on something that knows where he walks.')
    s['narration']=dict(mode='reflective',voice='dani',clock=2522.)
    text='Earlier, my fingers were numb.'
    s['cues']=[dict(id='cold_hands',channel='narration',beat='kenal_tanda',speaker='dani',text=text,display='caption',
            timing=dict(shot='pita',start=.08,end=2.15),playback=dict(kind='timing_only'),
            delivery=dict(intent='Share the habit, not a scare. This used to be routine.',emotion='Quietly certain',
                          intensity=.23,pace='measured',volume='soft',pause_after=.34,emphasis=['numb']))]
    shots[1]['palette']='late_dusk'  # Earlier evening, not a fake camera flash.
    shots[1]['captions']=[dict(text=text,start=.08,end=2.15)]
    cold=scene('near_the_border','Feel how a path he usually knows can still make him stop.',
        [('dani','Read the gate marker before deciding the way home.')],
        'A familiar path appears to offer one safe route.','Something in its familiar shape makes him doubt the route.',
        'The marker shape takes us to his memory of tying it.', 'limited','dani',withholds=['ada_penjaga','tanda_tunggal'])
    before=scene('earlier_the_knot','See his own knot and understand why he would trust it.',
        [('dani','Leave a marker his fingertips can identify in the dark.')],
        'The shape is just a vague trace.', 'The two ends are a private marker, not just thread.',
        'When the cut returns, let the matching loop replace the need for another narrator.',
        'subjective','dani',timeline_bridge='The closer ribbon returns to the remaining evening light, and the first-person earlier memory orients the time before we cut back.',
        withholds=['ada_penjaga'])
    last=scene('actual_border','Recognize the familiar marker where it should never be, and share the decision not to advance.',
        [('dani','Keep safe without pretending the shape can be explained.'),('simpul','Hold the far side of the boundary in stillness.')],
        'The marker seems to be safe guidance.', 'Dani changes route; recognizing his own knot is no longer reassurance.',
        'Hold the abandoned path and let the consequence be the ending.', 'limited','dani')
    n=dict(schema_version=1,language='en',
        scenes=[cold,before,last],
        beats=[beat('lampu_memanggil','environment','Open with his doubt and the real space, not threat exposition.','orientation',hints=['tanda_tunggal']),
               beat('kenal_tanda','visual','Let the ribbon show the loop, and let the voice contribute a reason the image cannot show.',
                    'discovery',picture_facts=['tanda_tunggal']),
               beat('bayang_pasangan','visual','Show the same clue at the wrong body, no narrator over the reveal.',
                    'escalation',picture_facts=['ada_penjaga']),
               beat('putuskan_tidak','silence','Give the retreat decision a speaking-free hold so the final reaction can land.','resolution')],
        voices=[dict(speaker='dani',identity='An adult retracing a private habit; the remembered self is not a presenter.',
                     register='Ordinary conversational English, a simple remembered action rather than a horror trailer.')],
        lines=[dict(id='cold_hands',placement='narrator',purpose='memory',
                    adds='Remembered sensation and why the knot was made that way, not the visible appearance.')],
        apparitions=[dict(actor='simpul',climax='bayang_pasangan',reason='The clear shape belongs to the turn at the marked boundary.')],
        guards=[dict(fact='ada_penjaga',target=dict(kind='actor',id='simpul'),when='hold_to_reveal',
                    reason='The double works only after the audience sees what the marker means.')])
    return cast,w,shots,s,spoken,n

def author(ep,kind):
    work=trail() if kind=='trail' else room(kind=='weak')
    cast,w,shots,script,speech,n=work
    p=json_read(ROOT/'configs/campaign.json')
    p.update(palette='rimba_night' if kind=='trail' else 'rimba_day',script_gate='cinematic')
    write(ep/'project.json',p);write(ep/'cast.json',cast);write(ep/'worlds.json',[w])
    write(ep/'treatment.json',dict(shots=shots,audio=[]));write(ep/'screenplay.json',script);write(ep/'narrative.json',n)
    if speech:write(ep/'dialogue.json',dict(schema_version=1,lines=speech))
    (ep/'story.md').write_text(f"# {script['brief']['title']}\n\n{script['brief']['premise']}\n",encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True)
    p.add_argument('--kind',choices=['room','trail','weak'],required=True)
    n=p.parse_args();ep=episode(n.episode)
    if not untouched_story(ep):raise ValueError('use main.py init first')
    author(ep,n.kind)

if __name__=='__main__':main()
