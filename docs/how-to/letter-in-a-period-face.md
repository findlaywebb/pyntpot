# Letter a plate or a notebook page in a period face

Letter a picture as an engraver or a naturalist would have: a title of mixed letters, a name along a
curve, a note wrapped to a width, a remark in pencil.

**Before you start:** work through [Letter a name](../tutorials/paint-a-watercolour/letter-a-name.md),
for `Setting`, and have a picture painted on a `Sheet`.

## Which way to letter

Three functions put letters on a picture. They take the same `Setting`.

| You want | Use | What it does |
| --- | --- | --- |
| Names in the map's own hand | `write_over`, or `letter_over` with a `Hand` | A pen follows the middle of each letter |
| A plate, a chart or a notebook page | `inscribe` | Fills the letters of a carried face with ink |
| Large letters painted in watercolour | `Hand.cover`, then `wash` | Gives you the letters as a mask |

The rest of this page is about `inscribe`.

## Steps

1. Choose a face for each thing you letter, and name it in the setting. `engraver-roman` and
    `engraver-italic` suit a plate, and `copperplate` a title of 30 pixels or more.
    `quick-cursive` and `notebook-cursive` are a naturalist's hands, the second for small notes.
    [Period lettering](../reference/letters.md#period-lettering) lists what each is good for.

2. Set a title of several faces as one line. Make the first piece, copy it with `replace` for the
    others, and give them all to `mixed_line`. The line is centred on the first piece's anchor:

    <!-- from examples/period_lettering.py -->
    ```python
    def title() -> tuple[Setting, ...]:
        """Return the plate's title: three faces and sizes, centred as one line."""
        first = Setting(
            "Heights of the ", 24, anchor=(W / 2, 58), align="middle", face="engraver-roman"
        )
        return mixed_line(
            [
                first,
                replace(first, text="Fells about Ambleside", size=30, small_caps=True, tracking=0.06),
                replace(first, text=" in metres", face="engraver-italic"),
            ]
        )
    ```

    `small_caps` writes the small letters as low capitals, and `tracking` spaces the letters out.

3. Wrap a note with `paragraph`. It takes one setting, whose anchor is the start of the first
    line, and a width in pixels. `hang` sets the later lines in, and a newline in the text starts a new
    paragraph:

    <!-- from examples/period_lettering.py -->
    ```python
        note = paragraph(replace(italic, text=NOTE), 280, leading=1.3, hang=1.2)
    ```

4. Give a setting a `path` in place of its anchor to letter along a curve. A joined face
    (`copperplate`, `quick-cursive`, `notebook-cursive`) wants a gentle one: keep the curve's radius at four times
    the lettering's size or more, or its letters are seen to bend.

5. Lay them all with one call. A drawn scale's figures are settings too, so an `axis` in the
    same italic goes in with the rest:

    <!-- from examples/period_lettering.py -->
    ```python
        words = [*title(), bent_name(), *note, *names(replace(italic, size=16)), *heights.words]
        return inscribe(image, words, sheet, seed=SEED)
    ```

    ![A small engraved plate headed Heights of the Fells about Ambleside in metres, in roman, spaced small capitals and italic. Westmorland is lettered along an arc at the left, a note in italic is wrapped at the right, and along the foot runs a scale from 0 to 1000 with the names of five fells rising from it on a slant.](../images/how-to/period-plate.webp)

    *Painted by `examples/period_lettering.py` (figure plate).*

6. Say what the letters are written with. `inscribe` is `ENGRAVED` unless you pass another inking:
    `PENNED` is brown ink that runs down and is dipped again, `PENCILLED` is graphite on the paper's tooth, and
    `CRAYONED` is a heavy title in a lithographer's crayon.
    Lay ink and pencil in two calls:

    <!-- from examples/period_lettering.py -->
    ```python
        return inscribe(image, remarks, sheet, PENCILLED, seed=SEED)
    ```

    ![A page of a notebook. Rosa canina, L. is written large in a sloping pen hand, with a note on the dog rose below it in a plain brown hand whose ink pales and darkens again. Under that are two remarks in grey pencil.](../images/how-to/period-notebook.webp)

    *Painted by `examples/period_lettering.py` (figure notebook).*

7. Make a heavier title with a `weight`, a share of the lettering's size put on each side of every stroke:
    `replace(ENGRAVED, weight=0.024)` makes a bold of the print hand, and suits a poster's capitals. The letters are set no further
    apart for it, so give the setting a `tracking` of about 0.1. `CRAYONED` has a weight of its own.

    ![A small chart headed The deepest lakes, in feet, in capitals grained like lithographic crayon. Four flat bars, black, red, yellow and green, stand for Wastwater, Windermere, Ullswater and Coniston, each named and numbered in heavy dark capitals.](../images/how-to/period-poster.webp)

    *Painted by `examples/period_lettering.py` (figure poster). The depths are H. R. Mill's, sounded in 1893 and 1894.*

## Result

Run the script with an output directory:

```bash
uv run python examples/period_lettering.py out/ --figure notebook
```

It writes `out/period-notebook.png`; without `--figure` it writes the plate.

## When it goes wrong

- A caption is hard to read: it is too small for its face. `engraver-roman` reads down to 14 pixels and
  `notebook-cursive` to 16. `copperplate` and `quick-cursive` have hairlines, and want 30 and 34.
- The words of a cursive run together: its last strokes reach into the space. Give the setting a `word_space` of 0.15 to
  0.2, in place of typing each space twice.
- `ValueError` says a face cannot write a character: the face has no such letter. Each has `½`, `°`,
  `′`, `″`, `ŵ` and `ŷ`. None has the signs for male and female, so draw those as strokes.
- `ValueError` says the hand writes in the face it was opened with: you gave a setting with a `face` to `Hand`,
  `write_over` or `letter_over`. Give it to `inscribe`.
- The letters come out differently in a proof: pass the proof's `Sheet` its `scale`, and multiply each setting's size
  and place by it. An inking's own lengths follow the sheet.
