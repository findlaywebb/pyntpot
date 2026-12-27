# 0111 — Period lettering: faces by name, filled and inked

Status: accepted

Issues: #285, #286. Follows spec 028. Amends 0068, 0098 and 0109.

## Context

Every picture was lettered in one modern print hand. Playfair's plates of 1786 and Nightingale's of 1858 have an
engraver's roman and italic, Minard's of 1869 a script, and a naturalist's page a quick cursive. A nib runs along a
letter's centre line, so an engraver's thick and thin is lost to it; `Hand.cover` keeps the outline and varies each letter alone,
so a cursive comes apart at its joins.

## Decision

- **Six faces are carried and asked for by name.** `face_names` lists them. `Setting.face` and `FaceStyle.label_face` take a name
  or a path. A word with no suffix that is neither is refused with the nearest name, in a theme with its line.

| Name | Typeface | Licence | As carried |
| --- | --- | --- | --- |
| `print-hand` | Patrick Hand | OFL 1.1 | as before |
| `engraver-roman`, `engraver-italic` | Old Standard | OFL 1.1, no reserved name | subset, no hinting |
| `copperplate` | Pinyon Script | OFL 1.1, no reserved name | subset, no hinting |
| `quick-cursive` | Herr Von Muellerhoff | OFL 1.1, name reserved | whole, unchanged |
| `notebook-cursive` | Homemade Apple | Apache 2.0 | whole, unchanged |

- **A font whose licence reserves its name is not changed**, since a changed one could not keep the name. A test pins its bytes.
  Every licence text is at the root, and `license-files` takes them all into the wheel and the sdist.
- **`inscribe` fills outlines; the nib is as it was.** It is a second way and not a trace, because nothing of a stroke is left in it: no brush,
  no pressure, no marks.
- **One warp runs along the whole line.** A letter is not varied alone, so what touches in the font touches on the paper. A joined face is bent
  along a path point by point, and any other is turned a letter at a time.
- **Ink gains by a blur and a threshold**, by a spread times `1 + 14 / size`. The second term keeps an engraver's hairline, a third
  of a pixel wide at 14 pixels, on the paper. The threshold takes the blur's real sigma, since `blur` rounds its radius, and
  the samples a pixel are chosen so that it always has one.
- **A setting is geometry and an inking is not.** By the rule of 0114 a setting's size, anchor and path are render pixels and an
  inking's lengths are full-size. Every noise is a function of the seed and a full-size place, so a proof lays the print's ink, within 15%.
- **A pen is dipped at the start of a word.** Each word is inked in a window of its own, which also keeps a line's cost to its letters.
- **A character a face lacks is refused**, after its likeness and a letter built from the face's own accent are tried. `Hand` sets the likeness too, and otherwise leaves a gap and logs a warning with the character and the text: a map's names come from outside, so one character must not stop a map (#288).
- **`Hand` refuses a setting with a face, small capitals, a rise or a word space**, and names `inscribe`. To ignore them would letter in the wrong face without a word.
- **`Setting.word_space` is the painter's, and 0 unless it is given.** Three pictures were lettered with every space typed twice to keep `notebook-cursive`'s
  words apart. Its space is 0.35 em beside letters of 0.61, no narrower a share than the roman's, and it kerns no pair with a space; but a
  word's last stroke runs on into the space, and leaves 0.19 em of paper between two words on average and 0.03 at the least, where the roman leaves 0.35 and 0.33. A wider space
  in the face would move every finished picture lettered in it. A `word_space` of 0.35 is a space typed twice; 0.15 to 0.2 is enough.
- **`paragraph` and `mixed_line` take settings and give settings back.** There is no type for a run or a line: a row can still be varied with
  `replace`, and an axis hands its face to every label without knowing of it. No space is stretched and no word broken.
- **A heavy title is a light face with a `weight`**, a share of the type size put on each side of every stroke by its distance from the outline.
  A spread cannot do it: the threshold moves an edge no further than its blur reaches, about a pixel. `CRAYONED` is heavy, and the bold
  of any other is a `replace`.
- **Kerning is read here**, not through a layout library, so a text is spaced the same on every machine.

The subsets were made from the files of the google/fonts repository with

```bash
python -m fontTools.subset SOURCE.ttf --layout-features=kern --no-hinting --name-IDs='*' --output-file=OUT.ttf \
  --unicodes="U+0020-007E,U+00A0-017F,U+0218-021B,U+02C6,U+02DA,U+02DC,U+1E80-1E85,U+1EF2,U+1EF3,U+2010-2015,U+2018-201E,U+2020-2022,U+2026,U+2030,U+2032,U+2033,U+2044,U+20AC,U+2116,U+2122,U+2150-215E,U+2190-2193,U+2212,U+2264,U+2265,U+00B7,U+2640,U+2642,U+2609,U+0391-03C9"
```

## Alternatives

- **IM Fell**, closer to Playfair's own letters. Its name table reserves its name though its licence file does not.
- **One set of fields on `HandStyle` for both ways.** Neither would read half of them.
- **A face on the inking, not the setting.** A title with a roman, small capitals and an italic would be three calls that cannot be centred as one.

- **A dry brush**, white gaps that open along a stroke as the brush runs out. Tried twice. Gaps that follow the ink's own lie ran along the
  letters' edges, like an outline letter's. Gaps along each stroke's centreline were right at 120 pixels, but at 54 they fell under a pixel
  wide and read as hatching. A brush that is right only when very large is not carried.
- **A heavy or square face for posters.** Not carried: a picture that wants square block capitals draws them as strokes.

## Consequences

- The package grows by 348 kB of fonts.
- No golden, docs image or pinned hash moves: nothing that is painted today names a face.
- A caption of 55 letters takes about 0.1 s and a 1400 by 1200 page of 41 lines 5 to 7 s, on a machine shared with other work.
- None of the faces has the signs for male and female. A caller draws them.
- Along a curve whose radius is under about four times the size, a joined face's letters are seen to bend. That was judged by eye, on arcs of 2, 3, 4, 6 and 10 times it.
