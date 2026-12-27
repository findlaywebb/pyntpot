# 032: A gallery with room for many pictures

Decision record: ADR 0115. Follows spec 026, whose ten showpieces were added by hand.

## Problem

Ten showpieces took ten flat scripts, a table of their shapes in a test, an entry module with a
share of the image budget, a lossless master for each, and prose in two pages that had to say the same.
Some seventy more pictures are coming, in five new families, by several hands at once. `docs/images/` holds 6.78
of its 7.0 MB, and seventy more pins would more than double the golden suite's time.

## Acceptance criteria

- [x] A picture is added with two files by hand: its script, and one entry in its family's file, which holds the
      title, the alt text, the paragraph on how it was painted, and the source and licence of any data.
      One command paints it, makes its thumbnail and writes the pages.
- [x] Two people adding pictures to two families edit no file in common by hand. Adding a family is one file.
- [x] The gallery's first page is a contact sheet: every picture's thumbnail, linked to it. Each family
      has a page. The pages, and their lines in the nav, are generated, and a test fails while they are stale.
- [x] Pictures have budgets of their own, by picture, by family and in all, sized for about eighty at up to
      twice the width a page shows them at. The budgets of `docs/images/` do not change.
- [x] A picture is pinned to its script with no second file to write by hand: exactly on the machine that painted it, and
      within a tolerance anywhere else that every density 2% stronger, or a shift of one pixel, fails.
- [x] The golden jobs can leave the pictures out, and a job of their own can paint them. Without that job the ordinary suite pins them.
- [x] Every picture's script keeps to public names, reads no network and no clock, and draws no
      unseeded number. A file of data is read by some entry, which alone gives its source and licence. No script hides a module of Python's.
- [x] The ten showpieces are gallery pictures, and not one of their pixels moves.
      That was so of the move. The dark hours and the Prelude were painted again afterwards, on purpose (026).
- [x] A command paints a picture, or takes one already painted, and writes it small and as a sheet of
      1:1 crops, beside a reference image if one is given.
- [x] Adding a picture is proved whole in a test, on a tiny family that is not in the gallery.

## Out of scope

- New pictures. A change to any existing one.
- Painting only the pictures a change can move: every picture's job paints them all.
- Loading images lazily on the site.
