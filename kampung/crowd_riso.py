"""Kampung Riso style for the bounded background atlas.

Two source figures supply the vector pieces. The six approved profiles are
intentional variations, not six independently authored bodies or foreground rigs.
"""
from . import kampung_riso as source
from .style import colour, tint

VERSION = source.VERSION
# model, build, jaw, shirt, trousers, hair, accent, scalp, hair length, lid, brow
PROFILES = (
    ('rana',1.12,'square','#817c55','#423d3a','#282623','#495956',.74,1.,.88,'straight'),
    ('rana',.88,'tapered','#798d8b','#45484b','#2b2020','#536345',.56,1.,1.16,'arched'),
    ('ika',1.045,'round','#ac8973','#494847','#2a2222','#566b58',1.,.75,1.03,'arched'),
    ('ika',.94,'oval','#788971','#414653','#352a25','#805c54',1.,.98,.90,'straight'),
    ('rana',1.025,'square','#ac9b80','#49484c','#77706b','#665e55',.46,1.,.76,'straight'),
    ('ika',.87,'tapered','#887e9a','#45403e','#2c2425','#615d78',1.,.89,1.13,'arched'),
)
HAIR = {'crop':'rana','short_part':'rana','short_wave':'rana','long':'ika'}


def check_look(look, label):
    if (look.get('wardrobe') or look.get('garment','trousers')!='trousers'
            or look.get('pattern','plain')!='plain'
            or ('hair' in look and look['hair'] not in HAIR)):
        raise ValueError(f'{label}: Kampung Riso extras support short/loose hair, plain shirts, and trousers; '
                         'select art: legacy for headwear, scarf/tie, separate layers, patterns, skirts, or shorts')


def design(base,index,wardrobe,look,stock_shirt):
    """Apply explicit look colors last and keep anatomy, gait and world scale."""
    k,build,jaw,shirt,pant,hair,accent,scalp,length,lid,brow=PROFILES[index]
    if h:=look.get('hair'):
        next_model=HAIR[h]
        scalp={'crop':.46,'short_part':.65,'short_wave':.89,'long':1.}[h]
        if next_model!=k:length=.89 if next_model=='ika' else 1.
        k=next_model
    if wardrobe!='village':shirt='#%02x%02x%02x' % tint(shirt,stock_shirt,.46)
    shirt=look.get('shirt',shirt)
    pant=look.get('bottom',pant)
    shoe=look.get('shoe','#4f4742')
    base.update(build=build,hair='long' if k=='ika' else 'crop',garment='trousers',
                face_shape=look.get('face_shape',jaw),brow_shape=brow,hair_color=hair,shirt=shirt,
                bottom=pant,shoe=shoe,pattern='plain',
                illustration=dict(version=VERSION,model=k,loose_length=length,
                                  hair_motion=.29 if k=='ika' else 0.,
                                  palette=dict(skin_base=base['skin'],shirt_base=shirt,
                                               pants=pant,hair=hair,shoe=shoe)),
                _riso_extra=dict(accent=accent,scalp=scalp,lid=lid,variant=index))
    return base


class ExtraRig(source.Rig):
    def __init__(self,world,design,*args,**kwargs):
        super().__init__(world,design,*args,**kwargs)
        self.extra=design['_riso_extra']

    def point(self,g,src,idx=None,face_feature='',mouth=None):
        a=self.extra
        if g in ('head','hair-front','hair-back'):
            q=src.copy()
            y=q[:,1]; x=q[:,0]
            if self.name=='rana' and (g=='hair-front' or (g=='head' and self.head_key=='back')):
                ridge=37 if self.head_key=='side' else 33
                # The rest of the head and hairline remain fixed.
                q[:,1]=y.clip(ridge,None)+(y-ridge).clip(None,0.)*a['scalp']
            elif face_feature in ('pupil','lid','brow'):
                eye_y={'pupil':70.7,'lid':65.,'brow':55.}[face_feature]
                q[:,1]=eye_y+(y-eye_y)*a['lid']
                hx=100. if self.head_key=='front' else 120.
                q[:,0]=hx+(x-hx)*(1.+.038*(a['variant']%3-1))
            src=q
        return super().point(g,src,idx,face_feature,mouth)

    def style(self,g,shade=1.,flip_right=False):
        original=super().style(g,shade,flip_right)
        a=self.extra
        def color(op,entry):
            if op.feature=='plaster' or (a['variant'] in (1,4) and g.startswith('sarung')):return 'none'
            if a['variant'] in (3,4) and g=='torso':
                lo=op.points.min(axis=0);hi=op.points.max(axis=0)
                if lo[1]>141. and hi[0]-lo[0]<5.:return 'none'
            if entry in ('#D2382C','#8E1F17') and not g.startswith('feet'):
                if g in ('hair-front','head') and a['variant'] in (2,3):return 'none'
                gain=shade*(.69 if entry=='#8E1F17' else 1.)
                return '#%02x%02x%02x' % tuple(round(v*gain) for v in colour(a['accent']))
            return original(op,entry)
        return color


def draw_reference(*args,**kwargs):
    source.draw_reference(*args,**kwargs,rig_type=ExtraRig)
