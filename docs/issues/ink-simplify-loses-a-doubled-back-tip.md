# Simplifying a line loses the tip where it turns back on itself
GitHub issue: [#287](https://github.com/findlaywebb/pyntpot/issues/287)

`pyntpot.ink.polyline.simplify` holds each point against the endless line through the two ends of a
piece, not against the piece between them. A spur that runs out and comes back along itself is
therefore on the line, and its tip is dropped.

- Seen: `simplify([(0, 0), (0, 2), (0, 1)], 0.1)` gives `[(0, 0), (0, 1)]`. The point at 2 is a whole
  unit from what is kept, ten times the tolerance.
- Found while writing SVG files from shapes, whose own lines use `pyntpot.ink.line_geometry.thinned`
  instead.
- On a map it flattens a few small areas to an out-and-back line with no area, so they are lost. On
  the test place a wood of 1,183 square metres goes that way, and so do two areas of 1,875 and 856.

**The fix below is written and works. It moves the map goldens, so it is to go in with the next
regeneration of the goldens.**

## The fix

In `simplify`, the search for the farthest point becomes a call, `best, bi = _farthest(points, lo, hi)`,
and a point past an end of the piece is measured to that end. A point beside the piece keeps the
arithmetic it has, so that nothing moves by rounding.

```python
def _farthest(points: list[Point], lo: int, hi: int) -> tuple[float, int]:
    """How far the farthest point between two is from the piece that joins them, and which it is."""
    ax, ay = points[lo]
    bx, by = points[hi]
    dx, dy = bx - ax, by - ay
    den = math.hypot(dx, dy)
    best, bi = -1.0, lo
    for i in range(lo + 1, hi):
        px, py = points[i]
        if (px - ax) * dx + (py - ay) * dy <= 0:
            d = math.hypot(px - ax, py - ay)
        elif (px - bx) * dx + (py - by) * dy >= 0:
            d = math.hypot(px - bx, py - by)
        else:
            d = abs(dy * px - dx * py + bx * ay - by * ax) / den
        if d > best:
            best, bi = d, i
    return best, bi
```

This test, for `TestSimplify` in `tests/unit/ink/test_polyline.py`, fails without it:

```python
@pytest.mark.parametrize(
    ("line", "tip"),
    [
        ([(0.0, 0.0), (0.0, 2.0), (0.0, 1.0)], (0.0, 2.0)),
        ([(0.0, 0.0), (0.0, -1.0), (0.0, 1.0)], (0.0, -1.0)),
        ([(0.0, 0.0), (4.0, 0.0), (9.0, 0.2), (4.0, 0.1), (2.0, 0.0)], (9.0, 0.2)),
    ],
    ids=["past-the-end", "before-the-start", "a-spur-with-points-on-it"],
)
def test_a_line_that_turns_back_on_itself_keeps_its_tip(
    self, line: list[Point], tip: Point
) -> None:
    """The tip lies along the piece's own line but past its end, so it is kept."""
    assert tip in simplify(line, 0.5)
```

`_gap` in `tests/property/test_polyline.py` measures to the endless line as well. Measured to the piece,
the property that every dropped point is within the tolerance also fails without the fix.

## What it moves

The share of pixels more than 8 levels out, in the lossless files, each painted with the fix and
compared with the kept one:

| Image | Moved |
| --- | --- |
| Test place, `map.png` | 0.68% |
| Test place, `wash.webp` | 0.69% |
| Test place, `labels-centreline.webp` | 0.08%: the word "Brathay" shifts |
| Test place, `paper.webp` and `pen.webp` | nothing |
| `hero.webp` | 0.42% |
| `how-to/contours.webp` | 0.43% |

With the old function the same tree paints all of these byte for byte. `how-to/route-ink.webp` and
`how-to/water-lines.webp` move too, but were measured only as encoded: 0.7% and 2.2%. The other places
and the themes were not painted, and should be expected to move.

Most of it cannot be told apart by eye: the edges of rivers and woods shift a little. One change on
the hero is plain: a small patch beside the Rothay turns from farmland to wood. It comes from
`pyntpot.maps.cover.wood_rings`, and it is not the wood of 1,183 square metres; why it turns has not been
traced, and it wants a look before the goldens are pinned.

## What it is worth

The lost tips and the lost areas come back, but the maps are not nearer the ground as a whole. Of the
117 rings that differ on the test place, the new area is nearer the source's in 55 and the old in 62.
The sum of the errors falls by about 4%. A lost area comes back roughly: the wood of 1,183 square
metres is drawn as 3,195. No line of the test place's route changed.
