# Rimba reference breakdown: techniques in a 9:16 source

The supplied H.264/AAC stereo MP4 was 720×1280, about 50 seconds long, and averaged roughly 29.82 fps. Offline rea-video marked 16 candidate segments. These ranges group sampled visuals around automated boundaries; overlaps and transitions can shift a boundary slightly. No footage, images, logos, verbatim text, characters, or source audio were transferred to the kit.

| Time (s) | Visible evidence | Transferable technique |
|---|---|---|
| 0.00–2.78 | Wide night exterior with a cool moon, quiet ground, a low warm pool, and trees framing multiple distances. Reframing is faster than in the following hold. | Start with a restrained establishing move and put the house, stairs, trunks, and lantern on one scale. |
| 2.78–5.84 | Cut to a forest path and distant figure. The denser landscape still preserves the route. | Keep the path clear, vary canopy silhouettes by depth, and obtain scale through distance, not a shorter actor. Follow the terrain. |
| 5.84–10.87 | A porch and the space beneath it share the frame. A small gesture plays while light stays anchored to the structure. Reframing is slower than at the start. | Use board construction, grounded steps, a gesture and a hold, and a localized lantern. |
| 10.87–14.86 | A hard cut crosses between forest path and building. Darkness still leaves trunks, leaves, and clothing readable. | Give night an independent exposure and place contrast on useful subjects and objects. |
| 14.86–24.78 | Night angles change the plants, distant shapes, and subject scale. | Hold selected views and cut to a different camera in the same world. Do not remake the source character or action. |
| 24.78–32.46 | A wide night view gives the yard and building priority. A quieter lower area accommodates captions. | Reserve negative space and protect shot hierarchy. Motion does not require camera shake. |
| 32.46–34.98 | A cut to daylight shows blue sky, ochre earth, wood siding, and green trees, not simply brighter night. | Change time-of-day palettes per shot without changing the map. |
| 34.98–40.88 | A group setup cuts closer; eyes, faces, cloth accents, and hands become readable. | Retain actor color, use beat-based gestures and episode-local accessories, choose purposeful views, and let expressions hold. |
| 40.88–46.14 | Both holds and moves are present. Plants and buildings have different apparent distances. | Keyframe eyelines and looks, measure blocking in meters, and keep the camera stable. |
| 46.14–49.97 | The closing views move from near the house to an interior with visible boards and corners, different body scale, and different light. | Use room boundaries, floor, ceiling, a local lantern, and a motivated lens angle; do not punch artificial holes in walls. |

## Measurements and interpretation limits

Samples were normalized to 450×800. Median RGB in the same upper-middle patch was about **30/37/50** at 6.25s (night) and **130/163/186** at 33.50s (day). That illustrates a cool and bright contrast, not a universal color target: different objects occupy the region. Middle-region median luma was about **31** and **122** out of 255.

Simple local feature tracking excluded upper and lower text regions. Observed shifts were approximately 44.8 px from 0.81→1.35s, 15.2 px at 6.72→7.27s, 1.2 px at 35.56→36.05s, and 0.7 px at 40.97→41.48s. These are image-plane changes, **not proof of real camera motion, editorial zoom, or moving-object dominance**. Reframe selectively: actors can carry motion while the view holds.

Speaker captions were visible in the images but were not detected as text without OCR. AAC patterns suggest speech and transients, not their origin or any TTS use. We did not use rea-video's speculative AI/CG percentages to attribute a tool, creator, or pipeline. The kit adapts visual techniques, not the source characters or actions; no perceptual similarity score or one-to-one match is claimed.
