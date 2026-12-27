# 036: Six abstracts

The first six pictures of the gallery's `abstracts` family (spec 032). They show data to nobody, so colour, tone and
placing have to carry them.

## Problem

The showpieces of spec 026 were too clean: edges cut by a knife, flat tone, and compositions that sit in the middle of the
sheet and fill it. An abstract has no subject to hide that behind.

## The six

| Script | Picture | Where the hand shows |
|---|---|---|
| `marbled_endpaper.py` | A marbled endpaper: stone, comb and curl, and its ghost on the facing leaf | a comb set unevenly, a sheet that stuttered, a bubble, a corner that did not take |
| `broken_discs.py` | Wheels of colour in quarters that do not meet | each quarter from a centre of its own, corners as a brush leaves them, streaks, backruns, a run of wet blue |
| `magic_squares.py` | A mosaic of squares drifting from dark to light, after Klee (died 1940) | squares miss their pencil lines, some are laid twice, one bled |
| `attractor_drypoint.py` | A strange attractor as a drypoint | burr on one side of each line, a wiped plate, a slip, a corner scraped down |
| `ink_in_water.py` | Floating ink: rings blown out of shape | uneven rings, a doubled print, a place where a sleeve dragged it |
| `floor_rubbing.py` | Floorboards, string and sacking brought up by rubbing with crayon | only where the arm went, the sheet moved before the red |

## Acceptance criteria

- [ ] Each script takes `size=`, is 2,400 to 3,000 px on its long side by default, and paints in under 90 s on a machine to itself.
      The first two are so: the long sides are 2,860 to 3,000 px. The third is not shown: no time was kept from a machine to itself, and on
      one shared with other work the six took 154 to 252 s each by the clock.
- [x] Each has its entry in `examples/pictures/abstracts.toml` and its picture in the gallery, inside the budgets of ADR 0115.
- [x] No picture fills its sheet: at least a fifth of each is bare paper or a bare plate, tested.
- [x] No picture is centred: the middle of its darkness lies at least 3 per cent of the sheet from the sheet's own middle, tested.
- [x] A small proof is of the same picture as the print, tested: what composes a picture is drawn from a generator of its own.
- [x] The marbling is right: a drop keeps its area as others push it, tested.
- [x] No title says "after" of a painter in copyright, no picture copies a composition, and none has words on it.

Two more have joined the family since, both painted with `WetWash`: `colour_beginning.py`, a weather in the manner of Turner's colour
beginnings, and `crackled_glaze.py`, a dish of crackled ware. The tests of the bare paper, the balance and the proof cover them too.

## Out of scope

- Any change to `src/`. The entries of the picture list that wait for the wet simulation or a drypoint needle.
