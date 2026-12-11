"""Reusable detached-head component on the existing apparition plate.

Normalized contour modules are original art, not anatomy pictures. The shade
and silhouette are coherent at all supported views. No torso, gore or limbs.
"""
from math import sin
from .style import tint


def draw(poly,line,oval,g,side,rear,t,velocity,pressure,skin,ink,hair,trail_tone,trail_dark,iris):
    m=g['modules']
    narrowing=.77 if side else 1.
    head=.173*narrowing
    sx=side*.055
    bob=.013*sin(t*2.06+.27)
    lag=(sin(t*2.21-.77)*.018+.025*velocity)
    swept=m['hair']=='flowing'
    depth=tint(skin,ink,g['hollows'])
    upper=tint(skin,(229,214,188),.20)
    planes=tint(hair,trail_tone,.38)

    if m['trail']!='none':
        # Each strand stays connected to the same neck shadow and follows
        # the slow lateral lag. No literal organ shapes, drips, or wounds.
        reach=m['trail_length']
        start=.535
        for j,(mound,length,width) in enumerate(((-.105,.92,.049),(.007,.80,.043),(.099,.97,.036))):
            v=start-length*reach; d=mound*narrowing+sx*.45
            offset=lag*(1.+j*.28)+.024*sin(t*1.35+j*1.37)+(j-1)*.042
            y1=start-length*reach*.29; y2=start-length*reach*.62
            color=tint(trail_tone,trail_dark,.73 if j==0 else .51 if j==1 else .27)
            if m['trail']=='mist':
                color=tint(color,skin,.13);width*=1.39
            poly([(d-width*.79,start+.064),(d+width*.57,start+.068),
                  (d+width*.75+offset*.35,y1),(d+offset*.36+width*.71,y2),
                  (d+offset+width*.32,v+.032),(d+offset*.89,v),
                  (d+offset*.38-width*.43,y2-.007),(d+offset*.19-width*.79,y1)],
                  color,soften=2)
            if m['trail']=='ribbons':
                line([(d+width*.24,start+.020),(d+offset*.46+width*.16,y1),
                      (d+offset*.64-.001,y2),(d+offset*.90+.005,v+.043)],
                      tint(color,skin,.15),.004)
    # Back volume of the hair, then jaw and cheek planes, front sweep last.
    extent=.26 if swept else .208
    tail=.314 if swept else .57
    lshift=sx*.38
    poly([(lshift-head*1.10,.63),(lshift-extent*.84,.79),(lshift-extent*.71,.885),
          (lshift-.091,.973),(lshift-.006,.993),(lshift+head*.57,.972),
          (lshift+extent*.63,.918),(lshift+extent*.88,.825),
          (lshift+extent*.95+lag*.54,.619),(lshift+extent+lag,.35 if swept else .63),
          (lshift+extent*.72+lag*1.18,tail),(lshift+extent*.40+lag*.90,tail+.095),
          (lshift+.064+lag*.67,tail+.061),(lshift-head*.73+lag*.51,tail+.137),
          (lshift-extent*.83+lag*.67,tail+.043),(lshift-extent*.91+lag*.41,.51)],
         hair,ink,.0057,2)

    def front_hair():
        sign=side or 1.
        cover={'open':.20,'half':.04,'narrow':-.30}[g['cover']]
        def v(u,y):return sx+sign*u*head,y
        if side:
            # A profile has its cheek and single socket in front of the
            # swept-back hair; the fringe should not split off the nose.
            poly([v(-1.12,.773),v(-.94,.916),v(-.43,.973),v(.45,.970),
                  v(.89,.930),v(.93,.887),v(.63,.862),v(.31,.827),
                  v(.03,.784),v(-.13,.674),v(-.37,.618),v(-.50,.675),v(-.64,.751)],
                 hair,soften=2)
            line([v(-.95,.890),v(-.54,.943),v(-.04,.955),v(.45,.933),v(.76,.910)],planes,.0075)
            return
        poly([v(-1.01,.807),v(-.75,.940),v(-.30,.976),v(.42,.979),
              v(1.00,.936),v(1.10,.866),v(1.03,.747),v(.90,.632),
              v(.75,.563 if swept else .692),v(.57,.665),v(cover,.816),
              v(-.19,.888),v(-.51,.844),v(-.84,.796)],hair,soften=2)
        line([v(-.83,.894),v(-.34,.948),v(.25,.955),v(.66,.918),
              v(.88,.842),v(.91,.772)],planes,.0075)
        if swept:
            line([v(.91,.746),v(.94,.654),v(1.04,.504+lag*.20),v(1.07,.371)],
                 tint(hair,trail_tone,.29),.0055)

    if rear:
        # Recognizable rear and pony mass with no facial features through hair.
        poly([(lshift-.142,.825),(lshift-.124,.929),(lshift-.044,.965),
              (lshift+.081,.950),(lshift+.147,.895),(lshift+.160,.770),
              (lshift+.116+lag*.42,.552),(lshift+.060+lag*.49,.511),
              (lshift-.074+lag*.43,.538),(lshift-.133,.668)],hair,ink,.0034,2)
        line([(lshift-.116,.890),(lshift-.135,.736),(lshift-.095+lag*.46,.603),
              (lshift-.125+lag*.71,.368 if swept else .57)],planes,.0095)
        line([(lshift+.047,.938),(lshift+.071,.765),(lshift+.100+lag*.57,.52),
              (lshift+.132+lag*.82,.30 if swept else .56)],tint(hair,trail_tone,.51),.007)
        return

    jaw={'angular':.68,'oval':.55,'long':.46}[g['jaw']]
    yjaw=.469 if g['jaw']=='long' else .498
    if side:
        def f(u,y):return sx+u*head*side,y
        outline=[f(-.97,.841),f(-.78,.913),f(-.18,.956),f(.45,.943),f(.76,.877),
                 f(.79,.813),f(.88,.761),f(1.22,.723),f(1.24,.693),f(.81,.677),
                 f(.90,.643),f(.77,.591),f(.57,.548),f(.12,yjaw),f(-.41,.527),
                 f(-.76,.610),f(-.87,.705)]
        poly(outline,skin,ink,.0053,2)
        poly([f(-.83,.800),f(-.52,.860),f(-.17,.861),f(.13,.772),
              f(.07,.683),f(.39,.547),f(.16,yjaw),f(-.44,.543),f(-.75,.657)],
             tint(skin,depth,.55),soften=2)
        ex=[sx+.43*head*side]; mouth=sx+side*.718*head
        line([f(.71,.731),f(.94,.714),f(.80,.686),f(.67,.682)],
             tint(depth,skin,.21),.005)
    else:
        def f(u,y):return sx+u*head,y
        x=.02*bob
        poly([f(-.91,.849),f(-.82,.911),f(-.26,.946),f(.41,.950),
              f(.87,.896),f(.96,.810),f(.91,.701),f(jaw,.606),
              f(.31,.533),f(.075+x,yjaw),f(-.26,.517),f(-jaw,.588),
              f(-.91,.698)],skin,ink,.0058,2)
        poly([f(-.85,.848),f(-.48,.906),f(-.34,.860),f(-.48,.775),
              f(-.32,.647),f(-.05,.538),f(-.28,.521),f(-.71,.617),f(-.86,.727)],
              tint(skin,depth,.58),soften=1)
        poly([f(-.32,.864),f(-.09,.909),f(.39,.909),f(.57,.871),
              f(.37,.838),f(.04,.842)],upper,soften=2)
        ex=[sx-.40*head,sx+.43*head]; mouth=sx+.01
        line([f(.035,.777),f(-.13,.698),f(.008,.671),f(.19,.689)],
            tint(depth,skin,.27),.0055)
    brow,lid,speech=pressure
    for i,x in enumerate(ex):
        y=.787+.017*lid
        w=.052 if side else .049
        poly([(x-w*1.08,y+.014),(x-w*.43,y+.037),(x+w*.66,y+.027),
              (x+w*.96,y+.015),(x+w*.60,y-.024),(x-w*.47,y-.046)],
             depth,soften=2)
        if g['eyes']=='veiled':
            line([(x-w*.67,y-.008),(x-w*.02,y-.016),(x+w*.65,y-.008)],ink,.006)
        else:
            col=tint(iris,skin,.42 if g['eyes']=='milky' else .13)
            v=.012+lid*.003
            poly([(x-w*.64,y),(x-w*.21,y+v),(x+w*.57,y+.005),
                  (x+w*.30,y-v),(x-w*.43,y-v)],col,soften=1)
            if g['eyes']=='sunken':oval(x+side*.004,y,.008,.010,ink)
        if g['brows']!='absent':
            up=.009 if g['brows']=='pinched' else 0.
            line([(x-w*.84,y+.042+up),(x-w*.03,y+.051),
                  (x+w*.75,y+.040+brow*.008)],tint(hair,ink,.51),.009)
    my=.621 if g['jaw']=='long' else .635
    mv=.008*speech
    if g['mouth']=='hollow':
        oval(mouth,my,.029,.014+max(0.,mv),tint(depth,ink,.55))
    else:
        curve=-.008 if g['mouth']=='downturned' else .003
        line([(mouth-.035,my+curve),(mouth-.009,my),(mouth+.011,my+mv),
              (mouth+.031,my+curve)],tint(depth,ink,.55),.0061)
    front_hair()
