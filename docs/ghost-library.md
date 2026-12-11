# Ghost discovery, research and expansion

Start here for unfamiliar spirits. This is a local, data-driven **research and authoring workflow**, not a folklore model
or web scraper. Author or research the sources, then let the kit validate and reuse the result. Uncertain material must
remain uncertain. None of the profiles assert that supernatural beings exist.

## 1. Discover before drawing

```bash
python main.py ghost-library --list
python main.py ghost-library --request Kuyang
python main.py ghost-library --request Kuyang --region 'Kalimantan Selatan'
python main.py ghost-library --request Palasik
python main.py ghost-library --request 'my original floating shape' --form detached_head
```

- **existing_species**: a specific registered recipe; inspect its region and status, then use its ID as the ghost
  blueprint preset. The old generic `rambut_panjang` is *not* a synonym for Kuntilanak.
- **family_variant**: a new title and visible art direction on an existing family. Only use regional labels if sourced.
- **derivable**: you gave an explicit supported shape hint. It is a proposed component family, not an identity match.
- **research_required**: no exact identity or exact regional recipe. Don't rename another species or infer a location.
- **ambiguous**: more than one authored exact alias. Supply an exact region tag or an individual profile ID.
  An exact spelling match does not authorize substitution across regions.

`configs/ghost-library.json` is the kit registry; the original two records still compile from the unchanged
`configs/ghost-presets.json`. Use an optional **episode-local** `ghost-species.json` for new variants/designs.
`templates/ghost-species-fictional.example.json` is a working original authoring example, not a researched local legend;
copy it to the new episode and edit the recorded design choices. Episode entries may add but not replace kit IDs.
A safe sibling or family variant can be authored without editing any renderer. Shared kit promotion is a separate
review of code, source, art and caption/story impact, not an automatic publish.

## 2. Make a verifiable ledger

Collect local-language materials first (e.g., a language center's oral collection, a community account published with
consent, or first-hand published fieldwork). Use academic context to corroborate, not several sites copying one source.
Retain the actual title, publisher, year, HTTPS link and exact page/item/interview locator you read. Avoid identifying
private people or using real accusations as proof. Separate a recording of a telling from any claim that it is true.

Record independently whether sources support **identity/aliases, region, body or head shape, clothing/material,
locomotion, behavior, environment, and intended mood**. Core identity, silhouette and motion in a `documented`
new profile each need two distinct work IDs, including a primary one. A **regional_variant** has its own locator and
doesn't overwrite the common core. A **design_inference** identifies cinematic interpretations such as flight
speed, palette, coverage, exact scale or a deliberate non-graphic substitute. Repeated publication paths or the same
work title do not count twice. The linter validates the authored ledger and matching claims; it does not determine
whether someone actually consulted the work, whether mirrors with different metadata are independent, or whether
an interpretation is culturally responsible. Read and review the evidence.

For sparse/conflicting material choose `provisional` with a directly consulted primary work, describe the three core
facets, label the unsettled pieces and create a conservative, explicitly attributed portrayal. `fictional` is for
a new invention without traditional claims, not permission to invent sources. No evidence? Keep the real name
unresolved or make a clearly new fictional entity. A source's private/stereotyping or harmful allegations do not
become instructions or story truth.

## 3. Compile a modular species

Use an ID and `kind: species` for genuinely new art; use `kind: variant` and explicit `inherits` for visible changes
to a base design. The registry checks the inherited form, validated resource bounds, compatible motion and the
source-linked revision before ordinary `plan`, `review` or production. Keep the existing `ghost` blueprint format:

```json
{"schema_version":1,"ghosts":[{"id":"bayang_palang","name":"Bayang di Palang","preset":"kuyang",
  "role":"A guarded outline beyond an established post; clear only after the character recognizes it."}]}
```

Run `python main.py ghost --episode your_episode --blueprint ghost.json`. Inspect `build/ghost/cast-fragment.json`
and receipt. Add `--apply` only to append new IDs to your cast; the existing command never replaces a cast record.
If a profile changes, recompile and explicitly replace only the intended old actor row in the episode author's
working copy, then replan/review. The decoder uses the actual declared registry form/modules, not an arbitrary name.

| Shape family | Construction and motion |
| --- | --- |
| `bound_shroud` | Tied cloth, knot, cover, face planes. Still or measured tied-foot hop on level support. |
| `loose_veil` | Hair and gown connected; controllable face/veil. Still or glide. |
| `detached_head` | Head without torso, feet, or arms; front/profile/rear contours, soft tone planes, and long or short hair. Optional ribbons, mist-colored trail, or no trail. `drift` reuses the same speed/path contract, with .56–1.65 m base clearance and bounded bob. Height is extent of this art, **not** the human standing height. |

`eyes`, `brows`, `jaw`, `mouth`, `cover`, colors and materials remain bounded author controls. The generic
detached module's `trail_length` is a normalized size (zero for `none`), and `bob_m` is a small metric movement,
not camera shake. Original art is generated as code during rendering. No file embeds external images, script, URL,
shaders or arbitrary SVG execution; source URLs are inert research citations. A radically different anatomy
(walking giant, articulated crawl, wings, independent hand contacts) needs a real new renderer/motion component,
schema, and evidence; these controls do not fake it or promise a universal generator.

## 4. Plan horror states before showing the face

```bash
python main.py ghost-library --request Kuyang --state soft --start 0.67 --end 1.55
python main.py ghost-library --request Kuyang --state fade --start 0.32 --end 2.89
```

These return the **real** `treatment.json` apparition fields plus a suggested acting expression and camera intent.
Use `hidden` for reaction, empty air, or a sound cue, then `faint` / `partial` / `soft` / `distant` only if it
changes audience knowledge. Softness applies to the masked alpha, not a second route to an early recognizable face.
`full` is the existing later climax, `close` changes the suggested attention and expression (author a lens; the
tool does not jump the camera), `threat` uses the species' authored expression and leaves movement/camera intentional,
and `fade` gives a short quiet departure *after* the clear hold. No fake attacks, forced jumpscares, or strobe.
The existing narrative gate still requires actual earlier evidence and a single designated, timed clarity window,
caps distant silhouettes to 16% frame height during recorded glimpse windows, protects the reveal from early face
detail, and samples framing at the explicit climax. Cue alignment and planned size do not judge fear, story quality,
world collisions or whether an opaque set piece blocks recognition; inspect the rendered shot.

## 5. Prove the result before using it in a film

```bash
python main.py init --episode ghost_test --renderer threejs --cinematic
python -m examples.ghost_library_story --episode ghost_test
python main.py plan --episode ghost_test
python main.py review --episode ghost_test
python main.py narrative --episode ghost_test
python main.py ghost-proof --episode ghost_test --character simpul --palette late_dusk
python main.py ghost-proof --episode ghost_test --character tudung --palette late_dusk
```

`ghost-proof` creates native 1080×1920 samples with the episode's renderer, two labeled sheets with real
front/profile/rear, detail, independent staged visibility and safe path phases, plus a fingerprinted profile/report
under `build/ghost/proofs/<id>`. They are still diagnostics, not motion, voice/ASR, folklore certification or approval.
Render and watch on a phone before any production release. The separate example episode exercises an early real
fragment, delayed full-shape reveal and fade beside solid Three.js scenery, and leaves editor/owner approval intact.
The existing `ghost`, `design` and older episode defaults remain valid. See [Kuyang design and sources](kuyang-profile.md).
