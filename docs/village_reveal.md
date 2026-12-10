# Show an inhabited settlement, not a labeled isolated house

When a shot tells viewers “this is the village/dusun,” give it an inhabited
geography: separate rooflines and wall faces at different depths, an ordinary way
between them, a purpose for the featured building, and plausible quiet or busy
life. A hideout, remote clinic, pematang, solitary home or close reaction can
legitimately show only one or no building. Do not pad those pictures.

## Authoring

1. In `worlds.json`, declare the existing `setting.context: "village"` when
   this introducing view is an inhabited settlement. Set real `landmark`
   and `route` IDs. The existing `setting.settlement` row is optional if
   all normal house objects are eligible. Use `intent: "hamlet"` and
   `homes: [...] ` if you want to nominate specific buildings in a mixed set.
   Existing `neighbor_house` supports lightweight, separately scaled,
   yawed, grounded gable/hip/shed shells. Give those houses room beside
   the route; never clone the main set or put shells in water, stairs or traffic.
2. Give the main village reveal an `establish` shot or `coverage.purpose:
   "place"`. Where none is explicit, the first untagged wide of the location
   can carry that job. You can still opt another useful angle into
   `settlement_view` with the existing settlement declaration. Do not mark
   reactions, inserts, close conversations or interior detail as fresh
   village reveals. An actual isolated place uses a fitting `home`,
   `forest`, `custom` or other existing context; do not declare a village and
   contradict it with `settlement.intent: "isolated"`.
3. Start wide enough to read the approach. Keep the featured structure's
   neighboring roofs/walls visible beside it, not directly aligned behind it.
   Place the road where people can use it; use the existing
   [path continuation and join kit](three_routes.md). Turn to a useful reverse
   that changes what you learn about the geography and doesn't fake a new set.
   Preview the actual foliage, posts, haze and scale in those frames. Tiny
   partial roofs can enrich depth, but should not be the only visible roofs
   beyond the hero building.

## Production guard

The canonical `init --renderer threejs --living` turns on
`settlement_gate` for new narratives. A place-introducing shot missing
structured context is flagged, and qualifying village frames need at least
two independently exposed roofs **and** walls. The review probes discrete
frames around the middle of a reveal and carries its chosen proof frame into
`contact-sheet --proof`. It measures the depth and size of projected architecture
and competing solid geometry, not just the count of authored IDs. A distant
sliver or a house completely hidden by another cannot qualify.

On this path the normal picture `approve` checks the current source and the
fresh proof page. Final `render` refuses a changed/stale or missing village
receipt and still requires all original narrative, storyboard and proxy checks.
The named reviewer should actually inspect the proof and make a real note.
Non-managed material with a village context and no old explicit settlement
declaration still receives an advisory check. Older explicitly isolated/hamlet
options retain their chosen intent and per-shot opt-in. No older project gains
a retroactive approval dependency or has its source rewritten.

Limits: the screen-space test approximates house/solid-depth coverage; it does
not know that leaves, actors, signage, lighting or deep haze make a candidate
hard to recognize in the final frame. It does not infer place intent from
dialogue/subtitles or decide architecture from prose. It relies on honest place
metadata and a real contact-sheet review. It never auto-places a house, forces a
minimum on other shots, or certifies a moving sequence from stills.

## Matched example

The updated [Production Bible study](../START_HERE.md#practice-in-two-different-places-without-producing-a-video)
shows the same village clinic, with neighboring shops/houses outside it and an
oblique reverse along the shared lane. Build a fresh separate practice episode
with `--setting clinic --isolated-clinic` to see the same cameras and layout
without surrounding homes; it is explicitly a stand-alone post in that mode.
Do not copy either layout: change the house spacing, route, roof shapes and
site logic when a different story calls for it.
