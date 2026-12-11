# Hybrid Environment Studio

Use **worlds[].environment** to build a new location instead of painting an
overlay or decorating a single shot. It is an opt-in Three.js builder.
Pillow and existing Hybrid worlds without this block use their prior
rendering, packing and authoring path. This is a metric illustrated style,
not photorealistic landscaping or a terrain-physics simulator. No model
can decide how an Indonesian place should look based on its name alone.

## Shape the land, water and travel together

1. Make a measured sketch for the foreground, activity zone, distant layers
   and a true reverse. Mark the start, exit, working threshold and the
   places where terrain actually rises. Keep 90% of the story design in
   these choices before adding tiny details.
2. Use **environment.sculpt** to compile the normal grade-checked triangulated
   terrain from **bounds** [min XZ, max XZ], **spacing**, **level**, **slope**
   [x grade,z grade], a low broad **relief** and optional measured **forms**
   (each takes **at**, two **radii**, and a signed **rise** in metres).
   Do not author this together with **landform.terrain**: the real renderer,
   grass, shared actor feet and route grade all use one terrain. This tool
   builds a supported ground, not a fractal photocopy. A localized hill
   shape should belong to the place. Terrain cells must be at least 0.40 m
   wide, at most 96 cells per axis, with bounded grade.
3. Lay a continuous authored **paths** route, preferably **worn** where it
   has actual bare worn dirt. Set width and times sensibly; bends should
   naturally leave frame or join somewhere real. Actor paths on these sets
   use **contact: terrain**. Root actors at dry locations; nothing walks on
   water unless it's on an authored supported bridge where appropriate.
4. If the story needs a **solokan**, author the ordinary **landform.water**
   river sections, level, flow and reflection. The sculpt will excavate
   under its actual boundary into a known lower bed (**channel_depth**)
   and ease through a measured shoulder (**channel_bank**); it does not
   calculate irrigation or erosion. Link the dry travel above it or use
   the existing real [bridge](river-lake-mountain.md). Authors can omit water
   entirely in a dry neighborhood. The actual creek uses the existing
   reflected geometry and animated flow.
5. For **paddies**, author individual convex outlines, absolute water
   **level**, optional bed **depth**, row **heading**, plant **spacing**,
   **height**, **color**, and **seed**. Each terrace has a separate basin,
   a real earthen edge profile and transparent-looking but opaque stylized
   water surface with a sky tint and animated ripples. Plant rows are
   aligned but not clones: vary individual hue, height, slight row spacing,
   and growth gaps. Keep wider dry paths between fields, separate fields
   from open channels, and leave props/foundations off water. Paddy surfaces
   do not reflect full scene geometry; the solokan can. There is no crop
   growth cycle, universal stepped-stone physics, wading or moving shore.

## Plant shaped volumes that belong

Use **groves** only in explicit zones. Supply **id**, **at**, **radii**,
**count** (attempted capacity), **species**, and a height range. **bamboo**
has its own culms and narrow leaves, **banana** has broad folded fronds,
and **broadleaf** uses rooted trunks, bending limbs, nested crowns and
authored size variation. Mix these with existing large brown rooted trees,
grass clumps, fences and individually designed assets. Seed is stable in
the world, height/rotation/hue change per plant, and roots have measured
place exclusion. Actual capacity may be below the requested count when
paths, footprints, paved/wet areas or **exclude** convex polygons take
space; a completely obstructed zone fails. Ground cover is still the
[ground kit](three_ground.md), not automatic grass everywhere. A few plants
should punctuate the frame and give actual parallax; not every soil patch,
road or lived-in place needs an overhead tree.

For a settlement use distinct real [neighborhood shells and approach
geometry](village_reveal.md), not a single house under the word dusun. In
a paddy shot, the raised path and water layout explain the location even
with no nearby house. Controlled counts and distances preserve portrait
legibility; match the opposite camera and leave a route clear rather than
shoehorn every backdrop to include houses or even the same flora.

## Build a directed look

Use [explicit material direction](environment-materials.md) when wall, soil, timber,
roof and prop families need better separation. Review actual color and grayscale before approval.

- Set **look.yaw** and **elevation** in degrees, **key**, **fill** and
  **warmth** to a motivated sky/source. **shadows** uses a native directional
  shadow map over an authored **shadow_center** and **shadow_size**; move the
  box to the activity zone, not the whole landscape. Real rigid mesh
  surfaces cast/receive the shadow in that area. Ground materials receive it,
  vegetation silhouettes cast it; wind alters visible leaves but its shadow
  silhouettes use the base geometry. This is one controlled light, not GI,
  path tracing or an atmospheric shadow simulation.
- **contact** is bounded world-space soft occlusion near roots and
  foundations. It is an approximation, not full reflective/image-space AO.
  The broad, derivative-filtered **material** shading uses world coordinates,
  with separate face behavior on vertical versus horizontal surfaces.
  The original palette, texture-free shape language, roof/cloth/stage
  materials and final grade are retained. Avoid creating deliberate noise,
  posterization or very contrasty shading simply because a knob permits it.
- **fog** is [near,far] distance in metres; **drift** slowly modulates its
  distance across the world clock. It is atmospheric aerial perspective
  (not advecting volumetric density). **horizon:"authored"** disables the
  fallback sky hills, so stage actual *setting.ridges* for the viewed
  directions and leave useful elevation/contrast between layers. The
  unshaded renderer remains the control without **look**. Use distinct real
  front/mid/far geometry for occlusion and parallax, rather than relying on
  atmosphere to hide broken roads.
- The illustrated characters are unchanged rigs at actual terrain/foot
  depth. Their projected paint receives the same distance haze and a gentle
  bounded warmth, with existing foot contact shadows. They do not become
  volumetric meshes or receive the directional shadow map on their painted
  limbs. Nearby practical light uses the existing boundary. Check the
  final legible palette against the same actor on sunlit/shadowed terrain.

The "enhanced" and "unlit" examples share selected geometry, style, shots,
actor path and clock. Their difference is the new lighting, shadow/material
finish and authored-horizon control, **not an A/B of geometry or camera**.
These are two intentionally different layout studies, not templates:

    python main.py init --episode outdoor_study --renderer threejs
    python -m examples.environment_studio --episode outdoor_study --mode enhanced
    python main.py plan --episode outdoor_study
    python main.py review --episode outdoor_study
    python main.py contact-sheet --episode outdoor_study --proof
    python main.py contact-sheet --episode outdoor_study --proof --verify

For the paired lighting view use **--mode unlit** in a different initialized
episode. For a real story use the ordinary managed approval and review.
Cover the whole layout in a wide, and use the medium/low angle to see what
physically contacts, what occludes, and what remains readable at portrait
phone size. Position or motion can still expose an underdeveloped edge;
inspect the matched low/reverse instead of relying on a crop or technical
pass. Water, wind and footing in motion need playback, not just one still.
