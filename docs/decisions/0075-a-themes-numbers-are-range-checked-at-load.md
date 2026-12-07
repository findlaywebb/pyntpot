# 0075 — A theme's numbers are range-checked at load

Status: accepted

Issue: #206. Amends ADR 0069, whose check rules end "Numeric ranges are not checked at
load; the compose step's existing checks on `opacity` remain", and whose schema section
states no bounds. Everything else in 0069 stands.

## Context

A theme's keys, types, choices, brush ids and colours are checked when it loads, each
problem with its file, key and line. A number was not checked against what its reader can
use. `card.display_px: -5` and `route_ink.opacity: 2.0` loaded; the second was refused
only when the route was composed, after the fetch and the paint, with no file or line, and
the first failed deep in the card's geometry. Most readers do not fail at all: they raise a
count to one, or clip a share into 0 to 1, so the number painted is not the number written
and nothing says so.

## Decision

1. **One table.** `maps.theme_ranges.STYLE_RANGES` holds the range of each ranged field,
   by its key path in a theme, beside `theme_vocab`'s tables and in their shape. A `Range`
   has a closed lower bound (`low`), an open one (`above`) or neither, and an upper bound
   (`high`) or none. The style groups' dataclasses are not touched: `BrushStyle` and
   `PaperStyle` are `ink`'s, which a theme rule should not reach into.
2. **A range is the reader's.** A field gets a range only from the code that reads it:
   outside the range the reader raises or divides by zero (a negative seed handed to
   `numpy.random.default_rng`, a card of no pixels, a WebP quality over 100, a grid cell
   of no metres), or replaces the value with the nearest bound (a share clipped into 0 to
   1, a count raised to one, a length that is off at or below nought). One range,
   `paper.grid_opacity`, rests on the field's documented "0 to 1" alone. A field whose
   reader takes any number as written has no range.
3. **Checked with the other values.** `theme_checker` checks each converted number, and
   each item of a fixed tuple, against its field's range. A value outside it, or one that
   is not finite, is a `ThemeProblem` at its key and line and is left out of the checked
   table, like a value of the wrong type: `my-theme.yaml:9: route_ink.opacity: 2.0 is not
   from 0 to 1`.
4. **Written into the schema.** `theme_schema` writes each range at its field as `minimum`,
   `exclusiveMinimum` and `maximum`, each item of a fixed tuple alike, so an editor flags
   the value before the theme is loaded. Both committed copies are regenerated.
5. **A style built in Python is not checked.** The table is a rule for theme files. The
   compose step's own check on `opacity` stays for a style built in Python.
6. **Three tests hold the table.** Every key path is a numeric field of the model; every
   default lies in its range; every packaged and example theme loads.

## Alternatives rejected

- The range in each dataclass field's `metadata`. It would put a theme-file rule on `ink`'s
  dataclasses, spread across four modules, two of them near the 400-line budget, where one
  table reads at a glance and matches `EFFECT_RANGES` and `theme_vocab`.
- `Annotated[float, Ge(0), Le(1)]` on the fields. `ink` imports no pydantic (ADR 0015), and
  the bounds would then also bind a style built in Python, which is a wider change than
  the issue asks for.
- A range for every numeric field. Most strengths, multipliers and lengths are read as
  written, and a bound nobody can point to in the reader would refuse themes that work.

## Consequences

- A theme that held a value outside a range loaded before and is refused now. For a value
  the reader clipped, the fix is to write the bound, which is what was painted.
- The fields left without a range, and so still unchecked, are the ones whose reader
  neither fails nor clips: most of `wash`, `brush`, `ribbon` and `cover`, the `nib`
  widths, the `basemap` distances and the keyed seeds (`bloom_seed`,
  `silhouette_deform_seed`, `ink_seed`, `label_seed`), which take any whole number.
- A rule between two fields, such as `ribbon_min_m` at or below `ribbon_max_m`, is not
  checked.
- `docs/reference/style-fields.md` lists the ranges, held to the table by a test.
