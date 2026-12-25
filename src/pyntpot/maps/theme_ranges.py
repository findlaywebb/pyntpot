"""The range each numeric theme field must lie in, held once, by key path.

Key names: `Range`, one field's bounds, with the problem a value outside them is and the
JSON Schema keywords that say the same; `STYLE_RANGES`, the range of each ranged field of the
style groups, by its key path in a theme; `range_at`, the range at a key path, if it has one.

A range is the one its field's reader accepts, read from the code that consumes the field: a
value outside it makes the reader raise or divide by zero, or is replaced by the reader with
the nearest bound, so the number written would not be the number used. A field whose reader
takes any number as written has no entry here and is not range-checked. A fixed tuple's
range is each of its items'.

Checks nothing itself and reads no theme: `theme_checker` asks `range_at` for each leaf it
has converted, and `theme_schema` writes each range into the schema. It does not hold a line
effect's ranges, which are `ink`'s `EFFECT_RANGES`, a cover pigment's transparency, which its
own type bounds, or any rule between two fields, such as a least value below a greatest.
A style built in Python is not checked against this table.

Invariants: every key path names a numeric field of the style model, and the packaged
default of each lies inside its range (both held by test); a range has a lower bound, an
upper bound or both, and its lower bound is closed or open, never both.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass, fields
from types import MappingProxyType

from pyntpot.maps.style_placement import PlacementStyle


@dataclass(frozen=True, kw_only=True)
class Range:
    """The bounds one numeric field's value must lie in.

    Attributes:
        low: The least value allowed, or `None` for no closed lower bound.
        high: The greatest value allowed, or `None` for no upper bound.
        above: A value every allowed value is greater than, or `None`; the open lower
            bound, given in place of `low`.
    """

    low: float | None = None
    high: float | None = None
    above: float | None = None

    def problem(self, value: float) -> str | None:
        """What is wrong with `value`, or `None` when it lies in the range.

        Args:
            value: The number a theme gave. A value that is not finite is never in a range.

        Returns:
            The message for a theme problem, naming the value and the bounds.
        """
        inside = (
            math.isfinite(value)
            and (self.low is None or value >= self.low)
            and (self.above is None or value > self.above)
            and (self.high is None or value <= self.high)
        )
        return None if inside else f"{value!r} is not {self.words()}"

    def words(self) -> str:
        """The range in words: `from 0 to 1`, `0 or more`, `more than 0` or `100 or less`."""
        if self.low is not None and self.high is not None:
            return f"from {self.low:g} to {self.high:g}"
        lower = (
            f"{self.low:g} or more"
            if self.low is not None
            else (f"more than {self.above:g}" if self.above is not None else "")
        )
        upper = f"{self.high:g} or less" if self.high is not None else ""
        return " and ".join(part for part in (lower, upper) if part)

    def schema(self) -> dict[str, float]:
        """The JSON Schema keywords that state the range, bounds as they were given."""
        keywords = {
            "minimum": self.low,
            "exclusiveMinimum": self.above,
            "maximum": self.high,
        }
        return {name: bound for name, bound in keywords.items() if bound is not None}


#: A share: the reader clips it to 0 to 1, or refuses a value outside.
_SHARE = Range(low=0.0, high=1.0)

#: A seed handed straight to `numpy.random.default_rng`, which refuses a negative one.
_SEED = Range(low=0)

#: A count or a length the reader takes as nought when it is below nought.
_NOT_NEGATIVE = Range(low=0)

#: A whole number the reader divides by, multiplies a size by, or raises to at least one.
_AT_LEAST_ONE = Range(low=1)

#: A length the reader divides by.
_POSITIVE = Range(above=0)

#: The lossy WebP encoder's quality scale; it refuses a value outside.
_QUALITY = Range(low=0, high=100)

#: The range of each ranged field, by key path. Each comment names the reader.
STYLE_RANGES: Mapping[tuple[str, ...], Range] = MappingProxyType(
    {
        # ink.io.save_webp hands both to the encoder.
        ("paper", "webp_quality"): _QUALITY,
        ("paper", "paper_quality"): _QUALITY,
        # ink.sheet seeds its generator with it.
        ("paper", "sheet_seed"): _SEED,
        # The field's own contract, "0 to 1"; ink.paper scales the grid's darkening by it.
        ("paper", "grid_opacity"): _SHARE,
        # ink.compositing.km_rt clips a transparency into 0 to 1, as a cover pigment's is.
        ("paper", "km_transparency"): _SHARE,
        # ink.washing granulates only above nought.
        ("paper", "gran_gamma"): _NOT_NEGATIVE,
        # ink.washing clips the heavy pigment's share to 0 to 0.9.
        ("wash", "separation_share"): Range(low=0.0, high=0.9),
        ("wash", "separation_transparency"): _SHARE,
        # maps.painter.water clips both to 0 to 1 and raises the elongation to 1.
        ("wash", "sea_variation_amount"): _SHARE,
        ("wash", "sea_variation_streak"): _SHARE,
        ("wash", "sea_variation_elong"): Range(low=1.0),
        ("wash", "sea_variation_seed"): _SEED,
        # ink.washing and ink.shallow_water raise these to their floors.
        ("wash", "fluid_grid"): _AT_LEAST_ONE,
        ("wash", "fluid_steps"): _NOT_NEGATIVE,
        ("wash", "fluid_relax"): _NOT_NEGATIVE,
        ("wash", "fluid_seed"): _SEED,
        # maps.painter.job lays no bloom at or below nought, and clips the count to the most.
        ("wash", "bloom_density"): _NOT_NEGATIVE,
        ("wash", "bloom_strength"): _NOT_NEGATIVE,
        ("wash", "bloom_max"): _NOT_NEGATIVE,
        # maps.painter.cover closes no gap at or below nought.
        ("wash", "wet_close_px"): _NOT_NEGATIVE,
        # ink.pad and ink.brush raise both to one.
        ("brush", "ink_ss"): _AT_LEAST_ONE,
        ("brush", "organic_octaves"): _AT_LEAST_ONE,
        # letters.nib divides a stroke's width by the type size.
        ("nib", "label_size_px"): _NOT_NEGATIVE,
        # maps.card_geometry divides the card's width by their product.
        ("card", "display_px"): _AT_LEAST_ONE,
        ("card", "supersample"): _AT_LEAST_ONE,
        # maps.painter.plates cuts the plate into this many cells each way.
        ("card", "dark_grid"): _AT_LEAST_ONE,
        ("cover", "dither_seed"): _SEED,
        # maps.painter.patches keeps every patch at or below nought.
        ("cover", "min_patch_px"): _NOT_NEGATIVE,
        # maps.compose_steps draws the line at least one pixel wide and refuses an
        # opacity outside 0 to 1.
        ("route_ink", "px"): _NOT_NEGATIVE,
        ("route_ink", "opacity"): _SHARE,
        # maps.lettering.picks stops at the cap, so a cap below nought is nought.
        ("lettering", "label_max"): _NOT_NEGATIVE,
        # maps.lettering_pins turns by it, a whole turn either way; it cannot turn by infinity.
        ("lettering", "pin_angle_deg"): Range(low=-360.0, high=360.0),
        # maps.lettering_furniture divides a gap by the pin's size.
        ("lettering", "pin_size_mult"): _POSITIVE,
        # maps.lettering_furniture draws a closed ring at or below nought.
        ("lettering", "pin_gap_mult"): _NOT_NEGATIVE,
        # maps.lettering.placement_flat gives a seat up once what it has priced is too dear,
        # which holds only while no price is negative; placement_water divides by the share.
        **{
            ("lettering", "placement", spec.name): _NOT_NEGATIVE
            for spec in fields(PlacementStyle)
            if spec.name != "water_under_share"
        },
        ("lettering", "placement", "water_under_share"): _POSITIVE,
        # maps.relief_strokes and maps.generalise divide by these.
        ("basemap", "hachure_spacing_m"): _POSITIVE,
        ("basemap", "cell_m"): _POSITIVE,
        # maps.contours draws none at or below nought.
        ("basemap", "contour_interval"): _NOT_NEGATIVE,
        # maps.masks.spread leaves the mask alone at or below nought.
        ("basemap", "morph_cells"): _NOT_NEGATIVE,
        # maps.generalise draws no inner pass at or below nought.
        ("basemap", "inset_cells"): _NOT_NEGATIVE,
        # maps.painter.water_lines draws none at or below nought, needs each line further out
        # than the last, and takes a brush no narrower than ink.brush does.
        ("basemap", "water_lines"): _NOT_NEGATIVE,
        ("basemap", "water_line_gap_px"): _POSITIVE,
        ("basemap", "water_line_growth"): _POSITIVE,
        ("basemap", "water_line_width_px"): Range(low=0.4),
        # maps.painter.bridges draws none at or below nought.
        ("basemap", "bridge_gap_px"): _NOT_NEGATIVE,
    }
)


def range_at(path: tuple[str, ...]) -> Range | None:
    """The range of the field at the key path `path`, or `None` when it has none."""
    return STYLE_RANGES.get(path)
