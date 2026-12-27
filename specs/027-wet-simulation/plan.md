# 027: plan

## Approach

`ink` only, numpy and Pillow only. The water is solved on a grid a third of the paper's tooth
wide, and the detail is brought in from the paper at full size when the wash dries. The start is
Curtis et al. 1997 (`shallow-water`), with four changes that the prototype settled:

- **No velocity is kept.** A film this thin has no momentum: the flow between two cells is the
  difference of their water levels times how freely the film moves. That drops two fields and the
  relaxation loop, and cannot ring.
- **A dry cell holds the water back** until the film beside it is deep enough (`grip`). That one rule
  gives hard edges, ragged fronts, beads and runs.
- **Two deposits are kept for each pigment**, not one: what *settled* while the wash stood wet, and what
  was *stranded* when the water left. The first goes to the paper's hollows, the second to the edges.
- **Sizing is a number from 1 to 0**, not another solver. Raw paper has no grip, no edge drying, a flow
  that starts only over what the fibres hold, and pigment that lags the water by 45 per cent.

A prototype of all of it exists and was measured; the numbers below are its numbers. They may be
tuned while building only to meet a criterion of the spec, and the ADR then says so.

**Units.** Water: a depth, 1 being a full watercolour wash. Pigment: density. Time: drying times,
1 being how long a depth of 1 takes to dry, 170 steps. Grid lengths below are in cells.

**Scale (the ruling for every engine slice).** Handed a sheet, positions and arrays are render pixels,
lengths are full-size, and the function multiplies them by `sheet.scale`. With no sheet, work at full
size, then multiply the points by the scale. (Also in the `Sheet` docstring and ADR 0114.) Here too. The relief is drawn at full size, brought down to the
sheet, and **evened again**: averaging alone breaks the even spread (at a fifth, a pressure of 0.3 touched 0.20). `WetWash` always
works at full size: what is laid is carried up, and the dried densities are averaged down, so a proof is the print made
smaller. **A proof therefore costs as much as the print** (review, 6).

## Public names (ADR 0110)

`Sheet` gains `kind` and `height`. New: `WetWash`, `Behaviour`, `BEHAVIOURS`, `fill_paths`.

```python
Sheet(w=, h=, gran_px=, kind=None, ...)         # hot, cold, rough, xuan, washi, silk; None is today's sheet
    height: np.ndarray                          # (h, w) float32, evenly spread over 0 to 1; refused without a kind

class WetWash:                                  # wet_wash.py
    def __init__(self, sheet: Sheet, *, tilt: tuple[float, float] = (0.0, 0.0), seed: int = 0) -> None: ...
    def lay(self, *, water: np.ndarray, pigments: Mapping[str | Pigment, float | np.ndarray],
            box: tuple[int, int, int, int] | None = None) -> None: ...
    def fill(self, cover: np.ndarray, pigments: Mapping[str | Pigment, float | np.ndarray], *,
             water: float = 1.0, dryness: float | np.ndarray = 0.0) -> None: ...
    def wait(self, drying_times: float) -> None: ...
    def tilt(self, x: float, y: float) -> None: ...
    def lift(self, cover: np.ndarray, *, strength: float = 0.9) -> None: ...
    def dry(self) -> list[PigmentLayer]: ...

@dataclass(frozen=True, kw_only=True)
class Behaviour:                                # pigment_behaviour.py; each 0 to 1
    granulation: float; staining: float; blossom: float; diffusion: float; source: str

BEHAVIOURS: Mapping[str, Behaviour]             # read-only, by pigment name

def fill_paths(cover: np.ndarray, *, width_px: float, angle: float = 0.0, overlap: float = 0.2,
               scale: float = 1.0, seed: int = 0) -> list[np.ndarray]: ...   # area_filling.py
    # each (n, 2) render pixels, y down, in the order painted
```

**The paper is a `Sheet`, not a type of its own** (review, 5). With no `kind` a sheet draws what it draws today, to the
bit. With one, its height comes from a generator of its own, and `paper` is that height at today's spread (0.115), so
pens, brushes and `paper_plate` land on the same relief.

**Mixing with the old washes.** `wash`, `charge` and `WetWash.dry()` all give layers. They go into one list in
painting order, over one `paper_plate`, and are composited once. An old wash neither wets the solver nor feels it.

`fill` is `lay` for a mask: what a wide brush pressed over an area touches of the paper, smooth where it was loaded, caught
here and there, broken where it was dry.

### `WetWash.lay`: the entry point others build on

