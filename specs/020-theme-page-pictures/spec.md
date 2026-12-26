# 020: the theme page shows what it says

No issue: asked for directly by the maintainer on 2026-12-26.

## What

`docs/how-to/write-a-theme.md` is mostly YAML and prose. The project is visual, so the page should
be too: wherever it describes a look, a picture of that look sits beside the snippet that makes it.
Its closing section also shows each packaged theme on the synthetic Lynmouth preview card, which is
a weak picture and the last place the docs still use Lynmouth (spec 019 moved the tests off it).

## Acceptance criteria

- [x] Each section of the page that describes a visible choice has a picture of it: the first theme,
      the themes by name, how fields merge, colour names, palettes, pigments, binding down
      `extends`, line effects (the presets, a stack of one's own, a reserve, a union), relief, cover
      order, the six pins and a pin's direction. The editor, error and TOML sections stay text.
- [x] Each new figure that shows a snippet paints the page's own, and a test fails when the two differ.
- [x] Each cell is lettered with the field, value or file it shows, and the difference it is there
      for can be seen at page width.
- [x] Each snippet shows its file name, which is the name its picture uses.
- [x] The four packaged themes are each shown on Ambleside and on Oxford.
- [x] No page of the docs shows a Lynmouth picture.
- [x] The image budgets hold without being raised in total, and no existing image's pixels move.

## Out of scope

- Any change to `src/`. The preview fixture, `examples/theme_preview.py` and
  `tests/golden/test_theme_preview.py` stay: they are the only sea, island and coast on one card.
- The other how-to pages.
