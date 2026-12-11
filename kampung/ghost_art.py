"""Clean illustrated apparition planes. No pixel noise, bloom, gore, or eye glow."""
import math
from PIL import Image, ImageDraw, ImageChops, ImageFilter
from . import facing, ghost, rimba_look
from .style import colour, tint
from .motion import clamp


def draw(image, camera, pal, world, art, actor, t, elapsed, apparition=None, *, sprite=False):
    if elapsed is None:elapsed=t
    a=ghost.anchors(world,art,actor,t,elapsed)
    root=camera.point(a['base'])
    top=camera.point(a['crown'])
    ground=camera.point(a['ground'])
    if not root:return
    x,y=root; scale=y-top[1]
    if scale<8 or x+.40*scale<0 or x-.40*scale>image.width or y<0 or top[1]>image.height:return
    g=art['ghost']; ink=colour(pal['ink'])
    haze=colour(pal['haze'])
    depth=camera.depth(a['base'])
    density=min(.38,max(0.,depth-8.)*.014)
    def shade(rgb):
        return tint(rimba_look.actor(pal,colour(rgb)),haze,density)
    ink=shade(ink); hair=tint(shade(art['hair_color']),ink,.25)
    cloth=shade(art['shirt']); cloth_dark=shade(art['bottom'])
    skin=shade(art['skin']); eye=shade(g['accent'])
    shadow=tint(skin,ink,g['hollows'])
    fold=tint(cloth_dark,ink,.25)
    bound=g['form']=='bound_shroud'
    view=facing.face_label(facing.relative(camera,(a['base'][0],a['base'][2]),actor['heading']))
    side={'left':-1.,'right':1.}.get(view,0.); rear=view=='rear'
    lean=(.008 if bound else .025)*math.sin(elapsed*2.03+.31)
    wave=(.006 if bound else .030)*math.sin(elapsed*1.67-.24)
    brow,lid,mouth=ghost.expression(actor,t)
    build=art.get('build',.93)
    # Two-times coverage on a tight portrait tile, clamped to viewport. Work at
    # actual projected scale, not a bitmap zoom; the airborne/grounded root is shared.
    x0=max(0,math.floor(x-scale*.41-3)); y0=max(0,math.floor(top[1]-4))
    x1=min(image.width,math.ceil(x+scale*.41+3))
    y1=min(image.height,math.ceil((ground[1] if ground else y)+scale*.024+3))
    if x1<=x0 or y1<=y0:return
    ss=2 if image.height>=560 else 3
    tile=Image.new('RGBA',((x1-x0)*ss,(y1-y0)*ss))
    d=ImageDraw.Draw(tile)
    def coord(u,v):return ((x+scale*u-x0)*ss,(y-scale*v-y0)*ss)
    def poly(points,col,edge=None,thick=.0034,soften=0):
        for _ in range(soften):
            pairs=zip(points,points[1:]+points[:1])
            points=[(a[0]+(b[0]-a[0])*m,a[1]+(b[1]-a[1])*m)
                    for a,b in pairs for m in (.20,.80)]
        q=[coord(u,v) for u,v in points]
        d.polygon(q,fill=col)
        if edge:d.line(q+q[:1],fill=edge,width=max(1,round(ss*scale*thick)),joint='curve')
    def line(points,col,thick=.004):
        d.line([coord(u,v) for u,v in points],fill=col,
               width=max(1,round(ss*scale*thick)),joint='curve')
    def oval(u,v,rx,ry,col):
        d.ellipse((*coord(u-rx,v+ry),*coord(u+rx,v-ry)),fill=col)
    if g['form']=='detached_head':
        from .ghost_detached import draw as sculpt_head
        from .motion import sample
        aa,bb=sample(actor['path'],t-.04,'at'),sample(actor['path'],t+.04,'at')
        velocity=min(1.,math.dist(aa,bb)/.057)
        sculpt_head(poly,line,oval,g,side,rear,elapsed,velocity,(brow,lid,mouth),
                    skin,ink,hair,cloth,cloth_dark,eye)
        return _finish(tile,x0,y0,x1,y1,image,pal,actor,apparition,sprite,haze,ink)
    if not sprite and ground and not (apparition and apparition[0]):
        v=(y-ground[1])/scale
        rise=clamp(a['rise']/.46)
        oval(.014,v,.121*(1+rise*.20),.009,(*ink,round(71-38*rise)))
    squeeze=.73 if side else 1.
    width=(.124 if bound else .119)*build*squeeze
    dx=lean*.66+side*.012
    # The dark under-panel and three broad lit planes give actual volume without
    # drawing noisy texture. Rear layers are closed, never another front face.
    if bound:
        outline=[(dx-width*.60,.77),(dx+width*.59,.77),(width,.681),(width*.78,.50),
                 (width*.58,.25),(width*.39+wave,.075),(.021,.024),(.015,.002),
                 (-.022,.002),(-.046+wave,.031),(-width*.43,.128),
                 (-width*.53,.25),(-width*.77,.49),(-width*.95,.65)]
        poly(outline,cloth_dark,ink,soften=2)
        poly([(dx-width*.57,.755),(dx+width*.52,.754),(width*.89,.681),(width*.68,.52),
              (width*.51,.26),(width*.24+wave,.11),(-width*.15,.12),(-width*.41,.25),
              (-width*.68,.53),(-width*.79,.644)],cloth,soften=1)
        poly([(-width*.36,.717),(width*.23,.743),(width*.56,.667),(width*.36,.497),
              (width*.34,.37),(width*.20,.22),(0.,.104),(-width*.10,.217),
              (-width*.17,.49),(-width*.35,.61)],tint(cloth,skin,.13),soften=1)
        poly([(-width*.66,.666),(-width*.20,.626),(-width*.17,.520),
              (-width*.02,.372),(-width*.02,.309),(-width*.27,.381),
              (-width*.52,.543)],tint(cloth,cloth_dark,.25),soften=1)
        line([(width*.43,.623),(width*.34,.543),(width*.27,.512),(width*.21,.449)],tint(cloth,fold,.21),.0035)
        line([(-width*.15,.384),(-width*.04,.295),(-width*.05,.223),(.006,.192)],tint(cloth,fold,.23),.0031)
        for h,belt in ((.702,.77),(.425,.63),(.172,.45)):
            u=width*belt
            slope=(.011 if rear else -.011)
            poly([(-u,h-.004),(-u*.25,h-.012),(u*.68,h+slope-.004),(u,h+slope-.013),
                  (u,h+slope-.028),(0,h-.034),(-u*.97,h-.021)],tint(cloth,fold,.63),soften=1)
            line([(-u,h-.005),(-u*.18,h-.009),(u*.56,h+slope-.009),(u,h+slope-.014)],
                 tint(cloth,skin,.37),.0037)
        # Knot stays off centre with the direction of the ties, physically attached.
        poly([(-.029,.939),(-.050+dx,.964),(-.062+dx,.975),(-.047+dx,.988),
              (-.011+dx,.976),(.005+dx,.999),(.022+dx,.995),
              (.028+dx,.973),(.050+dx,.981),(.058+dx,.964),
              (.033+dx,.942)],cloth_dark,ink,.0027,1)
        poly([(-.034+dx,.965),(.004+dx,.974),(.024+dx,.965),(.008+dx,.946),(-.019+dx,.953)],cloth)
    else:
        # Flutter grows towards the unsupported hem; narrow cloth tails have a
        # connected root, so the animation never paints detached shreds.
        hem=wave*1.45
        poly([(dx-width*.57,.729),(dx+width*.60,.738),(width,.663),
              (width*.79,.423),(width*.97+hem*.65,.239),(width*1.27+hem,.058),
              (width*.67+hem,.090),(width*.43+hem,.008),(width*.11+hem,.049),
              (-width*.41+hem,.021),(-width*.69+hem,.10),(-width*1.23+hem,.050),
              (-width*.94+hem*.71,.31),(-width*.75,.48),(-width*.99,.633)],cloth_dark,ink,soften=1)
        poly([(dx-width*.53,.725),(dx+width*.47,.733),(width*.89,.648),
              (width*.52,.492),(width*.56,.28),(width*.73+hem,.089),
              (width*.42+hem,.127),(width*.21+hem,.055),(-width*.31+hem,.086),
              (-width*.62+hem,.108),(-width*.70,.355),(-width*.52,.494),
              (-width*.86,.637)],cloth,soften=1)
        for u,v in ((-.43,.74),(.18,-.09),(.47,.56)):
            line([(u*width,.592),(u*width*.72,.461),
                  (u*width*1.10+hem*.40,.232),(v*width+hem,.12)],tint(cloth,fold,.52 if u!=.18 else .30),.005)
        # Both sleeves connect to the cloth; the visible near one does not float.
        for s in ((side,) if side else (-1.,1.)):
            poly([(s*width*.66,.665),(s*width*.97,.599),(s*width*1.15+wave*.4,.417),
                  (s*width*.94+wave*.46,.394),(s*width*.74,.493)],tint(cloth,fold,.47),fold,.0024)
        poly([(dx-.067,.917),(dx+.062,.939),(dx+.081,.869),
              (dx+.088+wave*.50,.758),(dx+.108+wave,.619),(dx+.063+wave*.74,.646),
              (dx+.077+wave,.542),(dx+.033+wave*.56,.581),(dx-.038+wave*.55,.569),
              (dx-.044+wave*.58,.645),(dx-.088+wave,.617),(dx-.080,.768)],hair,ink,.0028,1)
    hx=dx+side*.020
    head_width=(.069 if bound else .060)*squeeze
    floor=.762 if g['jaw']=='long' else .774
    # The hood/rim sits behind the face plate. The rear only has fabric/hair.
    rim=cloth_dark if bound else hair
    poly([(hx-head_width*1.18,.824),(hx-head_width*1.19,.894),(hx-head_width*.87,.929),
          (hx-.013,.947),(hx+head_width*.68,.941),(hx+head_width*1.14,.908),
          (hx+head_width*1.20,.860),(hx+head_width*.78,.783),
          (hx+.020,.747),(hx-head_width*.67,.774)],rim,ink,.0026,2)
    if rear:
        col=tint(rim,cloth,.53 if bound else .22)
        line([(hx-.009,.934),(hx-.019,.894),(hx-.016+wave*.22,.803)],col,.0050)
        line([(hx+head_width*.46,.914),(hx+head_width*.38,.862),(hx+head_width*.56+wave*.38,.778)],col,.0030)
        if not bound:
            line([(hx-.029,.853),(hx-.025+wave*.46,.735),(hx-.045+wave*.58,.630)],col,.0041)
    else:
        jaw={'angular':.72,'oval':.59,'long':.44}[g['jaw']]
        if side:
            # One actual profile plane with a nose and one visible socket.
            plate=[(-.91,.873),(-.78,.906),(-.06,.931),(.61,.920),(.85,.881),
                   (1.05,.857),(.79,.846),(.81,.822),(.59,.793),(.15,floor),
                   (-.47,.789),(-.65,.829)]
            poly([(hx+side*u*head_width,v) for u,v in plate],skin,shadow,.0029,1)
            poly([(hx-side*.048,.884),(hx-side*.018,.886),(hx+side*.001,.805),
                  (hx+side*.014,floor+.010),(hx-side*.025,.792),(hx-side*.034,.835)],tint(skin,shadow,.43))
            eyes=[hx+side*.018]
        else:
            poly([(hx-head_width*.88,.881),(hx-head_width*.66,.915),(hx-.010,.935),
                  (hx+head_width*.66,.922),(hx+head_width*.89,.885),
                  (hx+head_width*.78,.824),(hx+head_width*jaw,.792),
                  (hx+.012,floor),(hx-.013,floor+.002),
                  (hx-head_width*jaw,.791),(hx-head_width*.86,.825)],skin,shadow,.0029,2)
            poly([(hx-head_width*.88,.875),(hx-head_width*.30,.905),(hx-head_width*.43,.867),
                  (hx-head_width*.29,.829),(hx-.014,.804),(hx-.009,floor+.003),
                  (hx-head_width*.61,.793),(hx-head_width*.79,.828)],tint(skin,shadow,.39),soften=2)
            eyes=[hx-head_width*.44,hx+head_width*.41]
        if scale>=31:
            for i,u in enumerate(eyes):
                sg=side if side else (1. if i==0 else -1.)
                vel=.866 + lid*.006
                rx=.019 if side else .018
                dip=.007+brow*.0045
                poly([(u-rx*1.20,vel+.007),(u-rx*.65,vel+.014),
                      (u+rx*.64,vel+.014-dip*sg),(u+rx*1.09,vel+.005-dip*sg),
                      (u+rx*.58,vel-.017),(u-rx*.57,vel-.022)],shadow,soften=2)
                line([(u-rx*.84,vel+.004),(u-rx*.38,vel-.013),(u+rx*.39,vel-.015),(u+rx*.82,vel-.009)],
                     tint(skin,shadow,.43),.0025)
                if g['brows']!='absent':
                    pin=.003 if g['brows']=='level' else .009
                    line([(u-rx*.98,vel+.022+sg*pin*brow),
                          (u,vel+.025),(u+rx*.89,vel+.021-sg*pin*(.58+brow))],hair,.0042)
                eh=max(.0024,(.0050+lid*.0051))
                if g['eyes']=='veiled':
                    line([(u-rx*.65,vel-.001),(u,vel-.005),(u+rx*.57,vel-.001)],hair,.0045)
                else:
                    low=g['eyes']=='sunken'
                    iris=tint(eye,shadow,.32 if low else .10)
                    poly([(u-rx*.71,vel),(u-rx*.12,vel+eh),
                          (u+rx*.70,vel+.002),(u+rx*.32,vel-eh),(u-rx*.36,vel-eh)],iris,soften=1)
                    if low:
                        oval(u+sg*.0020,vel,.0040*(1+lid*.15),max(.0020,eh*.89),hair)
            if not side:
                line([(hx+.004,.866),(hx-.006,.840),(hx+.004,.833)],tint(skin,shadow,.77),.0029)
            if not side:
                poly([(hx-head_width*.82,.824),(hx-head_width*.42,.819),(hx-.016,.800),
                      (hx-head_width*.48,.795),(hx-head_width*.70,.808)],tint(skin,shadow,.23),soften=2)
                poly([(hx+head_width*.80,.833),(hx+head_width*.62,.824),(hx+.017,.804),
                      (hx+head_width*.54,.808)],tint(skin,shadow,.27),soften=2)
            mx=hx+side*.025
            my=.808 if g['jaw']!='long' else .802
            lip=tint(shadow,hair,.57)
            if g['mouth']=='hollow':
                ww=.011+max(0,mouth)*.005
                oval(mx,my,ww,.006+max(0,mouth)*.008,lip)
            elif g['mouth']=='downturned':
                line([(mx-.014,my-.006),(mx-.004,my+.001+mouth*.002),
                      (mx+.005,my+.001),(mx+.013,my-.006)],lip,.0041)
            else:
                line([(mx-.013,my),(mx-.003,my-.001),
                      (mx+.011,my-.001+mouth*.004)],lip,.0040)
        if bound:
            # Different hood aperture sizes visibly frame the same chosen skull.
            inset={'open':.91,'half':.73,'narrow':.53}[g['cover']]
            for sig in (-1,1):
                u=hx+sig*head_width*inset
                fill=tint(cloth,cloth_dark,.34 if sig<0 else .50)
                poly([(u,.918),(hx+sig*head_width*1.10,.927),
                      (hx+sig*head_width*1.20,.878),(hx+sig*head_width*.95,.814),
                      (hx+sig*head_width*.63,.777),(hx+sig*head_width*.35,.758),
                      (hx+sig*head_width*(inset-.10),.814),(u,.877)],fill,fold,.0021,2)
            line([(hx-head_width*.94,.922),(hx-.012,.937),(hx+head_width*.83,.927)],cloth,.005)
        else:
            sweep={'open':.30,'half':.05,'narrow':-.38}[g['cover']]
            # Keep a part and an exposed cheek without painting human eyebrows over hair.
            sg=side or 1.
            poly([(hx-sg*head_width*.89,.892),(hx-sg*head_width*.69,.926),
                  (hx-sg*head_width*.13,.947),(hx+sg*head_width*.79,.934),
                  (hx+sg*head_width*1.16,.899),(hx+sg*head_width*.97+wave*.30,.805),
                  (hx+sg*head_width*.71+wave*.54,.687),
                  (hx+sg*head_width*.43+wave*.50,.734),(hx+sg*head_width*(sweep+.16),.816),
                  (hx+sg*head_width*sweep,.861),(hx-sg*head_width*.25,.909)],hair,soften=1)
            line([(hx-sg*head_width*.13,.938),(hx+sg*head_width*.59,.910),
                  (hx+sg*head_width*.69+wave*.32,.823),(hx+sg*head_width*.55+wave*.51,.755)],
                 tint(hair,cloth,.30),.0036)
            line([(hx+sg*head_width*.73,.918),(hx+sg*head_width*.84,.859),
                  (hx+sg*head_width*.82+wave*.45,.771),(hx+sg*head_width*.71+wave*.62,.714)],
                 tint(hair,cloth,.18),.0030)
    return _finish(tile,x0,y0,x1,y1,image,pal,actor,apparition,sprite,haze,ink)


