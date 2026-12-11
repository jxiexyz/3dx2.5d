"""Two original authored phone designs using the same kit primitives."""
import argparse
from kampung import model
from .three_phone_screen import data as grip


def rect(box,fill,radius=.16,**extra):
    return dict(kind='rect',box=box,fill=fill,radius=radius,**extra)


def text(box,value,size=.061,color='#eef0e1',**extra):
    return dict(kind='text',box=box,text=value,size=size,color=color,**extra)


def icon(box,name,color='#b6d6c3'):
    return dict(kind='icon',box=box,color=color,name=name)


def route(points,color,width=.025):
    return dict(kind='path',points=[list(q) for q in points],color=color,width=width)


def layout(background,layers):
    return dict(background=background,layers=layers)


def message(y,author,body,own=False):
    start,end=(.15,.96) if own else (.035,.91)
    return [
      rect([start,y,end,y+.245],'#30594e' if own else '#343e3b'),
      text([start+.062,y+.042,end-.035,y+.109],author,.081,'#e2c994' if own else '#b9d1c0'),
      text([start+.062,y+.127,end-.038,y+.215],body,.074),
    ]


def family():
    msgs=message(.04,'Ibu','Lewat pos ronda.')
    msgs+=message(.327,'Raka','Iya, Bu.',True)
    msgs+=message(.614,'Dina','Jalan bawah banjir.')
    msgs+=message(.901,'Ibu','Tunggu di warung.')
    msgs+=message(1.188,'Raka','Aku ke warung.',True)
    base=layout('#222b29',[
       text([.078,.045,.53,.095],'19.42',.058,'#adc0b4'),
       icon([.08,.129,.17,.193],'chat'),
       text([.196,.129,.94,.205],'Grup Keluarga',.095),
       rect([.06,.214,.94,.223],'#62736b',.02),
       dict(kind='viewport',id='messages',box=[.06,.251,.94,.805],fill='#28322f',layers=msgs),
       icon([.09,.842,.155,.887],'check'),
       text([.18,.852,.94,.908],'Pesan keluarga',.062,'#aac4b2'),
       rect([.40,.947,.60,.954],'#758980',.20),
    ])
    return (dict(version=1,initial='chat',pages=dict(chat=base)),
            [dict(at=1.16,viewport_scroll=dict(id='messages',to=.43,duration=.66))])


def tabs(active):
    return [
        rect([.067,.849,.477,.920],'#c9ccb1' if active=='weather' else '#303f41'),
        rect([.523,.849,.933,.920],'#c9ccb1' if active=='map' else '#303f41'),
        text([.091,.869,.452,.909],'Cuaca',.067,'#233238' if active=='weather' else '#d7e2da',align='center'),
        text([.546,.869,.910,.909],'Peta',.067,'#233238' if active=='map' else '#d7e2da',align='center'),
    ]


def weather():
    frame=[text([.075,.045,.52,.098],'17.13',.062,'#b7c8cc'),
           text([.075,.125,.929,.205],'Cuaca Dusun',.102),
           rect([.065,.226,.937,.236],'#636f6e',.05)]
    forecast=layout('#242c34',[
       *frame,rect([.071,.281,.929,.690],'#304852',.10),
       icon([.376,.300,.624,.419],'rain','#ccd9cc'),
       text([.12,.458,.89,.552],'Hujan lebat',.119,'#eee3aa',align='center'),
       text([.13,.581,.88,.654],'Jalur bawah tergenang',.067,'#e0e7dc',align='center',max_lines=2),
       text([.08,.728,.94,.785],'Cek jalur alternatif',.061,'#b7c7bc'),*tabs('weather'),
    ])
    map_page=layout('#242c34',[
       *frame,rect([.066,.278,.933,.729],'#304447',.06),
       rect([.09,.315,.40,.52],'#405c4c',.09),
       rect([.60,.485,.90,.69],'#53634d',.06),
       route([(.09,.572),(.21,.558),(.30,.599),(.42,.585),(.48,.617),(.60,.593),(.82,.608)],'#659798',.055),
       route([(.23,.664),(.37,.640),(.43,.571),(.48,.521),(.54,.490),(.63,.405),(.78,.418)],'#e1be79',.028),
       icon([.74,.36,.84,.424],'pin','#f0d6a0'),
       text([.59,.311,.879,.367],'Pos ronda',.058,'#e7dfbb',align='right'),
       text([.067,.766,.934,.822],'Lewat jalan atas',.074,'#e8dcc4'),*tabs('map'),
    ])
    return (dict(version=1,initial='weather',pages=dict(weather=forecast,map=map_page)),
            [dict(at=1.5,page='map',
                  tap=dict(target=[.715,.877],approach=.36,hold=.085,release=.32)),
             dict(at=2.9,brightness=.79)])


def data(variant):
    p,c,w,t=grip()
    s=t['shots'][0]
    s['id']='pesan_keluarga' if variant=='chat' else 'cuaca_ke_peta'
    s['name']='Pesan dari rumah' if variant=='chat' else 'Peringatan hujan dan jalur pulang'
    s['pov']['intent']=('Read the family messages for an alternate meeting point.'
                       if variant=='chat' else 'Open the map to choose a safe route after reading the weather advisory.')
    s['beat']=('The family message changes where Raka plans to meet them.'
             if variant=='chat' else 'The route avoids the flooded path.')
    w['handheld'][0]['screen'],keys=(family if variant=='chat' else weather)()
    h=s['pov']['hands'][0];h['screen_timeline']=keys
    if variant=='weather':
        p['palette']='rimba_day';s['palette']='rimba_day'
        h.update(side='right',screen=[.53,.50])
    return p,c,w,t


def author(ep,variant):
    if not model.untouched_story(ep):
        raise ValueError('use a new episode')
    p,c,w,t=data(variant)
    for k,v in zip(('project','cast','worlds','treatment'),(p,c,[w],t)):
        model.write(ep/(k+'.json'),v)
    line=('Raka menggulir pesan keluarga. Jalan bawah ternyata banjir; Ibu menunggu di warung.'
          if variant=='chat' else 'Raka membuka tab peta setelah membaca peringatan hujan. Jalur atas menuju pos ronda.')
    (ep/'story.md').write_text('# Rencana Pulang\n\n'+line+'\n',encoding='utf-8')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--episode',required=True)
    a.add_argument('--variant',choices=('chat','weather'),default='chat')
    args=a.parse_args();author(model.episode(args.episode),args.variant)
