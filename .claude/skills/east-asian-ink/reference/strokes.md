# Brush and ink: numbers, and what makes each subject

At about **900 px across a crop**. The words in code are the fields of `Tuft`, `Dip` and `BrushStroke`. Pressures are shares of the brush's own full press.

## Tones

One ink, five tones, even to the eye. They are `pyntpot.ink.INK_TONES`, by name: `clear` 0.08, `pale` 0.19, `heavy` 0.32, `thick` 0.52, `scorched` 0.93.

## Strokes

| Stroke | Numbers | Made by |
| --- | --- | --- |
| Bamboo leaf | `press` 0.16 at the entry, 1 at 0.36 to 0.5 of its length, 0.05 at the tip; 8 to 10 times as long as broad; one in four dry | `bamboo_leaf` |
| Bamboo stem | `press` 1.04 at the ends of a joint, 0.91 in the middle; `edge` 0.1 to 0.35, `ends` -0.5; stops short of the joint; the tone falls to 0.60 to 0.74 of itself at each one | `bamboo_stem` |
| Axe-cut on rock | `lean` 0.7 to 0.9, `split` 0.8, `wet` 0.55, `carry` 6, `speed` 0.9 | `axe_cut` |
| A trunk, loaded on one side | `edge` -1, `split` 0.75, `grain` 0.55, `carry` 5. Too much wet blur makes a tube of it | your own `BrushStroke` |
| Pine needles | 3.5 to 10 px wide, 70 to 100 long, in three tones, black on the nearest tree only | `examples/pictures/pines_in_mist.py` |
| Flying white | `wet` 0.78, `carry` 0.75 to 1.25 of the stroke's length, `split` 0.55 to 0.9 | your own `BrushStroke` |
| A line of water | `wet` 0.8, pressed at each crest; a ripple is 5.5 to 8.5 times as long as it is high; two to five lines to a swell | `water_lines` |

Bamboo stem, leaf and the other plants are in `examples/pictures/ink_plants_kit.py`; rock, moss and water in `examples/pictures/ink_strokes_kit.py`.

## Wet ink on xuan

`InkPage.soak` in `examples/pictures/ink_page_kit.py` lays strokes and lets their edges run: a `water` of 0.4 to 0.8.

- It wets only the last 3 px of a full stroke's edge, and nothing where the hairs are dry. The laid black stays in the middle.
- Soak the grey and the black apart, one after the other.
- Keep wet petals and lobes 6 to 12 px apart. Wet leaves that overlap turn to mud.

## What makes each subject

- **Bamboo**: joints as a gap, a stroke on one side or a full cup, about a third each. In one cluster leaves run from a thread to full press, three black and two turning grey.
- **A flower in outline** stands clear of the twig, on a stalk that reaches it.
- **An enso**: one landing and a swell to begin it. Turn the tip back within the stroke; laid as a second one, its seam shows. Slits bend with the hairs, and thrown drops are drawn out along their flight.
- **Water**: dark along a crest and pale to nothing away from it, and a third fewer lines than you first want. Foam is a few hooked claws that all lean one way.

## Read off the originals, in pixels of the museum's scan

| From | What |
| --- | --- |
| Sesson Shukei, *Bamboo and Plum*, 1500s (Cleveland 2015.503, CC0) | A leaf is one tone, its edge 1 to 2 px soft, and ends in a point or in two. A stem is pale where the brush lands and leaves |
| Yueshan Daozong, calligraphy, about 1660 to 1709 (Cleveland 2003.353, CC0) | A clump of hairs parts and runs beside the body for 700 px, with a ribbon of bare paper between |
| Ikkyu Sojun, calligraphy, 1400s (Cleveland 2015.511, CC0) | A dry brush breaks in patches 4 to 8 px across |
| Sesshu Toyo, splashed-ink landscape, 1400s | The side of the brush gives a slab with a blunt start and a torn end, its gaps 40 to 80 px long and 5 to 10 wide |
| Muqi, *Six Persimmons*, 1200s | A fruit is one or two turns of a wide wet brush, the turns still visible |
| Katsushika Hokusai, *The Great Wave*, about 1831 (Metropolitan Museum, DP130155) | Register out by 1 to 4 px; bare fibre 2 to 3 px across |