A brush hands over one mark at a time, in order, with a `wait` between: a box in the sheet and two named arrays
of the box's shape. With spec 037's `BrushMark` (`box`, `ink`, `water`):

```python
sheet = Sheet(w=2400, h=3600, gran_px=4, kind="xuan")
wet = WetWash(sheet)
for group in passages:  # strokes made in one go
    for stroke in group:
        mark = brush_mark(stroke, sheet)
        wet.lay(water=mark.water, pigments={"pine_soot": mark.ink}, box=mark.box)
    wet.wait(0.03)
```

Both arrays are passed by name, so they cannot be swapped. **Lay a group of marks, then wait once**: `wait` moves everything that is
wet on the sheet, so a wait after each of a hundred strokes costs a hundred passes over the sheet (review, 3).

- `box`: `(x0, y0, x1, y1)` in render pixels, inside the sheet, as `BrushMark.box`. `None` is the whole sheet.
- `water`, the box's shape, not negative: the depth left at each pixel. **0 means the brush did not touch
  there**, so the gaps of a dry brush are zeros at full resolution, antialiased. A quick dark ink stroke is
  about 0.5, a full wash 1, a hanging drop 5 or 6.
- `pigments`, a pigment's name to a number or an array of the box's shape. An amount is a density, 1 being full strength:
  0.6 dries to about 0.6 where it stays. A number is laid wherever there is water. An amount where the water is 0 is
  refused. An empty mapping is clean water.
- **A mark costs its box, not the sheet.** The box is padded out to whole cells and only those cells, and those pixels of the
  one full-size mask of where a brush has touched, are read or written. Whole-sheet arrays of 2,400 by 3,600 are 69 MB a pair, so
  none is made. A whole-sheet call is cropped to where its water is and takes the same path, with 18 cells of room, which is how far the
  dome's blur reaches (review, 7). An empty box does nothing.
- A stroke that is meant to stay dry does not come here: the solver would blur its hairs. Spec 037 lays those over the dried wash.
- A name needs no registry entry to be solved. Only `dry` looks it up, with `pigment`, or uses the
  `Pigment` it was given: keys may be a `str` or a `Pigment`.
- A name with no row in `BEHAVIOURS` behaves as `DEFAULT` (granulation 0.15, staining 0.6, blossom 0.6,
  diffusion 0.4). A map role is one such.

`dry` runs until no water is left, 8 drying times at the most, returns one layer a pigment in the
order first laid, and leaves the wash bare: the next `lay` starts a glaze, a new wash over the paper.

## Modules (new, each under 400 lines)

| Module | Holds |
| --- | --- |
| `pigment_behaviour.py` | `Behaviour`, `BEHAVIOURS`, `behaviour(name)` |
| `paper_kinds.py` | `PaperKind`, the six kinds, `relief` |
| `wet_film.py` | `Film`: the state on the grid, and the ground it runs over |
| `wet_flow.py` | `flow(film, steps)`: one step, the exchange between neighbours, the boxes that are wet |
| `wet_boxes.py` | the boxes that hold the wet parts, and the arrays a step is worked in |
| `wet_burst.py` | the lobes a drop is drawn out into as it is let in |
| `wet_touch.py` | what a brush touches; the edge laid across a dried wash |
| `wet_fronts.py` | the line where a backrun stopped, from the time each cell dried |
| `wet_drying.py` | from the two deposits back to plate densities, in strips |
| `wet_wash.py` | `WetWash` |
| `area_filling.py` | `fill_paths` |

## Numbers

**Paper.** `bumps` is white noise blurred at `0.15` (weight 0.6) and `0.24` (weight 1) of `across`, less that
blurred at `0.55`, over its own spread: irregular bumps about `across` apart, not a lattice. A relief is
the weighed sum, over its spread; `height` is its normal distribution function, from the error function's
rational approximation (Abramowitz and Stegun 7.1.25), so no sort is needed. Measured on 512 by 512, every kind's quantiles lie within
0.025 of even. Half the variance is in features wider than 1.56, 1.30 and 1.29 teeth on hot, cold and rough paper.

| kind | broad (2.3 tooth) | tooth | fine (0.42 tooth) | fibre | depth | tooth × | sizing | rim | cockle |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hot | 0.55 | 0.55 | 0.62 | 0 | 0.30 | 0.8 | 1 | 1 | 0.7 |
| cold | 0.28 | 0.90 | 0.45 | 0 | 0.75 | 1 | 1 | 1 | 1 |
| rough | 0.35 | 1.00 | 0.34 | 0 | 1.25 | 1.6 | 1 | 1 | 1 |
| xuan | 0.35 | 0.60 | 0.20 | 0.7, 7 teeth long | 0.12 | 0.67 | 0 | 0 | 0 |
| washi | 0.35 | 0.25 | 0.20 | 1.2, 16 teeth long | 0.25 | 0.67 | 0.35 | 0.3 | 0.4 |
| silk | 0 | 0 | 0 | a weave of 2.9 by 3.3 px, slubbed | 0.25 | 0.67 | 1 | 0.12 | 0 |

