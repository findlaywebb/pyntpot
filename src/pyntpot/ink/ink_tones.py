"""The five tones an ink painter grinds from one stick, as densities.

Key name: `INK_TONES`, from the palest to the darkest.

Chinese painters count the tones of ink by name and mix each with more or less water. Equal steps
of density are not equal steps to the eye: ink at half its density is already most of the way
to black. These densities look evenly spaced on `paper_plate` paper, glazed as `PaperStyle`
glazes by default.

It mixes nothing: a tone is a number for `Dip.ink`, `Dip.belly` or the `body` of a wash.
"""

from collections.abc import Mapping
from types import MappingProxyType

INK_TONES: Mapping[str, float] = MappingProxyType(
    {"clear": 0.08, "pale": 0.19, "heavy": 0.32, "thick": 0.52, "scorched": 0.93}
)
"""Ink's five tones: the density of each, by name, evenly spaced to the eye in `pine_soot` and in
`oil_soot`. Read-only."""
