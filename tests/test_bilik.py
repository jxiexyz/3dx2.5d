import math
from copy import deepcopy
from unittest import TestCase
from PIL import Image,ImageChops,ImageDraw
from examples.bilik_story import CAST,plots,world
from kampung import bilik,bilik_art
from kampung.camera import Camera
from kampung.model import validate
from kampung.render import Renderer
from kampung.stilt_stage import checks
from kampung.world import World

def sample_shot(palette='rimba_day',x=0,y=1.9,z=6.8,look=(0.,1.51,13.)):
    q=deepcopy(plots()[0]);q['palette']=palette;q['camera']=[dict(t=0.,eye=[x,y,z],look=list(look),lens=.47)]
    q['actors']=[];q['captions']=[]
    return q

def still(world_data,shot):
    project=dict(width=270,height=480,palette='rimba_day',captions='off')
    return Renderer(project,{'sita':CAST[0]},{world_data['id']:world_data}).frame(shot,0.,0.)

def inverse(c,mat,x,y,pitch):
    a,b,d,e,f,g,u,v=mat
    scale=u*x+v*y+1
    return ((a*x+b*y+d)/scale*pitch/bilik_art.TEXELS,
            (e*x+f*y+g)/scale*pitch/bilik_art.TEXELS)

class BilikTests(TestCase):
    def test_real_schema_and_reusable_dimensions_rotated_in_world(self):
        src=world();host=src['objects'][0]
        validate('worlds',[src]);checks(src['objects'])
        host['yaw']=27.
        del src['dressing']
        d=World(src).decks[0]
        self.assertAlmostEqual(d.support(d.point(0,0,0)[::2]),.72)
        treads=[d.support(d.point(0,0,d.base+(j+.61)*d.run/d.steps)[::2]) for j in range(d.steps)]
        self.assertEqual([round(v,2) for v in treads],[.18,.36,.54,.72])
        self.assertIsNone(d.support(d.point(d.hw+.21,0,0)[::2]))
        old=deepcopy(src);old['objects'][0]['kind']='stilt_house'
        with self.assertRaisesRegex(ValueError,'bilik'):
            validate('worlds',[old])
        host.pop('bilik')
        with self.assertRaisesRegex(ValueError,'bilik.*required'):
            validate('worlds',[src])

    def test_solids_plus_apertures_cover_each_wall_without_unplanned_holes(self):
        d=World(world()).decks[0]
        for side in bilik.SIDES:
            panels,holes=bilik_art.layout(d,side)
            area=sum((b-a)*(hi-lo) for a,b,lo,hi in panels)
            for o in holes:area+=o.width*(o.top-o.bottom)
            self.assertAlmostEqual(area,bilik.width(d,side)*d.height)
        wrong=world()
        hole=wrong['objects'][0]['bilik']['windows'][0]
        hole.update(side='front',center=0.,width=.8)
        with self.assertRaisesRegex(ValueError,'overlap'):
            checks(wrong['objects'])
        hole.update(side='right',center=2.01)
        with self.assertRaisesRegex(ValueError,'corner'):
            checks(wrong['objects'])

    def test_walking_stairs_door_and_optical_clearance(self):
        src=world(); good=World(src)
        act=deepcopy(plots()[2]); bilik.check_shot(good,act,{'sita':CAST[0]})
        shut=deepcopy(src);shut['objects'][0]['bilik']['door']='closed'
        closed=World(shut)
        with self.assertRaisesRegex(ValueError,'closed door'):
            bilik.check_shot(closed,act,{'sita':CAST[0]})
        act['actors']=[]
        act['camera']=[dict(t=0.,eye=[0.,1.67,10.28]),dict(t=1.3,eye=[0.,1.67,11.59])]
        bilik.check_shot(good,act,{})
        with self.assertRaisesRegex(ValueError,'camera crosses a wall'):
            bilik.check_shot(closed,act,{})
        act['camera']=[dict(t=0.,eye=[0.,.735,12.68])]
        with self.assertRaisesRegex(ValueError,'floor/ceiling'):
            bilik.check_shot(closed,act,{})

    def test_opaque_on_all_sides_except_actual_opening_in_render(self):
        src=world();src.pop('dressing')
        config=src['objects'][0]['bilik'];config['door']='closed'
        for window in config['windows']:window['state']='shuttered'
        addition=dict(id='papan_di_luar',kind='authored',at=[-1.19,17.6],
                      parts=[dict(id='kontras',kind='box',color='#249c91',points=[[-1.64,0,-.19],[1.64,3.3,.15]])])
        q=sample_shot(x=-.92,y=1.91,z=11.50,look=(-1.19,1.9,15.11))
        new=deepcopy(src);new['objects'].append(addition)
        self.assertIsNone(ImageChops.difference(still(src,q),still(new,q)).getbbox())
        config['windows'][1]['state']='open'
        new=deepcopy(src);new['objects'].append(addition)
        delta=ImageChops.difference(still(src,q),still(new,q))
        self.assertIsNotNone(delta.getbbox())
        d=World(src).decks[0]; c=Camera.at(270,480,q['camera'],0.)
        h=bilik.openings(d)[2]
        shape=c.polygon(bilik.rectangle(d,h.side,*h.spans,h.bottom,h.top))
        allow=Image.new('1',delta.size);ImageDraw.Draw(allow).polygon(shape,fill=1)
        self.assertIsNone(Image.composite(Image.new('RGB',delta.size),delta,allow).getbbox())

    def test_exterior_can_only_see_actor_through_real_open_door(self):
        src=world();src.pop('dressing')
        q=sample_shot('rimba_day',x=.05)
        q['actors']=[dict(id='sita',path=[dict(t=0.,at=[.04,11.74])],
                         heading=-180.,acting=[dict(t=0.,act='idle',face='front')])]
        no_actor=deepcopy(q);no_actor['actors']=[]
        src['objects'][0]['bilik']['door']='closed'
        self.assertIsNone(ImageChops.difference(still(src,q),still(src,no_actor)).getbbox())
        src['objects'][0]['bilik']['door']='open'
        a=still(src,q); delta=ImageChops.difference(a,still(src,no_actor))
        self.assertIsNotNone(delta.getbbox())
        d=World(src).decks[0]; c=Camera.at(270,480,q['camera'],0.)
        poly=bilik.glazing(d,c)
        self.assertEqual(len(poly),1)
        allow=Image.new('1',delta.size);ImageDraw.Draw(allow).polygon(poly[0],fill=1)
        self.assertIsNone(Image.composite(Image.new('RGB',delta.size),delta,allow).getbbox())

    def test_night_light_is_bounded_local_wall_pigment_not_a_hole(self):
        src=world();src['objects'][0]['bilik']['door']='closed';src.pop('dressing')
        q=sample_shot('rimba_night',x=1.26,y=1.7,z=8.18,look=(.83,1.64,11.31))
        off=deepcopy(src);off['objects'][0]['bilik']['light_seep']=0.
        delta=ImageChops.difference(still(src,q),still(off,q))
        self.assertIsNotNone(delta.getbbox())
        self.assertLessEqual(max(e[1] for e in delta.getextrema()),20)
        d=World(src).decks[0];c=Camera.at(270,480,q['camera'],0.)
        area=c.polygon(bilik.rectangle(d,'front',.34,1.90,.36,1.76))
        allow=Image.new('1',delta.size);ImageDraw.Draw(allow).polygon(area,fill=1)
        self.assertIsNone(Image.composite(Image.new('RGB',delta.size),delta,allow).getbbox())
        q['palette']='rimba_day'
        self.assertIsNone(ImageChops.difference(still(src,q),still(off,q)).getbbox())

    def test_weave_has_metric_world_coordinates_and_fades_before_aliasing(self):
        src=world();deck=World(src).decks[0];pitch=src['objects'][0]['bilik']['pitch']
        for x in (-.14,.32):
            a=Camera(600,1068,(x,1.73,6.7),(0.,1.62,12.7),.54,.47)
            mat=bilik_art._warp_matrix(deck,'front',a,pitch,0,0)
            for u,v in ((-1.6,1.1),(.43,.845),(1.2,.51)):
                sx,sy=a.point(bilik.p(deck,'front',u,v))
                X,Y=inverse(a,mat,sx,sy,pitch)
                self.assertAlmostEqual(X-deck.hw,u)
                self.assertAlmostEqual(Y,v)
        self.assertEqual(bilik_art.lod(2.),0.)
        self.assertEqual(bilik_art.lod(9.),1.)
        self.assertLess(bilik_art.lod(3.),bilik_art.lod(5.))

    def test_travel_has_real_support_across_both_shots(self):
        from kampung.character_art import joints
        w=World(world())
        count=0
        for q in plots()[2:4]:
            a=q['actors'][0]
            for k in range(24):
                t=q['duration']*k/24;c=Camera.at(1080,1920,q['camera'],t)
                p,_,_=joints(w,CAST[0],a,t,c)
                for foot,y,hold in zip(p['feet'],p['heel_y'],p['planted']):
                    if hold:
                        self.assertAlmostEqual(y,w.path_support(foot[::2]),places=5)
                        count+=1
        self.assertGreater(count,50)
