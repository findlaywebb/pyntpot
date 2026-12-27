# Printing from a block of wood

Six functions of `pyntpot.ink`: `cut_block`, `print_block`, `Impression`, `wood_grain`, `bokashi`, `emboss`. A picture is some five to eight blocks.

1. **Draw each shape as a mask**, with `pyntpot.ink.filled` or, for the line, `pyntpot.ink.lay_strokes`. Shapes meet edge to edge; leave out of a colour what is to stay bare, such as cloud or snow. Do not overlap them to hide the joins: the slivers are the point.
2. **Cut every one** with `pyntpot.ink.cut_block`. The line's brush wants `carry` in the hundreds, `split=0`, `grain=0`.
3. **Print each** with `pyntpot.ink.print_block` and an `pyntpot.ink.Impression` and `seed` of its own.
4. **Composite pale to dark, the line last**, then `pyntpot.ink.emboss` with the large blocks.

| Setting | Number |
| --- | --- |
| `shift_px` | 1 to 2 px each way, a different way for each block; the line at (0, 0) |
| `grain_share` | 0.3 in a shape, 0.4 to 0.5 in a sky; none on the line |
| `baren` | 0.12; it shows in dark flats alone. 0 on the line |
| `fleck` | 0.35; 0.2 on the line. Near 1 it reads as a distressed filter |
| `tone` | Sky 0.3, a strong flat 0.6 to 0.75, the line 0.95 |

**Bokashi** is a second printing of the same block in a darker colour: `print_block(sky, sheet, tone=0.85 * bokashi(sheet, dark, pale))`. Blocks cut from one plank take one `wood_grain`.

**Colours**: `indigo` for the line and the dark of everything, `cerulean`, `malachite`, `burnt_sienna` and `yellow_ochre` thin, `cinnabar` for a sun or a seal.

Say after whom. A red mountain under bands of cloud is Hokusai's whether or not you had it open.
