# Design a Kampung Senja character

For a new illustrated production choose [Manhwa V8](manhwa-v8.md). Existing authored character versions retain their earlier art.

Start with role and scale. To distinguish two people in one wide, choose at least two distance-readable cues such as hair silhouette, clothing cut or a color accent. Do not rely on tiny motifs. Keep skin, clothing and hair colors consistent across all views.

| `cast.json` field | Rendered behavior |
|---|---|
| `id, name` | Unique blocking/camera ID; display name on the design sheet. |
| `height` | Height in **meters**, .73–2.22. Compare with doors, seats, steps and other cast. Do not resize the model to fix a camera. |
| `build` | Illustrated width, .68–1.28. It does not change height or support position. |
| `rig` | `illustrated` enables updated artwork; `legacy` or omission retains the older renderer. Init supplies one illustrated sample. *Pelita* uses two; existing episodes retain their selection. |
| `face_shape` | Illustrated choices include `oval`, `round`, `tapered`, and `square`; shape the face/jaw rather than reconstructing a face from a photo. |
| `hair` | `crop`, `tie`, `long`; illustrated also accepts `scarf`, `short_part`, `short_wave`. Use `hair_color`. An omitted `scarf_color` inherits the shirt. |
| `skin, shirt, bottom, hair_color, shoe` | RGB hex; `shoe` is optional. The scene palette lights the material but does not change cast data. |
| `garment`, `pattern` | `skirt/trousers/shorts`; `plain/dots`, plus `weave` on illustrated. Clothing remains joint-bound. Do not add random details. |
| `parts` | Optional polygon/ellipse accents on `head`, `torso`, `hip`, `near_hand`, `far_hand`, with offsets as fractions of height. An accessory does not change anatomy or add prop contact. |

See `schemas/cast.schema.json` for the full contract. Copy one preset from `configs/character-presets.json`, add unique `id` and `name`, and customize what serves the new role. These are starting proportions/palettes, not required characters. Specify illustrated `face_shape`, `hair`, and `garment` explicitly. Do not put illustrated-only fields in legacy casts.

    python main.py init --episode tokoh_baru
    # Edit cast.json. The starter uses the ID sari.
    python main.py design --episode tokoh_baru --character sari --palette rimba_day
    python main.py design --episode tokoh_baru --character sari --palette rimba_night --compare

`design` can run before treatment is finished. It writes `build/design/ID.jpg` plus JSON with height, palette, action/timing, and panel-frame hashes. Sheets use the production renderer: four idle views plus walk, point, sit and recline. Compare holds camera, pose and height consistent; legacy substitutes `plain` for `weave` and `long` for `scarf`.

Check face/hairline, colors, posture, garment length, shoes and one identifying cue in all views. Eyes should not appear on the back. Inspect elbows/hands while pointing, knees/ankles while walking, and at the edge of seats/beds. Judge scale in the set and check camera distance before changing height.

Illustrated `face` is an initial hint, not a mid-shot head switch. Use [world heading, small glances and full turns](arah-dan-lirikan-karakter.md). Eyelines and contacts rely on staging and supported poses, not a universal object detector or collision solver. A near-plane limb cut needs restaging. See [manual visemes and NPC blueprints](dialog-dan-npc.md).

Finish with plan, review, stills/proxy, and playback through transitions; sheets do not prove all collision, garment or scale issues. *Pelita* changed cast/facing/pose only; the world, camera, dialogue, light and audio stayed fixed in matched samples. `short_part` and `short_wave` differ at temples and nape. `face_shape:"square"` or `brow_shape:"straight"` is a design option for anyone, not a gender requirement.
