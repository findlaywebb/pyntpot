# 033: plan

## Approach

Each picture is one script and one entry in `examples/pictures/astronomy.toml`. What they share is
`observatory_kit.py`: a sheet of old laid paper, ink that is brown where it is thin and black where it pools, pencil, washes, the
period hands, and what the years do to a page. A picture is designed in full-size pixels and proofed at a third.

Each goes through the look loop of the `paint-a-picture` skill at least four times: a proof, a full paint, crops at 1:1, the worst thing named and
fixed. A claim in a margin is worked out from the data before it is written.

## Files

To touch:

- `examples/pictures/observatory_kit.py`: shared by the family.
- `examples/pictures/four_moons.py`, with Galileo's record in `galileo_nights.py`
- `examples/pictures/butterflies.py`, `asteroid_gaps.py`, `solar_spectrum.py`, `planet_hosts.py`
- `examples/pictures/astronomy.toml`: an entry each, at the end.
- `examples/pictures/data/astronomy/`: `asteroids.npz`, its maker and the README.
- What `make_pictures.py` writes: `docs/pictures/`, `tests/golden/pictures/astronomy/` and the nav in `mkdocs.yml`.

To leave alone: `src/`, `painting_kit.py`, the other families, and everything painted today.

## Tests

No new ones. The gallery's own tests paint every script small, hold each picture to its pin, and require each script to have an entry
and each data file a reader. That last one fails until A1, A5 to A7, A9 and A11 to A15 claim the files that wait for them.

## Pictures to come

A line here from each painter who adds one: its script, its data and what it shares.
