# 035: plan

## Approach

**One helper for the family**, `nature_kit.py`: a `Plate` is painted in windows (`Patch`), so that a wing or an egg costs what its own size does, and
lengths are said in full-size pixels at any scale. A subject with a method of its own has its own helper beside it.

**The drawing comes first.** Each subject is drawn large as outlines, looked at, and corrected against the species before it is
coloured. The butterflies and the rose are SVG files with a class on every kind of part, each written by a `make_*.py`
beside it, so that the drawing can be read, changed and made again. The right wings alone are drawn; `placed` turns them over and `vary` makes the pair
differ. The rose's leaves and open flowers are sheets bent in space and seen from in front, which foreshortens them truly.

**Form is made of marks.** In each plate: a thin tint that strays from its line, then shade in dots or in strokes that follow the form, then body
colour where the light falls, then the few lines. The light is from the top left throughout.

**Data.** Sizes come from `eggs.json`, words from `texts.json`. The drawings are ours, so their entry gives them as such.

## Files to touch

- `examples/pictures/`: `nature_kit.py`; `birds_eggs.py`, `egg_kit.py`, `egg_table.py`; `butterfly_drawer.py`, `butterfly_kit.py`;
  `form_kit.py`; `dog_rose.py`; `field_notebook.py`; `natural-history.toml`
- `examples/pictures/data/nature/`: `make_butterflies.py` and `butterflies.svg`; `make_rose.py` and `dog-rose.svg`;
  `make_notebook.py` and `notebook.svg`; `README.md`
- Written by `make_pictures.py`: `docs/pictures/natural-history/`, `docs/pictures/natural-history.md`, `docs/pictures/index.md`, the
  nav in `mkdocs.yml`, `tests/golden/pictures/natural-history/`

## Files to leave alone

- `src/pyntpot/`: an engine fault is reported, with its smallest example
- The other families' scripts, files and pages, and `painting_kit.py`

## Checks

The gallery's own tests cover a new picture whole: `tests/docs`, `tests/architecture`, `tests/examples/test_pictures.py`, and the pin
in `tests/golden/test_pictures.py`. What they cannot say is whether it is any good: each plate goes through the look loop
(`examples/look.py`) beside a period work, at 1:1, for at least four rounds.