Fibres are lines drawn with Pillow, at random angles and bends, blurred by 0.8. `touched` is
`clip((height - (1 - p)) * 4.5 + 0.5, 0, 1)` (2.6 on silk). For a `pressure` of 1 or more, `p` rises across the
edge as `clip((c - 0.5) * 2.2 + 0.62, -0.2, 2) * pressure`; under 1 it is the pressure times the cover.
`c` is the cover blurred between 0.13 and 0.53 of the tooth, by a slow field, so an edge is clean in
one place and lacy in another. `light` is the slope of the relief blurred by 1.3, through `tanh`.

**Grid.** `cell = max(round(tooth / 3), 3)` full-size pixels. `down` is Pillow's box resize over whole cells of
`cell * scale` render pixels.

**Steps.** 170 to a drying time, not the prototype's 340, with every rate below doubled and the cap on a flow at 0.42 of the giving cell:
half the time (review, 1). It shifts the look, so it was fixed first and the looks tuned after. **A cell is 3 px at the least**, or
xuan's 6 px tooth would solve at 2 px and take over twice as long (review, 2). The rates below are the prototype's, at 340.

**The sheet dries.** Damp falls over the whole sheet, wet boxes or not, and `wait` runs on when the water is gone (review, 4).

**One step**, on each box of wet cells, along y then x:
- level: `water + 0.008 * depth * sizing * height + cockle * damp`. The cockle is the sheet buckling as it wets: two sizes
  of `bumps` (46 and 17 cells, 0.7 and 0.5), times `0.09 * sizing` and the kind's own.
- flow: the drop in level plus the tilt, times `0.24 * min(1.6 d² + (0.1 + 0.9 raw) d, 1)`, times the root of the two cells' ease,
  times the gate; held to 0.22 of the giving cell's water. `raw = 1 - sizing`; `d` is the giver's depth less `0.10 * raw`.
- gate: `max(12 * water there, clip((d - grip) * 5, 0, 1))`, `grip = 0.5 * sizing * exp(0.6 noise) * (1 - 0.82 damp)`.
- pigment: upwind with the flow, times `1 - 0.45 raw`, and mixed between neighbours at `0.02 + 0.05 diffusion + 0.05 raw`
  of the shallower one's water. No cell can give more than it has.
- drying: `0.92 / 340` a step, times an uneven field (`exp(0.17 noise)`), plus `7 * rim` times the share of dry paper within
  about 2.5 cells. The paper drinks 0.02 of the water a step until it is damp, and dries over about one drying time once bare.
- scour: `clip(1.6 * flow + 0.02 * min(water, 1), 0, 0.25)` times `(0.35 + 1.1 blossom)(1 - 0.8 raw)` of both deposits goes back into the water.
- settling: `0.016 * (0.08 + 1.2 granulation) + 0.012 raw`, more in the hollows. Under a depth of 0.006 a cell is dry, and
  what it still holds is stranded.
- the wet boxes, the grip and the drying at edges are found afresh every 6 steps, with 8 cells of room: more
  than anything travels in 6. Boxes split where a gap is over 18 cells, so two far washes cost two small ones.
- `lay` rounds the water it adds into a dome (two blurs, 6 and 2.5 cells, inside the touched cells, the total kept). Without
  it a flat-topped drop leaves a dark line down its middle.
- `lift`: with `m` the touched share times `strength`, water loses `m`, suspended pigment `m (1 - 0.6 staining)`, deposits
  `m (1 - staining)`.

**Back to the plate.** The wet area is where a brush touched, or where the relief lets the reach of the water in.
Each deposit is laid as `up(mass / down(weight)) * weight`, which keeps its total in every cell:
- settled: `exp(1.44 * 2 granulation * sqrt(depth) * pit)`, `pit = (1 - height)² - 1/3`, so hollows are few and deep;
- stranded, up to 1.15 times its own neighbourhood: `exp((0.1 + 1.2 granulation) * pit)`;
- the rest of what was stranded, the pile at the edge: `0.05 + exp(-d / 0.14 tooth) + 0.35 exp(-d / 0.5 tooth)`, `d` the distance to dry
  paper, or to an edge laid across a wash that had already dried;
