"""How each pigment behaves in water: whether it granulates, stains, blossoms and spreads.

Key names: `Behaviour`, the four ratings of one pigment and where they came from; `BEHAVIOURS`,
the table, read-only, by pigment name; `behaviour`, the one lookup.

A `Pigment` says what a colour is. How it moves is asked only by a wet wash, so it is kept here, by
name, and a pigment with no row still paints: it takes a middling row.

It holds no colour and moves no water.

Source: `pigment-behaviour` in docs/explanation/references.md.

Invariants: every rating is from 0 to 1; the table cannot be changed; each row says whether it was
rated, taken by analogy or judged.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

#: The top of the scale the ratings were given on.
_TOP = 4.0


@dataclass(frozen=True, kw_only=True)
class Behaviour:
    """How one pigment behaves in water, each rating from 0 to 1.

    Attributes:
        granulation: How readily it settles out into the paper's hollows: 0 lies as flat as a dye.
        staining: How hard it holds to the paper when a damp brush would lift it.
        blossom: How readily water run back into a damp wash carries it off, which makes a backrun.
        diffusion: How actively it spreads in a wet wash.
        source: Where the ratings came from.
    """

    granulation: float
    staining: float
    blossom: float
    diffusion: float
    source: str


def _row(rated: tuple[float, float, float, float], source: str) -> Behaviour:
    """A row from ratings of 0 to 4."""
    granulation, staining, blossom, diffusion = (value / _TOP for value in rated)
    return Behaviour(
        granulation=granulation,
        staining=staining,
        blossom=blossom,
        diffusion=diffusion,
        source=source,
    )


#: What a pigment with no row of its own does.
UNRATED = _row((0.6, 2.4, 2.4, 1.6), "no rating: a middling pigment")

_GROUND = "not rated: a coarse ground copper colour, by judgement"

BEHAVIOURS: Mapping[str, Behaviour] = MappingProxyType(
    {
        "ultramarine": _row((1.8, 2.3, 2.4, 1.4), "rated, PB29, 16 paints"),
        "cerulean": _row((1.7, 1.8, 2.4, 1.7), "rated, PB35 and PB36, 9 paints"),
        "burnt_sienna": _row((0.8, 2.7, 2.5, 1.3), "rated, 12 paints"),
        "raw_sienna": _row((0.7, 1.9, 1.9, 1.6), "rated, 7 paints"),
        "yellow_ochre": _row((0.5, 1.7, 2.0, 1.3), "rated, 10 paints"),
        "sap_green": _row((0.9, 2.9, 2.7, 1.4), "rated, mixtures, 7 paints"),
        "indigo": _row((0.8, 3.2, 2.2, 2.2), "rated, mixtures, 4 paints"),
        "perylene_maroon": _row((0.0, 4.0, 3.0, 1.0), "rated, PR179, 2 paints"),
        "quinacridone_rose": _row((0.0, 3.0, 3.0, 2.0), "rated, PV19, 2 paints"),
        "paynes_grey": _row((0.0, 2.5, 3.0, 3.0), "rated, mixtures, 2 paints"),
        "chinese_white": _row((0.0, 2.0, 2.0, 1.0), "rated, PW4, 5 paints"),
        "titanium_white": _row((0.0, 2.0, 2.0, 2.0), "rated, PW6, 1 paint"),
        "naples_yellow": _row((0.0, 0.8, 1.8, 1.8), "rated, modern mixtures, 5 paints"),
        "potters_pink": _row((0.0, 1.0, 2.0, 2.0), "rated, PR233, 1 paint"),
        "pine_soot": _row((1.0, 4.0, 4.0, 1.0), "by analogy: lamp black PBk6, 1 paint"),
        "oil_soot": _row((0.0, 2.0, 3.0, 4.0), "by analogy: lamp black PBk7, 2 paints"),
        "cinnabar": _row((1.0, 4.0, 4.0, 1.0), "by analogy: genuine vermilion PR106, 1 paint"),
        "lead_white": _row((0.0, 2.0, 2.0, 1.0), "not rated: taken as chinese_white"),
        "blue_verditer": _row((3.0, 1.0, 2.0, 1.0), _GROUND),
        "azurite": _row((3.0, 1.0, 2.0, 1.0), _GROUND),
        "malachite": _row((3.0, 1.0, 2.0, 1.0), _GROUND),
    }
)
"""How each pigment behaves in water, by name; read-only. A rating is the mean over the paints of one
name that were rated, and `Behaviour.source` says so, or says that there were none."""


def behaviour(name: str) -> Behaviour:
    """How a pigment behaves in water: its row, or a middling one when it has none."""
    return BEHAVIOURS.get(name, UNRATED)
