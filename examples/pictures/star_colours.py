"""The colour of a star by its heat, as body colour: blue for the hottest, white and yellow between, and red for the coolest.

Key names: `COLOURS`, the ten paints; `star_paint`, the paint mixed for any heat between them.

It is a helper, not a picture. The colours are a painter's, held back from what an instrument would say.
"""

import math

import numpy as np

#: The colour of a star of each heat, and how far that paint hides what is under it. White is body colour.
COLOURS = (
    (12_000, "#466fa6", 0.35),
    (9_000, "#7f9fc4", 0.45),
    (7_400, "#dfe5e6", 0.90),
    (6_500, "#f6f0d6", 0.88),
    (5_900, "#f4d968", 0.78),
    (5_300, "#e8b030", 0.55),
    (4_700, "#d98431", 0.40),
    (4_000, "#c3532c", 0.35),
    (3_400, "#9a3324", 0.30),
    (2_700, "#6b211d", 0.25),
)


def star_paint(heat: float) -> tuple[str, float]:
    """The paint mixed for a heat, between the two colours nearest it, and how far it hides."""
    hot = np.log([h for h, _, _ in COLOURS])[::-1]
    mixes = [[int(c[i : i + 2], 16) for i in (1, 3, 5)] + [255 * v] for _, c, v in COLOURS]
    mixed = [float(np.interp(math.log(heat), hot, column)) for column in np.array(mixes)[::-1].T]
    return "#" + "".join(f"{round(v):02x}" for v in mixed[:3]), mixed[3] / 255
