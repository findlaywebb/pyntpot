# 034: Data by hand

Follows spec 032 (the gallery), 028 (the faces) and 029 (the draughtsman's lines).

## Problem

The gallery's charts were too clean and sharp to have been drawn by hand. The charts of the nineteenth century were: on stone, with a
pen, a brush and a crayon. Four of them, drawn again from their numbers, show what the library's pens, tints and faces are for.

## Acceptance criteria

- [x] The march on Moscow (Minard 1869). Eight widths read back off the painted bands are within 5% of the table, and four
      temperatures within a degree.
- [x] The causes of mortality (Nightingale 1858). Five radii read back off the picture give rates within 2% of the table.
- [x] The deaths about Broad Street (Snow 1855). Every death in the file has a bar, the kerbs lie on the map's own, and the
      edge of the wash is worked out from walking distances and not drawn by eye.
- [ ] Two or three of the plates W. E. B. Du Bois and his students drew for Paris in 1900. Lengths or angles read back off each are within 2% of
      the table.
      Three are painted. Not met for three of the twenty numbers, all of them narrow or short, where the pen's own line
      counts: a wedge of 5.5 per cent reads 5.66, and strips for 21,186 dollars and 8,025 people read 20,353 and 7,513. The
      other seventeen are within 1.1%.
- [x] Names and titles are spelt as the source spells them. What is ours and not the source's is said to be.
      The three plates after Du Bois are the exception: their wording about people is in today's language, and each entry says so.
- [x] At 1:1 no line is ruler-straight at one weight, no fill is flat, and no fill meets its outline all the way round.
- [x] Each picture is in the gallery within its budgets, and its entry gives the data's source and licence.

## Out of scope

- A facsimile. No seal, signature or printer's name is copied.
- New public API: what the charts share is a kit beside the scripts.
