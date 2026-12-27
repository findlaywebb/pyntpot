# letters

::: pyntpot.letters
    options:
      show_root_heading: false
      members: false

## The glyph sheet

![The glyph sheet: every printable ASCII glyph of the hand in brown-black ink on cream paper. Sixteen cells a row hold the capitals, the small letters, the digits and the 32 symbols at 32 pixels; below them the same characters run as three lines at 14 pixels, the size a map label is read at.](../images/reference/glyph-sheet.webp)

*Painted by `examples/glyph_sheet.py`, seed 11, with the default face, hand, nib and ink: each glyph alone at 32 px, then running at the 14 px of a map label. Every cell and every running line is a render of its own, seeded from its character or its line, so a change to one glyph moves only its cell and the lines that hold it.*

## The hand and what it sets

::: pyntpot.letters.Hand

::: pyntpot.letters.Setting

::: pyntpot.letters.Align

::: pyntpot.letters.Mark

## Style groups

::: pyntpot.letters.FaceStyle

::: pyntpot.letters.HandStyle

::: pyntpot.letters.NibStyle

::: pyntpot.letters.NibGroups

## The nib

::: pyntpot.letters.NibSurface

::: pyntpot.letters.nib_rgba

::: pyntpot.letters.nib_plate

## Lettering over an image

::: pyntpot.letters.letter_over

::: pyntpot.letters.write_over

::: pyntpot.letters.label_grid

::: pyntpot.letters.LabelStyle

## Period lettering

The letters of a plate or a notebook: a face's outlines, strayed from as a hand strays and filled with
ink that has let into the paper. A setting names its face:

| Name | Letters | Joined | Good for |
| --- | --- | --- | --- |
| `print-hand` | A modern print hand | no | What the nib writes; the default |
| `engraver-roman` | An engraver's upright | no | Titles, spaced capitals, captions down to 14 px |
| `engraver-italic` | Its italic | no | Notes, names, figures on an axis |
| `copperplate` | A writing master's script | yes | Titles of 30 px and more |
| `quick-cursive` | A quick, sloping pen hand | yes | A naturalist's notes of 34 px and more |
| `notebook-cursive` | A plain, round hand | yes | The same, read down to 16 px; its `&` is a small cross |

Each has figures, `½`, `°`, `′`, `″`, `ŵ` and `ŷ`. None has the signs for male and female.
Lengths in an inking are full-size pixels and follow the sheet's `scale`; a setting's size and place are
in the picture's own.

::: pyntpot.letters.inscribe

::: pyntpot.letters.lettering_density

::: pyntpot.letters.InkingStyle

::: pyntpot.letters.ENGRAVED

::: pyntpot.letters.PENNED

::: pyntpot.letters.PENCILLED

::: pyntpot.letters.CRAYONED

::: pyntpot.letters.face_names

::: pyntpot.letters.measure_setting

::: pyntpot.letters.paragraph

::: pyntpot.letters.mixed_line

## Lines with words on them

They give strokes and settings, and paint neither: `ink_lines` inks the first, with a
[pen](ink.md#a-charts-lines-tints-and-borders), and `write_over` writes the second, or `inscribe` lays them in
the face their pattern names.

::: pyntpot.letters.axis

::: pyntpot.letters.scale_bar

::: pyntpot.letters.leader

::: pyntpot.letters.LabelledLines

::: pyntpot.letters.TickStyle

::: pyntpot.letters.Turned

## Whole pictures

`pyntpot letter` and `pyntpot sheet` write these to a file ([the command line](cli.md)).

::: pyntpot.letters.paint_word

::: pyntpot.letters.paint_pigment_sheet

::: pyntpot.letters.paint_brush_sheet
