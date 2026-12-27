# Printing from a block of wood

Six functions of `pyntpot.ink`: `cut_block`, `print_block`, `Impression`, `wood_grain`, `bokashi`, `emboss`. A picture is some five to eight blocks.

1. **Draw each shape as a mask**, with `pyntpot.ink.filled` or, for the line, `pyntpot.ink.lay_strokes`. Shapes meet edge to edge; leave out of a colour what is to stay bare, such as cloud or snow. Do not overlap them to hide the joins: the slivers are the point.
2. **Cut every one** with `pyntpot.ink.cut_block`. The line's brush wants `carry=900`, `split=0`, `grain=0`.
3. **Print each** with `pyntpot.ink.print_block` with a `pyntpot.ink.Impression` and a `seed` of its own.
4. **Composite pale to dark, the line last**, then `pyntpot.ink.emboss` with the large blocks.

| Setting | Number |
| --- | --- |
| `shift_px` | Up to 2.6 px each way, a different way for each block; the line at (0, 0) |
| `grain_share` | 0.3 in a shape, 0.4 to 0.5 in a sky; none on the line |
| `baren` | 0.12; it shows in dark flats alone. 0 on the line |
| `fleck` | 0.28; 0.22 on the line. Near 1 it reads as a distressed filter |
| `tone` | A blue sky 0.46, a strong flat 0.6 to 0.7, the line 0.55 to 0.7, a black cloud 0.88 |

**Bokashi** is a second printing of the same block in a darker colour: `print_block(sky, sheet, tone=0.85 * bokashi(sheet, dark, pale))`. Blocks cut from one plank take one `wood_grain`.

**Colours**: `indigo` for the line and the dark of everything, `azurite` for a Prussian blue sky or river (`cerulean` on buff paper turned turquoise), `malachite`, `burnt_sienna` and `yellow_ochre` thin, `cinnabar` for a sun or a seal.

**Things in front of things.** Colours print clear, so whatever stands in front is cut out of every block behind it. `Drawing` in `examples/pictures/block_print_kit.py` does that, and draws the line at the same time; `Press` there gives each block its own register.

**What went wrong**

- *A line round everything, one weight and nearly black, read as a comic.* 2.8 px round figures and 3.7 px round a mountain, printed at a `tone` of 0.55 to 0.7.
- *A row of trees in a band looked like a hedge.* Ticks of 12 to 27 px from the foot of the print up, close, then in clumps, then one by one.
- *A cloud that stopped at the frame looked pasted on.* Clouds and edges run on under it.
- *Clouds were long smooth sausages.* Scallops of 17 to 50 px along a line that bends a little, three above it for one below.
- *A streak of snow straight down the middle.* It has to wander by about a sixtieth of its length at each step.
- *The claws of a breaking wave did not come from a rule in two tries.* A hook repeated along a crest reads as a feather boa. Draw them by hand, each one, or choose another subject.
- *Rain took 8 s to cut.* Straight lines need no `cut_block`: print the mask as it is.

Settle the drawing with the masks filled in flat colours, in two seconds, before anything is printed.

`examples/pictures/clear_morning.py` and `examples/pictures/sudden_shower.py` are the worked examples.

Say after whom. A red mountain under bands of cloud is Hokusai's whether or not you had it open.
