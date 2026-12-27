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

## Lines with words on them

They give strokes and settings, and paint neither: `ink_lines` inks the first, with a
[pen](ink.md#a-charts-lines-tints-and-borders), and `write_over` writes the second.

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
