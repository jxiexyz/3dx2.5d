"""Deterministic illustration strips for a fictional phone prop.

This is frame-addressed image animation. No user input, random outcome,
wagering, winnings, network, or connection to a live service.
"""
import math
from PIL import Image,ImageDraw
from .captions import font
from .motion import clamp

SYMBOLS=('leaf','star','diamond','moon','plum','drop','bell','stripe')

def position(column,age):
    if not column['cells']:
        return float(column['start'])
    u=clamp(age/column['stop'])
    # Ease into motion, cruise, then gently brake into the explicitly
    # authored final cell. Constant position outside the motion window.
    ramp=.15
    if u<ramp:
        area=u*u/(2*ramp)
    elif u>1-ramp:
        area=1-ramp-(1-u)**2/(2*ramp)
    else:
        area=u-ramp/2
    return column['start']+column['cells']*area/(1-ramp)

def verify(columns,label):
    for col in columns:
        if col['start']>=len(col['strip']):
            raise ValueError(f'{label}: start index is outside its picture strip')
        if col['cells']==0:
            if col['stop']!=0:raise ValueError(f'{label}: a still column must use stop: 0')
        elif not .34<=col['stop']<=4. or not 2<=col['cells']/col['stop']<=20:
            raise ValueError(f'{label}: moving columns need a readable 2–20 cells/s and a stop between 0.34 and 4 s')
    return max(c['stop'] for c in columns)

def _icon(d,x,y,s,shape):
    c={'leaf':'#8ba76e','star':'#d2ae62','diamond':'#93bcc8','moon':'#d8bf91',
       'plum':'#c87777','drop':'#85a0be','bell':'#c9a971','stripe':'#8a9cba'}[shape]
    def poly(rows):
        d.polygon([(x+s*a,y+s*b) for a,b in rows],fill=c)
    if shape=='leaf':
        poly([(-.62,.52),(-.57,-.19),(-.08,-.64),(.62,-.52),(.55,.2),(.14,.48)])
        d.line((x-s*.49,y+s*.5,x+s*.44,y-s*.36),fill='#4e684e',width=max(1,round(s*.13)))
    elif shape=='star':
        poly([((1. if i%2==0 else .44)*math.cos(i*math.pi/5.-math.pi*.5)*.77,
               (1. if i%2==0 else .44)*math.sin(i*math.pi/5.-math.pi*.5)*.77) for i in range(10)])
    elif shape=='diamond':
        poly([(0,-.7),(.66,0),(0,.7),(-.66,0)])
    elif shape=='moon':
        poly([(.56,.38),(.17,.63),(-.24,.61),(-.58,.30),(-.68,-.10),(-.43,-.50),(-.07,-.67),
              (-.16,-.33),(-.03,.06),(.25,.34)])
    elif shape=='plum':
        d.ellipse((x-.56*s,y-.32*s,x+.55*s,y+.61*s),fill=c)
        d.arc((x-.12*s,y-.70*s,x+.49*s,y+.02*s),194,297,fill='#96ac78',width=max(1,round(s*.13)))
    elif shape=='drop':
        poly([(0,-.72),(.56,.10),(.49,.48),(.20,.66),(-.23,.66),(-.51,.44),(-.55,.09)])
    elif shape=='bell':
        poly([(-.68,.38),(-.43,.13),(-.37,-.34),(-.19,-.57),(.19,-.57),(.37,-.34),(.43,.13),(.68,.38)])
        d.ellipse((x-.20*s,y+.37*s,x+.2*s,y+.68*s),fill=c)
    else:
        for a in (-.4,0.,.4):
            d.line((x+s*(a-.25),y+.44*s,x+s*(a+.25),y-.44*s),fill=c,width=max(1,round(s*.16)))

def _line(d,mid,y,text,px,maxw,color):
    while px>5 and d.textlength(text,font=font(px))>maxw:px-=1
    d.text((mid,y),text,anchor='mt',font=font(px),fill=color)

def draw(face,page,age):
    """Replace the art inside the physical display only, not bezel or hand."""
    w,h=face.size
    d=ImageDraw.Draw(face)
    d.rounded_rectangle((0,0,w-1,h-1),radius=max(3,round(w*.085)),fill='#273335')
    mid=w*.5
    d.line((w*.41,h*.067,w*.59,h*.067),fill='#697876',width=max(1,round(w*.011)))
    _line(d,mid,h*.105,page['title'],round(w*.135),w*.85,'#e9d4ab')
    # Small fully clipped viewport for each moving picture strip.
    x0,y0=round(w*.104),round(h*.265)
    winw,winh=round(w*.238),round(h*.366)
    gap=round(w*.039)
    cell=winh/3.
    for i,col in enumerate(page['reels']['columns']):
        lane=Image.new('RGB',(winw,winh),'#1b2425')
        ink=ImageDraw.Draw(lane)
        pos=position(col,age)
        for j in range(math.floor(pos)-2,math.floor(pos)+4):
            yy=winh*.5+(j-pos)*cell
            ink.line((4,yy+cell*.5,winw-4,yy+cell*.5),fill='#354548',width=max(1,round(w*.0034)))
            _icon(ink,winw*.5,yy,min(cell,winw)*.43,col['strip'][j%len(col['strip'])])
        ink.rectangle((0,round(cell),winw-1,round(2*cell)),outline='#607172',width=max(1,round(w*.006)))
        mask=Image.new('L',(winw,winh));ImageDraw.Draw(mask).rounded_rectangle(
                (0,0,winw-1,winh-1),radius=max(2,round(w*.023)),fill=255)
        face.paste(lane,(x0+i*(winw+gap),y0),mask)
    a,*rest=page['body']
    tone=page['reels'].get('tone')
    if tone=='touch_label':
        d.rounded_rectangle((w*.23,h*.685,w*.77,h*.770),radius=max(3,round(w*.042)),
                            fill='#53645d',outline='#84948a',width=max(1,round(w*.005)))
    _line(d,mid,h*.701,a,round(w*.144),w*.86,'#f0a28f' if tone=='muted_red' else '#cbd2c3')
    if rest:_line(d,mid,h*.823,rest[0],round(w*.088),w*.83,'#b8bfad')
