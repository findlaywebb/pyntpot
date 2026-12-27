"""A step of a shaded map is one tone wherever it lies, in every manner, and it is the tone of its sample in the key."""

import numpy as np
import pytest

from pyntpot.atlas import EqualEarth, MapPanel, Shaded, StepsKey, countries
from pyntpot.charts import COPPER_ENGRAVING, GOUACHE, LITHOGRAPH, Chart, Manner, paint_chart
from pyntpot.ink import Sheet, edge_distance

SIZE = (1000, 540)
WORLD = MapPanel.between(
    (20, 20, 980, 520), lngs=(-169, 191), lats=(-58, 84), projection=EqualEarth(11)
)
CODES = [region.code for region in countries()]
LARGE = ("USA", "CAN", "BRA", "DZA", "COD", "SAU", "IND", "CHN", "AUS", "RUS")
#: How far in from a country's edge and a sample's its tone is taken, and the least of a country there is then, in pixels.
INSIDE_PX, LEAST_PX = 4, 60
#: The tones of two countries in one step, and of a country and the sample of its step, are no further apart than these
#: shares of the way to the next step's sample.
AMONG, TO_THE_KEY = 0.3, 0.4


def _tone(picture: np.ndarray, where: np.ndarray) -> float:
    """How light a picture is on average over a mask."""
    return float((picture[where] @ np.array([0.3, 0.59, 0.11])).mean())


@pytest.fixture(scope="module")
def inside() -> dict[str, np.ndarray]:
    """The middle of each country that has room for one, by its code."""
    sheet = Sheet(w=SIZE[0], h=SIZE[1], gran_px=3)
    masks = {region.code: WORLD.mask(region.name, sheet).round() for region in countries()}
    middles = {
        code: edge_distance(mask.astype(np.float32)) > INSIDE_PX
        for code, mask in masks.items()
        if mask.sum() > LEAST_PX
    }
    return {code: middle for code, middle in middles.items() if middle.sum() > LEAST_PX}


@pytest.mark.parametrize(
    "manner", [COPPER_ENGRAVING, LITHOGRAPH, GOUACHE], ids=["wash", "crayon", "gouache"]
)
@pytest.mark.parametrize("step", [1, 4], ids=["pale", "dark"])
def test_one_number_is_one_tone(manner: Manner, step: int, inside: dict[str, np.ndarray]) -> None:
    """With every country given one number the large ones are as dark as each other and as the key, and no smaller one reads as another step."""
    steps = (10, 20, 30, 40, 50)
    shaded = Shaded(
        WORLD, CODES, [10 * step + 5] * len(CODES), steps, "#8c3b2a", may_leave_out=True
    )
    chart = Chart(SIZE, [shaded, StepsKey(shaded, "", (40, 160))], manner=manner)
    picture = paint_chart(chart, seed=11)
    samples = []
    for part in chart.drawn()[1].colours:
        box = np.zeros(SIZE[::-1], bool)
        (left, top), (right, foot) = (
            part.shapes[0].min(axis=0) + INSIDE_PX,
            part.shapes[0].max(axis=0) - INSIDE_PX,
        )
        box[round(top) : round(foot), round(left) : round(right)] = True
        samples.append(_tone(picture, box))
    gap = min(abs(samples[step] - samples[step + side]) for side in (-1, 1))
    tones = {code: _tone(picture, mask) for code, mask in inside.items()}
    large = [tones[code] for code in LARGE]
    assert max(large) - min(large) < AMONG * gap
    assert max(abs(tone - samples[step]) for tone in large) < TO_THE_KEY * gap
    read = {code: int(np.argmin(np.abs(np.array(samples) - tone))) for code, tone in tones.items()}
    assert len(read) > 50
    assert [code for code, nearest in read.items() if nearest != step] == []
