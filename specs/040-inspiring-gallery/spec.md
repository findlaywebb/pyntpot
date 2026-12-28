# 040: A gallery that is hung

Follows spec 032 (ADR 0115), which made the gallery's registry, pages and budgets. ADR 0120 is written first. What was considered and thrown out is in `concepts.md`, how it is built in
`plan.md`. A prototype on 62 pictures, outside the repository, is the reference for how it looks. The user has seen and approved it, without its index by colour.

## Problem

The gallery is a contact sheet and seven long pages for 76 pictures. Every picture has the same size and the same weight, a picture has no
address of its own, and nothing shows what a visitor cannot see for himself: the stroke at full size, the order the paint went down, the number behind a dab.

The user asks for a gallery that inspires, with interactivity and navigation that fit the theme, and that is **not gimmicky**. So every
interaction has to show something about a picture that cannot be seen without it, or make one easier to find or compare. If a feature needs explaining, it goes.

## What it is

One gallery, at the addresses it has now. The Markdown pages in `docs/pictures/` stay what they are: GitHub shows them, and the nav, the link check and the search read them. On the
site the same addresses show the hang.

- **The hang**, `pictures/`: walls of one picture alone, two of unequal size or three small ones, with details at actual size between them. It has the first few walls
  of each room and leads to the room.
- **A room**, `pictures/<family>/`: every picture of the family, hung.
- **A page for each picture**, `pictures/<family>/<name>/`: the picture, how it was painted, its data, its script, what it was painted with, and up to three others to see beside it, each with the reason.
- **The close view**: the sheet at full size, in a window that scrolls. It zooms out to the whole sheet and in to four times full size.
- **The stages**: the sheet as it stood after each painting call of its own script, and after each layer of a stack laid in one call.
- **The readings**, on the three pictures whose numbers are drawn and not lettered: the number behind a bar or a dab.
- **The index**: every picture small, by room or by what it was painted with, narrowed by typing.

## Acceptance criteria

Pictures and pages

- [ ] A picture is still added with two files by hand, its script and its entry. An entry with none of the new keys gets a page, a place in
      its room by rule, and a place in both indexes.
- [ ] Every picture has an address of its own. A spot in the close view and a search in the index have one too.
- [ ] Every page is written from `examples/pictures/*.toml`, the scripts and the pictures. There is no other list of pictures.
- [ ] Every address that works today still works: each page, and each heading's `#address` on it. A search result lands on the picture it names.
- [ ] `mkdocs build --strict` passes with and without the full-size files.

In use

- [ ] A picture as wide as the window is the first thing on the first page, and the first room's name is on the first screen of a laptop.
- [ ] Nothing moves, fades or plays unless asked. Scrolling scrolls, back returns to the same place, a link opens in a tab.
- [ ] Everything works from the keyboard, with focus always visible, and closing the close view returns focus to where it was opened from.
- [ ] The close view zooms by wheel, trackpad, two fingers, button and key, about the spot that is pointed at. The small picture that shows where you are is there when some
      of the sheet is out of the window, and gone when none is. How near it is is in the address, and an address without it is full size.
- [ ] On a phone the close view drags and pinches, and no target is under 24 pixels. Buttons, sliders and the bar's names are at least 44 high.
- [ ] No page is wider than its window from 360 pixels up.
- [ ] A picture that is slow to come has its place and its tone meanwhile. One that is lost is asked for again, so that it comes without a refresh, and never without end.
- [ ] A stage is there before the slider is touched, and where it is not yet, the slider says that it is still loading.
- [ ] Without JavaScript every picture, detail, text, table of figures and index is there, and no control that does nothing.
- [ ] Every picture has its alt text, every page one first heading, and every slider says its value.
- [ ] No page asks anything of another site: no CDN, font service or analytics.
- [ ] Every page has a way out to the rest of the site.
- [ ] The wall is one pale colour in both of the site's schemes, because the pictures were chosen on it.

Truth

- [ ] A stage is a sheet the script made, or one layer of a stack it laid in one call, where the layers laid singly come to the same sheet. A picture whose script gives fewer than four has no slider.
- [ ] A reading is exact: its number is one the script draws, and its place comes from the scales the script draws with. A picture that letters its numbers needs none.
- [ ] A detail is cut from the full-size paint and shown pixel for pixel.
- [ ] A close view is of the picture beside it. One painted before the committed picture changed is not shown.

Publishing

- [ ] A push to `main` publishes at once. Painting what is missing comes after it and publishes again, and the job proves that the second went live.
- [ ] An older site never goes over a newer one. A picture that fails to paint is named, and stops no other.

Weight

- [ ] Plain JavaScript in one file under 20 kB, with no framework and no build step.
- [ ] The repository grows by the details and the rooms' names alone, inside the budgets of ADR 0115, which do not change.

## Out of scope

- New pictures, or a change to one or to its script.
- The look of the rest of the site, and `docs/pictures/*.md` as GitHub shows them.
- An index by colour, names of colours, dabs. Two pictures side by side.
