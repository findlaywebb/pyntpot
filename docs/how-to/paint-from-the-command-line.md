# Paint a word, a drawing or a sheet of colours from the command line

Use pyntpot's paper, washes and lettering without a map and without a script. Each command here
writes one image, and none of them uses the network.

**Before you start:** install pyntpot. From a checkout of the repository, write
`uv run pyntpot` for `pyntpot`.

## Write a word

```bash
pyntpot letter "Rydal Water" -o out/rydal.png
```

The word is written in the hand on a piece of paper cut to fit it. Change it with any of these:

- `--type-size 60` sets the size of the letters in pixels. It is 104 without the option.
- `--ink '#6a2c91'` sets the colour. Keep the quotes, because a shell reads `#` as a comment.
- `--font my-font.ttf` writes in a font of yours, and `--font copperplate` in one of the [faces pyntpot
  ships](../reference/letters.md#period-lettering).
- `--seed 3` writes the same word again, a little differently. Try a few and keep the best.

![Rydal Water written four times on its own piece of paper: in dark ink with no options, in violet with --ink, in dark ink with slightly different letters with --seed 3, and smaller on a smaller paper with --type-size 60.](../images/how-to/command-line-words.webp)

*Painted by `examples/lettering_comparisons.py` (figure words), with the function the command calls. All four are shown at one scale.*

## Paint a drawing

```bash
pyntpot drawing tarn.svg -o out/tarn.png --brush beck=RIV1-a
```

[Redraw and paint a drawing](redraw-and-paint-a-drawing.md) adds a recipe for each kind of part.
[Paint an SVG drawing](paint-an-svg-drawing.md) says how the drawing should be saved and what
each option does.

## Paint the colours and the brushes to choose from

```bash
pyntpot sheet pigments -o out/pigments.png
pyntpot sheet brushes -o out/brushes.png
```

The pigment sheet names each pigment as a theme takes it, beside three washes of it. On the
brush sheet a row is named by its first id and a column by its number: the brush in the row
`TRK1-d` and the column `4` is `TRK4-d`. Use an id in `--brush` above, or in a theme
([Write a theme](write-a-theme.md)).

![Ten pigments, a row each, from ultramarine to Payne's grey: the name at the left, three washes from light to deep, and the transparency and Colour Index code at the right.](../images/reference/pigment-gallery-painters.webp)

*Painted by `examples/pigment_gallery.py` (`figure="painters"`). These are the last ten rows of the pigment sheet. [Pigments](../reference/pigments.md) shows the fifteen above them.*

![The brush sheet: fourteen rows named RIV1-a to TRK1-f and eight numbered columns, with one short wave stroked in each cell. The rows differ in ink, blue, orange, brown, grey, green or black. The columns differ in touch, from wet and full to dry and broken.](../images/how-to/brush-ids.webp)

*Painted by `examples/brush_sheet.py` (figure sheet), which is the picture `pyntpot sheet brushes` writes.*

## When it goes wrong

An error you can put right is one line that starts with the command and `error: `.
[The command line reference](../reference/cli.md) lists the exit statuses.

- `pyntpot letter: error: the face draws nothing for '漢'`: the font has none of the characters.
  Name one that does with `--font`. A font with only some of them leaves a gap for each of the
  rest, and a warning names it.
- `pyntpot letter: error: 'red' is not a # and six hexadecimal digits`: `--ink` takes `#rrggbb`
  only.
- `pyntpot letter: error: notes.txt is not a font: ...`: `--font` takes a `.ttf` file.
- `pyntpot drawing: error: no such brush 'RIV9-a'; did you mean RIV8-a?`: the treatments run
  from 1 to 8. Paint the brush sheet to see them.
- `pyntpot sheet pigments: error: out/pigments does not end in an image format's suffix`: end the
  name in `.png` or `.webp`.
