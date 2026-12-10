import numpy as np
from unittest import TestCase
from PIL import Image,ImageDraw
from examples.bilik_story import world,plots
from kampung import bilik_art,rimba_look
from kampung.render import Renderer
from kampung.style import ROOT,grade,json_read,palette,vignette_mask

class CleanStyleTests(TestCase):
    def test_all_four_presets_have_no_mandatory_artificial_grain(self):
        for name in json_read(ROOT/'configs/palettes.json'):
            with self.subTest(palette=name):
                p=palette(name)
                self.assertNotIn('grain',p)
                original=Image.new('RGB',(113,201),(151,128,96))
                actual=np.array(grade(original,p))
                expected=np.clip(np.array(original,np.float32)*(1-vignette_mask(113,201)*p['vignette'])[:,:,None],
                                 0,255).astype('uint8')
                self.assertTrue(np.array_equal(actual,expected))

    def test_grade_cannot_blur_or_sharpen_edges(self):
        a=Image.new('RGB',(64,102),(255,180,160)); d=ImageDraw.Draw(a)
        d.rectangle((32,0,63,101),fill=(40,90,200))
        p=palette('rimba_day');p['vignette']=0
        result=grade(a,p)
        self.assertEqual(a.tobytes(),result.tobytes())
        self.assertEqual(result.getpixel((31,48)),(255,180,160))
        self.assertEqual(result.getpixel((32,48)),(40,90,200))

    def test_bilik_day_restrains_fibre_without_erasing_interlaced_strips(self):
        base=(170,143,108)
        full=np.asarray(bilik_art._tile(base,.81,0,1.),dtype=np.int16)
        dec=np.asarray(bilik_art._tile(base,.81,0,.30),dtype=np.int16)
        no=np.asarray(bilik_art._tile(base,.81,0,0.),dtype=np.int16)
        self.assertGreater(np.mean(abs(full-no)),np.mean(abs(dec-no)))
        # Paint boundaries and overlapping bands still have contrast.
        self.assertGreater(float(dec.max()-dec.min()),35)
        self.assertTrue(np.array_equal(dec[0:14,1:3],full[0:14,1:3]))
        self.assertGreater(np.max(abs(dec-no)),0)

    def test_foliage_outline_preserved_when_painted_micro_accents_recede(self):
        p=palette('rimba_day'); base=(61,90,65)
        standard=Image.new('RGB',(187,237))
        clean=standard.copy()
        rimba_look.canopy_cluster(ImageDraw.Draw(standard),dict(p,leaf_mottle=1.),
                                  101,109,69,base,2,True,0.)
        rimba_look.canopy_cluster(ImageDraw.Draw(clean),p,101,109,69,base,2,True,0.)
        a=np.array(standard);b=np.array(clean)
        self.assertTrue(np.array_equal(a.any(axis=-1),b.any(axis=-1)))
        self.assertLess(b.max(),a.max())

    def test_full_render_keeps_day_and_night_distinct_and_projection_intact(self):
        w=world(); r=Renderer({'width':270,'height':480,'palette':'rimba_day','captions':'off'},
                              {},{w['id']:w})
        q=plots()[0]
        pm=r.frame(q,0.,0.)
        q['palette']='rimba_night'
        am=r.frame(q,0.,0.)
        self.assertEqual(pm.size,am.size)
        self.assertGreater(np.array(pm.crop((90,0,180,70))).mean(),
                           2*np.array(am.crop((90,0,180,70))).mean())
        # The palette does not change window, deck, or motion support coordinates.
        deck=r.worlds[w['id']].decks[0]
        self.assertAlmostEqual(deck.support(deck.point(0,0,0)[::2]),.72)
