# Kuyang · source-linked visual interpretation

**What is attested in the selected folklore sources:** a human head appearing independently of the body and flying,
with accounts recorded in different communities in Kalimantan. We depict one interpretation led by Banjar material
in South Kalimantan. This is neither a claim that the creature exists nor a single canonical origin/story.

| Work read | What it supports, without treating the account as fact |
| --- | --- |
| Djumri Obeng, [*Sasindiran dan Sasyairan Suku Banjar Pahuluan*](https://repositori.kemendikdasmen.go.id/3500/1/Sasindiran%20dan%20sasyairan%20suku%20banjar%20pahuluan.pdf#page=71) (Pusat Pembinaan dan Pengembangan Bahasa, 1995), item 285, printed p. 64 | An entry explaining a Banjar Pahuluan expression describes a flying head at night, a separate body, and light. It documents a local telling, not a recipe to reproduce belief practices. |
| Bibi Suprianto, Syamsul Kurniawan and Riyani, [*The Ghost Story of Kuyang*](https://journal.uinjkt.ac.id/index.php/mimbar/article/download/41528/pdf/130789#page=5) (*Mimbar Agama Budaya* 41(2), 2024, doi:10.15408/mimbar.v41i2.41528), pp. 166–167 | Reported stories from Nanga Suhaid and Jongkong (Kapuas Hulu, West Kalimantan) describe flight over houses and a version with head and hair without additional dangling anatomy. The article discusses how reported stories acquire social meaning. |
| Miaranty Archi and Natalia La’lang Parura, [*Tentang Etnobiologi di Kalimantan Selatan*](https://repo-dosen.ulm.ac.id/bitstream/handle/123456789/33691/2022-Buku%20Tentang%20Etnobilogi%20Kalimantan%20Selatan.pdf?sequence=1#page=99) (CV Batang, 2022), “Nanas dan Kuyang,” pp. 93–96 | Contextual account from the Banjar community of Amuntai, which includes long hair and hanging forms. We used its text as contextual corroboration, **not** the illustration reproduced in the chapter. |

The evidence distinguishes common silhouette/movement from the regional details. The Kapuas Hulu account is a
comparison, **not** the art returned for an explicit West Kalimantan request; the kit asks for region-specific work
rather than presenting a Banjar-inspired rendering as the Kapuas Hulu version. We do not use allegations about
women, birth workers, house occupants, or actual people as truth, tests, ritual instructions, or plot targets.

## What the code contributes

- **From evidence:** head independent of a human-sized body; aerial movement. From one Banjar regional account:
  hair and trailing forms. Instead of anatomy or wounds, use muted mauve shadow ribbons to read what hangs beneath,
  without graphic detail. A subdued pale face is original design, not the brightness claimed by one telling.
- **Art inference:** .63 m estimated total stylized silhouette, .96 build, color-separated cheek/socket/hair planes,
  distinct profile and rear contours. Ground clearance 1.14 m is a film choice, not an attested measurement.
  Attachment/clip and lead–lag are animation choices. No visual source art is copied or loaded.
- **Motion:** use the existing smooth `drift` solver with smaller bounded periodic bob and articulated hair/ribbon
  curves. Ahead/behind parts do not use arbitrary screen overlay coordinates; the canvas is anchored in the 3D
  world and occluded by its scene geometry. It is not a 3D skull or body.
- **Presentation:** reaction or absence first, then an opaque foreground object and a short masked hint at the edge,
  reveal once late, then drift/fade. `threat` suggests a hushed expression rather than automatically charging a
  character. Optional close framing must follow the narrative reveal and be checked at phone scale.

The registry ledger lives with the actual source asset under `configs/ghost-library.json`. Other local entities
should run through the same process instead of inheriting this head solely because their names are unfamiliar.
