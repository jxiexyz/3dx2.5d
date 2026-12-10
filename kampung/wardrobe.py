"""Reusable clothing layers drawn on the shared illustrated torso and head."""
from .style import tint


def headwear(tile,item,hf,view,local,ink,sw):
    k=item['kind']; tone=local(item['color']); trim=local(item.get('trim',item['color']))
    edge=tint(tone,ink,.51)
    def form(seq,col=tone):
        tile.shape([hf(x,y,True) for x,y in seq],col,edge,sw*.73,2)
    if k=='cap':
        form([(-.071,.027),(-.058,.077),(-.020,.092),(.043,.084),(.069,.056),(.071,.033)])
        if view in ('left','right'):
            form([(.030,.038),(.108,.034),(.124,.022),(.078,.016),(.023,.024)],trim)
        elif view=='front':
            form([(-.068,.035),(.067,.035),(.086,.017),(.035,.012),(-.027,.012),(-.084,.021)],trim)
        else:
            tile.line([hf(-.041,.034),hf(.042,.034)],trim,sw*.8)
    elif k=='brim_hat':
        # Model the same hat crown and brim from each pose. A profile brim
        # is farther forward, not a frontal asset mirrored at random.
        form([(-.066,.044),(-.057,.094),(-.034,.106),(.035,.105),(.058,.093),(.067,.047)])
        brim=.131 if view in ('left','right') else .121
        form([(-.110,.048),(-.060,.057),(.065,.054),(brim,.042),(.060,.026),(-.056,.025),(-.12,.035)],trim)
        tile.line([hf(-.045,.060),hf(.046,.059)],edge,sw*.77)
    else:
        form([(-.073,.025),(-.063,.071),(-.041,.087),(.036,.086),(.065,.061),(.073,.026)],tone)
        form([(-.073,.046),(.057,.064),(.071,.042),(-.061,.024)],trim)
        if view=='rear':
            form([(-.021,.056),(.029,.050),(.027,.026),(.073,.004),(.056,-.014),(.008,.013),
                  (-.017,-.007),(-.031,.009),(-.006,.033)],trim)


def torso_detail(tile,outer,undertone,tense,local,ink,along,hip,chest,view,sw):
    if outer is None:return
    k=outer['kind'];accent=local(outer.get('trim',outer['color']))
    tone=local(outer['color'])
    if k in ('vest','jacket'):
        if view!='rear':
            tile.shape([along(chest,-.041,.029),along(chest,.042,.029),along(hip,.018,.003),
                        along(hip,-.012,.003)],undertone,tint(undertone,ink,.55),sw*.63,1)
            for sign in (-1.,1.):
                tile.line([along(chest,sign*.051,.025),along(chest,sign*.023,-.089),
                           along(hip,sign*.018,.011)],accent,sw*.90)
        else:
            tile.line([along(chest,-.080,-.045),along(chest,0.,-.068),along(chest,.079,-.045)],accent,sw*.88)
            tile.line([along(hip,-.083,.015),along(hip,.081,.015)],tint(tone,ink,.26),sw*.83)
        if k=='jacket' and view!='rear':
            for sign in (-1.,1.):
                tile.line([along(hip,sign*.032,.077),along(hip,sign*.082,.105)],accent,sw*.72)
    elif k=='apron':
        if view!='rear':
            tile.shape([along(chest,-.055,-.036),along(chest,.054,-.036),along(hip,.097,-.085),
                        along(hip,-.096,-.093)],tone,tint(tone,ink,.46),sw*.72,2)
            tile.shape([along(hip,-.043,.036),along(hip,.045,.032),along(hip,.037,-.013),
                        along(hip,-.038,-.016)],accent,None,0,2)
        tile.line([along(hip,-.078,.045),along(hip,.076,.044)],accent,sw*1.5)


def straps(tile,rig,local,ink,along,hip,chest,view,scale,sw):
    if 'back' in rig and view!='rear':
        fabric=local(rig['back']);edge=tint(fabric,ink,.20)
        for sign in (-1.,1.):
            tile.line([along(chest,sign*.078,.024),along(chest,sign*.059,-.095),
                       along(hip,sign*.053,.018)],edge,max(sw*.96,scale*.014))
    if 'torso' in rig:
        fabric=local(rig['torso']); edge=tint(fabric,ink,.22)
        tile.line([along(chest,-.073,.034),along(chest,0.,-.103),along(hip,.070,.070)],
                  edge,max(sw*.96,scale*.013))
