# 028: Lettering faces

Decision record: ADR 0111. Closes #285 and #286.

## Problem

Every picture is lettered in one modern print hand. The plates and notebooks the pictures look to are
not: Playfair (1786) and Nightingale (1858) have roman and italic engraver's letters, spaced capitals
with small capitals, captions set as paragraphs, and names bent along curves. Minard (1869) has a
script title. A naturalist's page has a quick sloping cursive in brown ink or pencil.

A caller can open a font of their own today, but what comes out is wrong for all of these. The nib
traces a letter's centre line, so an engraver's thick and thin is lost. `Hand.cover` keeps the
outline and leans and nudges each letter alone, so a cursive comes apart at its joins. There is no kerning, no
small capitals, no wrapping to a width, and no way to put two faces on one line.

Two defects belong here. Large lettering in the nib goes pale (#285), and the docs call a pen's width
a width in pixels when it is a width at the label size (#286).

## Acceptance criteria

### Faces

- [x] The package carries five new faces, chosen by name: `engraver-roman`, `engraver-italic`,
      `copperplate`, `quick-cursive` and `notebook-cursive`. `print-hand` names the face it carries now.
      `face_names()` lists the six.
- [ ] Each new face writes, without a gap: the letters and digits, `.,;:!?'"()-/&`, curly quotes, en and em
      dashes, minus, degree sign, prime and double prime, one quarter, one half, three quarters,
      `£`, `é è ç ö ü æ œ` and `Ŵ ŵ Ŷ ŷ`. A character a face cannot write is an error that
      names it and the face, not a gap. `inscribe` and `measure_setting` do that. A `Hand`, which letters maps and may write in any of
      these faces, leaves a gap and logs a warning that names both, so that one character does not stop a map (ADR 0111).
- [x] Every font's licence text is in the source tree, the wheel and the sdist. No font whose licence reserves its name
      is changed. The five add under 400 KB.
- [x] `FaceStyle.label_face` takes a carried name as well as a path, so a theme may use one.

### Letters that look written or engraved

- [x] `inscribe` lays settings on a picture as filled letters, in one of four inkings the package
      names (`ENGRAVED`, `PENNED`, `PENCILLED`, `CRAYONED`) or one the caller makes from them.
- [x] No two of the same letter in a line are alike, and one seed paints one picture.
- [x] In a joined face, two letters that touch in the font touch on the paper, straight or along a curve.
- [x] A page painted at twice the scale and brought down is the same writing in the same weight of ink.
- [x] A pen line's ink runs down and is dipped again. A pencil line shows the paper's tooth, and its
      upstrokes are lighter than its downstrokes.
- [x] Captions at 14, 16, 18 and 20 pixels in the roman, the italic and `notebook-cursive` can be read at 1:1.

### Setting text

- [x] A paragraph is wrapped to a measure, flush, centred or with a hanging indent.
- [x] Capitals with small capitals, letterspaced. Raised letters, as in "1st May" and "Wm".
- [x] A line of pieces in different faces and sizes, set as one: aligned by the whole line's width.
- [x] Text along a curve, on the same settings.

### The two defects

- [x] "Rydal" at a `label_pen_width_px` of 3 is as dark at 300 and 450 pixels as at 90, with no dark joins (#285).
- [x] The docs and the docstring say a pen's width is its width at `label_size_px` (#286).

### Everything else

- [x] No golden, docs image or pinned hash moves.

## Out of scope

- Axes, rules, borders and leaders (spec 029).
- Justified text, hyphenation, ligatures and swash alternates.
- The signs for male and female. None of the fonts looked at has them.
- Lettering a map with `inscribe`. A theme may name a face, and the nib writes it.
