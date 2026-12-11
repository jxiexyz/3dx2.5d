# KitKampung Hybrid Production Bible

This defines what a new film should keep, what it may invent, and what must be
checked before approval. See [Start Here](../START_HERE.md) for the actual CLI.

| Keep across productions | Decide from the particular story |
| --- | --- |
| Illustrated 2D actors, grounded in a dimensioned Three.js world. Same identity, outfit and prop ownership across angles. Use the available front/profile/rear drawings; blended transitions are not a new ¾ illustration or a 3D body. | New people, proportions, wardrobe, material, architecture, flora, atmosphere, time period, location, pace, genres and language. Reuse an established cast when continuity calls for it. |
| Native, sharp, clean 1080×1920, 9:16, square pixels. No artificial grain, border or gratuitous shake/roll. Camera moves when revealing useful geography, action or attention; intentional stillness and motivated cuts are valid. | Subject size, camera angle, a one-take move or stable cuts, daytime/dusk/night, title as motivated, signs, singular location or many places. No quota of moves, cuts, layers, colors, props or crowds. |
| Feet, routes, doorways, furniture and held objects share the same world scale. Real geometry provides depth, parallax, occlusion and meaningful light. Review contacts and scale in the picture. | Simpler graphics or extra visible detail where an activity/character needs it. A quiet house, a market, modern station or isolated path need different density and clues. |
| Story action and causal choices lead. Do not narrate an event or a sound before it happens or merely recap it. Separate external recordings, performance directions, clean caption text and timing. No kit TTS/ASR or provider calls. | A recurring narrator, mostly dialogue, silence, music and effects as appropriate; whose knowledge, viewpoint and word timing drive which scene. |

## Production order

1. **Story:** write audience promise, protagonist's want, change and cost. Decide
   what the audience witnesses and what narration adds, not just describes.
   Fix script logic and verify first experience before animating.
2. **Visual design:** cast scale and facing in the actual art; clear eye-line
   and prop grip; choose story-led location and palette; define an angle for the
   important contact or revelation. Do not pick a scene preset instead of
   designing a place.
3. **Block and time:** place the actor in purposeful activity at the start of
   each relevant scene. Give distinct holds, reactions, entrances and exits
   a reason. Connect camera, picture, sound and captions to the same local edit
   clock, but let a line continue over a picture cut if the beat calls for it.
4. **Review picture:** `plan → review → contact-sheet --proof`. At phone size,
   check the setup, evidence moment and another angle. If something only works in
   narration or in another angle, fix the source and repeat. For a film, watch
   the actual proxy in sequence with audio, resolve findings and use the existing
   approvals and decode validation. A contact sheet cannot certify animation,
   flow, sound, line delivery, originality or approval.

## World Builder: from premise to useful set

Start from an existing story with the [story-plan CLI](story_plan.md): record
the scene purpose, first-state action and intended evidence before choosing
set, lens, motion or audio. The advice is not an operative screenplay.

1. **Sketch the use of the place**: purpose now, foot route, entrances, camera
   boundaries, place-specific landmark and where people are likely to be. Map
   how a walking line continues out of frame, around a building, into a named
   junction or into an intentional dead end. Use [real road connections](three_routes.md)
   rather than fading off a broken endpoint. Separate vehicle, foot and
   interior circulation. If the picture introduces an inhabited village,
   show [separately visible houses and the shared route](village_reveal.md),
   not an isolated building named after a village.
2. **Build the shared 3D structure and support** before decorations: indoor
   floors/walls/roof and real openings, or an outdoor ground grade, curbs,
   bridge or shoreline. Use dimensions that make sense against people in
   the same depth. Choose meaningful nearest, working and far shapes; preserve
   sight lines and occlusion on a reverse. Let the ground show use: the swept
   threshold and worn track stay bare; put irregular vegetation at the edge
   only where the site would grow it. Review the actual near ground and reverse,
   not just plant IDs. [Ground](three_ground.md),
   [set direction](three_set_direction.md), [landform](river-lake-mountain.md), and [Environment Studio](environment_studio.md)
   for measured terrace/creek layout, planted groves, and a distinct opt-in look.
3. **Put the story use into view**: pick a few physically grounded functional
   groups; decide what belongs on a surface, where stock lives, and whether
   occupancy or a single held object communicates more. Add explicit
   [function/route review](lived_set_activity.md), [world lettering](three_signage.md)
   and motivated ambient effects only as needed. Put a practical at its light
   source; leave the walk, focal action and portrait caption space readable.
   When a routine was already underway, use a [shared resident/prop clock](lived_set_activity.md#the-place-is-active-before-the-lead-arrives),
   or signs of use without people for an intentional quiet/closed space.
4. **Choose the smallest honest authoring method:**
   - **Compose:** select existing palette/material, house/opening, path, poses,
     audio tracks or camera controls. Change context and spatial marks from the
     story, not a demo naming convention.
   - **Author:** design a new episode-local cast/costume or measured component
     of approved primitives. Give new pieces real materials, scale and placement.
     Attach motion and named interaction sockets only where supported; check their
     coordinates with `components`. Do not use fake action or caption fields.
   - **Extend:** if a needed pose, new physics behavior or geometry type does
     not exist, add a small renderer or schema extension and tests, including a
     second scene and a negative case. No arbitrary episode scripts, textures
     fetched from the network, fake auto-physics or new engine by default.
5. **Try a different situation:** a rural clinic separates waiting and registration
   at a sheltered threshold. A neighborhood terminal separates the pedestrian
   curb from the parked van and uses route signs, a roof and city frontage. Both
   follow the same steps; neither layout is mandatory for the next story. Start
   with other geography entirely when a story demands it.

The workflow takes organizational inspiration from the externally published
[Ricks Clips pipeline](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a505a5b34f11a7725319e6dc9b6263fb6d/docs/04_PIPELINE.md)
and its [contact-sheet helper](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a505a5b34f11a7725319e6dc9b6263fb6d/tools/sheet.py).
No Ricks assets, style, scripts, thresholds or renderer have been copied.
