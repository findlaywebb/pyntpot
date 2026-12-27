"""The toned and dark papers, ready to paint light on: `PAPERS`, a `PaperStyle` for each by name.

A paper with a colour of its own is the middle or the dark of a picture, and pale paint and chalk
are its light. Each is what `paper_plate` and `composite` take, as `PaperStyle()` is, and
`dataclasses.replace` makes another from one of them.

It holds settings and paints nothing; the pigments that show on these papers are the ones that
cover (`Pigment.covers`).

Invariants: every paper glazes by Kubelka-Munk, or paint that covers would not; each one's mean
colour is its `paper_hex` within two levels of 255, away from the edge.
"""

from pyntpot.ink.colour import Colour
from pyntpot.ink.style import PaperStyle


def _paper(hex_s: str, pulp: float, tone: float) -> PaperStyle:
    """A paper of one colour, its pulp showing and its edge aged."""
    return PaperStyle(
        paper_hex=Colour(hex_s),
        paper_pulp=pulp,
        paper_edge="aged",
        paper_worn=0.30,
        paper_vignette=tone,
    )


PAPERS: dict[str, PaperStyle] = {
    "buff": _paper("#cdb995", 0.18, 0.34),
    "brown": _paper("#806a5b", 0.30, 0.26),
    "blue_grey": _paper("#8b979c", 0.30, 0.26),
    "night": _paper("#262d42", 0.34, 0.17),
    "black": _paper("#23211f", 0.34, 0.17),
    "cyanotype": _paper("#1d4266", 0.34, 0.17),
}
"""Papers with a colour of their own, by name. `buff`, `brown` and `blue_grey` are drawing papers for
chalk, pastel and white heightening; `night` and `black` are for gouache and stars; `cyanotype` is a
sheet already printed blue, for white alone."""
