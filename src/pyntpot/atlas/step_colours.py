"""The colours of a map's steps: one colour from a tint of it to a shade of it, each step as far from the next.

Key functions: `step_colours`; `whole_strength`, for a colour that stands for no step.

It draws nothing. A colour laid stronger and stronger is no measure: thin paint is pale in proportion and thick paint is not, so
that the last steps would be alike. Every step is therefore a colour of its own, laid as strong as the others.

Invariants: the steps go down in lightness by equal amounts, from the first to the last.
"""

import numpy as np

from pyntpot.charts import Colouring
from pyntpot.ink import pigment, rgb

#: How strong a step is laid, and how much of its colour is in the palest and in the deepest, by how the colour goes on.
_LAID = {"wash": (0.62, 0.16, 0.50), "crayon": (0.80, 0.22, 0.55), "gouache": (0.89, 0.25, 0.50)}
#: How light the eye takes each of red, green and blue to be.
_LIGHT = np.array([0.30, 0.59, 0.11])


def whole_strength(how: Colouring) -> float:
    """How strong a colour is laid whose size or width is the number, so that it reads over a map: as strong as a step."""
    return _LAID[how.kind][0] / how.body


def step_colours(colour: str, count: int, how: Colouring) -> list[tuple[str, float]]:
    """A colour in so many steps, the palest first; one step is the colour itself.

    Args:
        colour: A `#rrggbb`, or a pigment's name. The step that is as light as it is, or the one nearest, is it.
        count: How many steps.
        how: How the colour goes on.

    Returns:
        The colour of each step, and how strong it is laid beside the manner's own.
    """
    _, pale, deep = _LAID[how.kind]
    strength = whole_strength(how)
    if count == 1:
        return [(colour, strength)]
    own = np.asarray(rgb(pigment(colour).colour), np.float64)
    ends = np.stack([1 - (1 - own) * pale, own, own * deep])
    light = ends @ _LIGHT
    along = np.interp(np.linspace(light[0], light[2], count), light[::-1], [2.0, 1.0, 0.0])
    mixed = np.stack([np.interp(along, [0, 1, 2], ends[:, n]) for n in range(3)], axis=1)
    return [(written(each), strength) for each in mixed]


def written(colour: np.ndarray) -> str:
    """A colour as a `#rrggbb`."""
    return "#" + "".join(f"{round(255 * float(part)):02x}" for part in colour)
