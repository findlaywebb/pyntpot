# 036: plan

## Approach

Scripts and helpers only. A picture's tone comes from arrays the script works out, and `composite` lays them as pigments: the engine's
pigments, glazing, paper and `charge` are used as they are.

- **`abstract_kit.py`**: a page with a relief of its own (`Ground`), noise by share of the picture (`clouds`) and by pixels (`grain`).
- **`marbling_kit.py`**: drops, combs, curls and breath, each undone exactly, so a pixel is traced back to the drop it
  came from. The endpaper and the ink use it.
- **`dab_kit.py`**: a patch of watercolour with a brush that empties, and lines in the engine's own pencil. The discs and the
  squares use it.
- The rubbing has its floor to itself, and the drypoint has its needle to itself. A drypoint nib in the engine would replace `_bitten`.

What composes a picture is drawn from `default_rng(SEED)`; paper and grain, whose draws depend on the size, come from
another. Otherwise a proof is of another picture.

## Files to touch

- `examples/pictures/`: the six scripts, the three kits, `abstracts.toml`
- `tests/examples/test_abstracts.py`, `tests/examples/test_marbling_kit.py`
- Written by `make_pictures.py`: `docs/pictures/abstracts/`, `docs/pictures/*.md`, the nav in `mkdocs.yml`, `tests/golden/pictures/abstracts/`

## Files to leave alone

- `src/`, `painting_kit.py`, the other families and their pictures

## Tests

The gallery's own tests take each entry up as it is written. The two new files hold the criteria a picture can be measured by.
