# Land in wet paint, on blue paper, and as a globe

From `examples/pictures/earth_above_sahara.py`, `iceland_wet.py` and `antarctica_ice.py`. The helpers are `examples/pictures/globe_kit.py` (`Earth`, `eased`, `scaled`) and `examples/pictures/wet_kit.py` (`Easel`).

## Do

- **Ask the map, not the outline.** Give every cell of the board its longitude and latitude, so that depth, ground colour, height and ice all decide the paint. An outline filled with colour is a diagram.
- **Lose the coast in some places and find it in others.** Keep the sea's brush a pixel or two off the land, touch it at river mouths, and set one full brush down across the shore.
- **Give ice one edge.** Mask it on the side away from the light and thin the paint out on the other. Take its outline from a satellite's picture, unsmoothed: the tongues are what says ice.
- **Let the brush go the way the ground falls.** On blue paper, trace each stroke down the smoothed surface, and set its pressure and load by the light. Five times over, wide and thin first, small and thick last. The far slopes are bare paper.
- **Exaggerate slopes, and say by how much.** Inland ice falls a few metres in a kilometre: it took 240 times for its swells and 520 for its domes. Mountains took 67.
- **On a globe**, lay the shadow side in one wet pass over the dry globe, still brown and blue at its darkest, and make the rim one line of masking that swells and thins.

## What goes wrong, and how it looks

| You see | Why | Cure |
| --- | --- | --- |
| Rivers or lifted lights are not there once dry | `WetWash.lift` in wet ground closes over | Take a share off the dried layers: `scaled(easel.layers, 1 - left)` |
| A scrap of land with cut-paper edges between two waters | A narrow strip dries before the sea round it | Fill it once more with the sea, at a `water` of about 0.6. At 1.1 the far edge of the whole pool frayed |
| White shapes with a dark ring, like holes or eyes | Paint pools all round a mask | The one-edged ice above |
| A dry sweep that looks like camouflage | `dryness` has no direction | Streaks cut from the dried layers, longer along the stroke than across: `_dry_end` in `iceland_wet.py` |
| A dark patch with straight sides inside the land | Strokes joined with `run_px` stop with a cut edge | Blur the shade, fade it by the light, and cut it only at the coast |
| A line of shade under a coast that looks like a filter | An even offset is a drop shadow | Leave it out |
| Mountains like seeds, leaves or caterpillars | Strokes scattered on a mask, alike in size | Shade the survey's own ridges at the sheet's resolution, with `pyntpot.ink.pastel`, and hatch down the slope |
| A hairline from the pole to the edge | Longitude was resized across 180 degrees | Resize its sine and cosine, and pad the survey round the seam. `pyntpot.atlas.sampled` reads at every pixel |
| A rim or a coast in square blocks | A field of a small board was cut there | Cut it on the sheet: `easel.edged`, or a survey read at the sheet's own pixels |

## Before you pin

- Changing the order of calls that draw from `easel.hand`, or how many places pass a test, moves every later stroke. Finish the data first, then judge.
- A river worked out from relief alone reached the sea 14 and 25 km from its mouth in a flat lowland. Check it against a satellite's picture, and say in the entry how it was made.
- Drop what the picture does not read. Without its sea floor Antarctica's relief went from 1.14 MB to 420 kB.
