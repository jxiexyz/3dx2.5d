# Clean finishing across Kampung Senja

`magrib`, `late_dusk`, `rimba_day`, and `rimba_night` add no digital grain. This applies to old and new episodes rendered by this version, not just bilik or an export preset. Skies keep their gradients, materials remain distinct, and distance stays readable. Do not switch daylight to a night palette for sharpness.

- **Night:** preserve navy and blue-gray, amber lamps, local glow, and vignetting. The base `rimba_night` colors are unchanged; only digital grain was removed.
- **Day:** keep a bright sky, quiet forest, and warm wood/bamboo without a uniform yellow veil. Leaf accents and microfibers are restrained. The main weave stays on the wall plane; fine fibers soften before the weave itself at distance or a grazing angle.
- **Magrib / Late Dusk:** the original dusk colors remain; only digital grain was removed.
- There is no sharpen, global blur, video denoising, camera effect, weave redesign, or upscale. Live-action footage, ornament, material colors and imported sound remain episode decisions.

In `configs/palettes.json`, `leaf_mottle` sets Rimba leaf-accent intensity. `mist_strength` scales light fog when the world uses `atmosphere.mist`. `weave_fiber` sets allowable bilik microfibers for that palette; `bilik.pitch` is the actual weave scale. Use the preset first, and fix camera, light, and contrast before creating a palette variation.

1. Inspect stills and proxies, then watch the native 1080×1920 master. `validate --decode` checks format and integrity, not taste.
2. Watch moving frames, not just a still. Check skies, ceilings, wall lines, frames, leaf tips, and clothing during a slow move; avoid crawling noise without removing meaningful texture.
3. Keep the intended contrast and focal point. Deliberate darkness does not call for grain; a sharp edge does not call for a sharpening halo.

[The bilik example](rumah-bilik.md) exercises daylight, night and interior shots with the same geography and blocking.