- on raw paper the first two follow the fibres instead, `exp(0.4 (height - 0.5))`.
`up_frayed` reads the grid at a place pushed aside by the relief, 0.16 of a tooth, so a front frays on the paper
and not on the cells. The densities are clipped to 0 to 1 only here.

**Brushwork.** Rows `width * (1 - overlap)` apart, each unevenly, there and back, cut where the area
is, with a wobble of 0.09 of the width. The function returns paths and no more. What a brush does along one, its
pressure, its load running out, its hairs, is spec 037's: `BrushStroke(points=path, ...)`. The prototype had a footprint of
its own for this; it is dropped.

**Behaviours.** MacEvoy's measured ratings, each 0 to 4, the mean over the paints of one name, divided by 4.
"guide to watercolor pigments", handprint.com, revised 2015, whose key defines the four: granulation 0 liquid to
4 granular, staining 0 to 4, blossom 0 to 4 when rewetted, diffusion 0 inert to 4 wet in wet. Read 2026-12-27.

| pigment | Gr | St | Bl | Df | from |
| --- | --- | --- | --- | --- | --- |
| ultramarine | 1.8 | 2.3 | 2.4 | 1.4 | PB29, 16 paints |
| cerulean | 1.7 | 1.8 | 2.4 | 1.7 | PB35 and PB36, 9 |
| burnt_sienna | 0.8 | 2.7 | 2.5 | 1.3 | 12 |
| raw_sienna | 0.7 | 1.9 | 1.9 | 1.6 | 7 |
| yellow_ochre | 0.5 | 1.7 | 2.0 | 1.3 | 10 |
| sap_green | 0.9 | 2.9 | 2.7 | 1.4 | mixtures, 7 |
| indigo | 0.8 | 3.2 | 2.2 | 2.2 | mixtures, 4 |
| perylene_maroon | 0 | 4 | 3 | 1 | PR179, 2 |
| quinacridone_rose | 0 | 3 | 3 | 2 | PV19, 2 |
| paynes_grey | 0 | 2.5 | 3 | 3 | mixtures, 2 |
| chinese_white | 0 | 2 | 2 | 1 | PW4, 5 |
| titanium_white | 0 | 2 | 2 | 2 | PW6, 1 (the buff one left out) |
| potters_pink | 0 | 1 | 2 | 2 | PR233, 1 |
| naples_yellow | 0 | 0.8 | 1.8 | 1.8 | modern mixtures, 5 |
| pine_soot | 1 | 4 | 4 | 1 | **by analogy**: a lamp black in watercolour, PBk6, 1 |
| oil_soot | 0 | 2 | 3 | 4 | **by analogy**: lamp black, PBk7, 2 |
| cinnabar | 1 | 4 | 4 | 1 | **by analogy**: genuine vermilion, PR106, 1, the same mercury sulphide |
| lead_white | 0 | 2 | 2 | 1 | **not measured**: taken as chinese_white |
| blue_verditer, azurite, malachite | 3 | 1 | 2 | 1 | **not measured**: coarse ground copper colours, by judgement |

Potter's pink is widely said to granulate, and the one paint rated here is given 0. The table keeps the rating; if a picture wants
grain it passes a pigment of its own. A mean over one or two paints is one person's reading of one or two tubes, and `source` gives the
count.

`source` says whether a row is rated, by analogy or not measured. The means are taken again from the pages when the
table is written, and a test pins them.

## Files to touch

- The eight new modules; `sheet.py` (`kind`, `height`) and `paper.py` (a sheet of a kind is lit from one side); `__init__.py` (four exports)
- `tests/unit/ink/test_pigment_behaviour.py`, `test_paper_stock.py`, `test_wet_flow.py`, `test_wet_wash.py`,
  `test_wet_wash_looks.py`, `test_wet_wash_refusals.py`, `test_area_filling.py`; `tests/unit/test_public_api.py`
- `tests/architecture/public_surface.txt`; `docs/reference/ink.md` (four directives, under a heading "Wet washes")
- `docs/explanation/references.md`: `thin-film` (Curtis 1997; Chu and Tai 2005 for absorbent paper),
  `edge-pinning` (Deegan et al. 1997, *Nature* 389, 827-829), `pigment-behaviour` (MacEvoy 2015)
- `docs/decisions/0110-wet-simulation.md` and its row; `GLOSSARY.md` (paper kind, sizing, wet wash, drying time, cockle)
  and the generated glossary

