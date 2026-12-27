# Lettering: the numbers

The one place for them. Every style points here.

## Which face

Faces and what each is good for are tabled in `docs/reference/letters.md`; `pyntpot.letters.face_names` lists them. What the runs added:

| Use | Face | Size at 1:1 | Inking |
| --- | --- | --- | --- |
| Title on a plate | `engraver-roman`, small capitals | 21 and up | `pyntpot.letters.ENGRAVED` |
| Captions, axis figures | `engraver-roman` | 14 to 20 px | `pyntpot.letters.ENGRAVED` |
| Notes, names, "The", "of", "at" in a title | `engraver-italic` | 14 to 20 px | `pyntpot.letters.ENGRAVED` |
| A script title | `copperplate` | 30 px and up | `pyntpot.letters.ENGRAVED`, wander 0.35 |
| A quick note in the field | `quick-cursive` | 34 px and up | `pyntpot.letters.PENNED` |
| A plain note, pencil numbers | `notebook-cursive` | 16 px and up, 21 where names must be read at once | `pyntpot.letters.PENNED` or `pyntpot.letters.PENCILLED` |

## How it is set

| What | Number |
| --- | --- |
| Small capitals | 0.78 of the size |
| Tracking of capitals | 0.06 to 0.10 em |
| Word space (`word_space`) | 0.15 to 0.2 em in `notebook-cursive` and `quick-cursive`, whose words run together without it |
| Wander | 0.22 engraved, 0.35 copperplate, 1.0 cursive |
| Leading | 1.3 |
| Hanging indent on notes | 1.5 em |
| A dip of ink | fades over about 16 em, and is dipped again at the start of a word |

A title that mixes faces is one `pyntpot.letters.mixed_line`; notes are a `pyntpot.letters.paragraph`; a name along a curve is a `pyntpot.letters.Setting` with a `path`.
