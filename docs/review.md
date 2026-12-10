# Review before final export

**Automated checks** cover references, schemas, frame rate, track order, caption/audio bounds, frame count, SAR/DAR, size, codecs, source/export hashes, sampled focus, overly fast actor paths, unexplained jumps at cuts, unsafe camera entry into houses, and caption reading load. `validate --decode` decodes all video and audio.

**Look and listen**, not just at JSON:
- Does the opening show the actual setting used later? Ensure dialogue about fields, a road, or a house matches the scenery. Compare doorway, actor, and prop dimensions at the same depth.
- Posts, roofs, and feet should have plausible support. Near objects should occlude far objects. The kit uses illustrated shells and per-object layer ordering, not a per-pixel Z-buffer; intersecting objects may need restaging.
- Follow Sari and Bayu across cuts. OTS should clarify near/far relationships; the reverse must keep the same geography. Can the viewer see who turned and where someone pointed?
- Listen before and after sound/clue onset. Do not claim VO is present without a recording. In the bell demo, check that the stationary ribbon remains readable beside the swinging bell.
- Check captions on a phone: adequate hold, no overlap with faces or evidence, natural language, and no attempt to hide unclear staging.
- Inspect soil patterns, edges, digital noise, fine-detail contrast and highlights in the native export. A proxy does not establish master quality.
- This is 2.5D illustration under one projection, not full 3D. It does not solve all collisions, align phonemes automatically, simulate cloth or water, provide mature creature rigs, trace physical lighting, or create titles/maps automatically. Add specialized behavior with tests when needed.