def _finish(tile,x0,y0,x1,y1,image,pal,actor,apparition,sprite,haze,ink):
    tile=tile.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS)
    if apparition:
        fragment,gain=apparition
        alpha=tile.getchannel('A')
        if fragment:
            alpha=fragment_mask(alpha,fragment)
            if actor.get('apparition',{}).get('soft_glimpse',False):
                alpha=alpha.filter(ImageFilter.GaussianBlur(min(4.,max(1.15,tile.height*.010))))
            # This is the actual morphed outline; its color is uniform, so eyes,
            # cloth folds, and face are unavailable at every framing distance.
            shade=tint(haze,(111,117,126),.29) if pal.get('night') else tint(haze,ink,.48)
            tile=Image.new('RGBA',tile.size,(*shade,255))
        if gain<1:
            alpha=alpha.point([round(v*gain) for v in range(256)])
        tile.putalpha(alpha)
    if sprite:
        return tile,(x0,y0)
    image.paste(tile,(x0,y0),tile)


def fragment_mask(alpha, mode):
    if mode=='distant':
        return alpha
    box=alpha.getbbox()
    if box is None:return alpha
    x0,y0,x1,y1=box
    w,h=alpha.size
    if mode=='hem':
        trace=Image.new('L',(1,h))
        start=y0+(y1-y0)*.65; soft=max(1.,(y1-y0)*.10)
        trace.putdata([round(255*clamp((j-start)/soft)) for j in range(h)])
        gate=trace.resize((w,h),Image.Resampling.NEAREST)
    else:
        trace=Image.new('L',(w,1))
        extent=x1-x0
        soft=max(1.,extent*.13)
        boundary=x0+extent*(.48 if mode=='edge_left' else .52)
        trace.putdata([round(255*clamp((boundary-j if mode=='edge_left' else j-boundary)/soft))
                       for j in range(w)])
        gate=trace.resize((w,h),Image.Resampling.NEAREST)
    return ImageChops.multiply(alpha,gate)