## Files to leave alone

- `washing.py`, `charging.py`, `cell_washing.py`, `bloom.py`, `shallow_water.py`, `noise.py`, `compositing.py`: every picture made today is made by these.
- `pigment_table.py`, `pigment_registry.py`: pigments are added elsewhere. A test checks that every row of `BEHAVIOURS`
  names a registered pigment, or is on a short list of names that are not registered yet.
- `maps/`, `letters/`, `examples/`, `docs/images/`, `tests/golden/`, `docs/explanation/how-the-wash-works.md`.

## Test plan

Plates of 420 by 420 at a tooth of 9: one wash takes about 1.5 seconds, so the look tests share a few module-scoped,
read-only dried washes. What the prototype measured, and what the test asks:

| Criterion | Measured | Asked |
| --- | --- | --- |
| rim over middle: hot, cold, rough | 1.06, 1.14, 1.29 | cold and rough over 1.1 |
| rim over middle: silk, washi, xuan | 0.92, 0.69, 0.68 | under 1 |
| 90 to 10 per cent of an edge, dry and wet paper | 4 px, 45 px | wet over 5 times dry |
| drop at 0.65 drying times: centre, ring | 0.29, 1.51 | under 0.5, over 1.25 |
| steepest rise, drop at 0.15, 0.4, 0.65, 0.85 | 0.11, 0.14, 0.19, 0.28 | rising |
| correlation with height: ultramarine, quinacridone | -0.76, -0.14 | under -0.5, over -0.3 |
| foot over head at a slope of 0, 0.15, 0.4 | 1.00, 1.53, 2.52 | 0.9 to 1.1, over 1.2, over 2 |
| bare share at an overlap of 0.05, 0.15, 0.3 | 5.4, 3.2, 2.2 %, with the footprint since dropped | falling, under 10 %, by the width swept |
| past the brush on xuan, 9 px out: share wetted, density over the stroke's | 0.82, 0.22 | over 0.6, under 0.5 |
| steepest side of a crossing on xuan, wet and dried | 0.029, 0.062 | dried over 1.5 times wet |
| share left by lifting: ultramarine, indigo, perylene maroon | 0.54, 0.62, 0.74 | maroon over 1.2 times ultramarine |
| pigment kept through a wash | 1.0000 | within 0.001 |

- A mark laid by its box dries to the same picture as the same mark in whole-sheet arrays, exactly.
- `wet_flow` alone: a level pool on level paper stays put; a pool on dry sized paper stays in its cells; water never
  rises; total pigment holds over 200 steps from random states (Hypothesis, on a 24 by 24 grid).
- Two far washes on one paper dry to what each dries to alone, inside its own box.
- Refusals: one parametrised test a method. The caller's arrays are not changed.
- Each test is watched failing first, by breaking the one rule it is about (no grip, no rim, no scour, no pit).

## Risks

- **Cost.** Criterion 12 took 19 seconds and 0.57 GB in the prototype, on a busy machine. A worked plate of the same size, four pigments
  dropped wet in wet and five backruns, took **42 seconds**, over the target. The room is in reusing buffers in the flux, and
  that comes before any idea of threads. A plate of 2,400 by 3,600 has three times the area.
- **Not prototyped:** laying by box, another scale, and a mark from spec 037's brush. Each is built and measured before the looks are tuned.
- **A loaded edge is jagged too evenly**, silk and washi dry with dotted edges, and a late backrun's rim beads black. These
  are the known faults against the scans, with wet-in-wet drops too oval and soft, and granulation a little too strong and leathery. Silk's weight is spread over too few touched pixels; the floor on
  `down(weight)` is the first thing to try.
- **Large pale washes can craze** where the film breaks into puddles as it dries. `airy` and the ease were cut to 0.17 and 0.28 for this.

## Delegation

None. The solver and the way back to the plate are tuned against each other, by one pair of eyes.

## Decisions

- **`WetWash` is an object with verbs**, not a list of stage records. A painter decides the next stage by looking at the last,
  and a loop over strokes reads as a loop. The cost is that a wash cannot be serialised.
- **The paper stays one type.** The first plan had a `Paper` beside `Sheet`; review showed it was one concept too many for a caller, and
  that a `kind` could be added without moving a draw.
- **Behaviours sit in their own table.** `Pigment` says what a colour is, and is public and frozen; how it moves is asked only here.
- **The decision that will age worst** is the time unit. A drying time is 170 steps whatever the tooth, so
  a wash on a coarse tooth spreads further in pixels in the same time. It was kept because it makes the cost the same at any size.
