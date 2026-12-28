"""Hachures over a map: where the strokes are, which way they run, and how they say that land is steep."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.atlas import Hachures, MapPanel, Surface
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.ink import Light, Sheet

BOX = (20.0, 20.0, 620.0, 620.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
AFRICA = MapPanel.of(BOX, "Africa")
LNGS, LATS = np.arange(-60.5, 100), np.arange(-69.5, 70)
#: A ridge down the 20th meridian, three times as steep to the east of it as to the west.
RIDGE = Surface(
    np.tile(4000 - np.where(LNGS > 20, 150, 50) * np.abs(LNGS - 20), (len(LATS), 1)), LNGS, LATS
)


@pytest.fixture(scope="module")
def ridge() -> Hachures:
    """Africa with the ridge down it, lit from overhead, and strokes on all of it."""
    return Hachures(AFRICA, RIDGE, of="Africa", level=0, light=Light(lit=0.6, shaded=0.6))


def _sides(ridge: Hachures) -> tuple[list[int], list[int]]:
    """Which strokes are on the west of the ridge near the equator, and which on the east."""
    middles = np.array([line.mean(axis=0) for line in ridge.strokes.lines])
    lng, lat = AFRICA.read(middles)
    near = np.abs(lat) < 15
    west, east = near & (lng > 11) & (lng < 18), near & (lng > 22) & (lng < 29)
    return np.flatnonzero(west).tolist(), np.flatnonzero(east).tolist()


def test_no_stroke_is_in_the_sea_or_a_lake(ridge: Hachures) -> None:
    """Every point of every stroke is on the land of Africa, and none is in Lake Victoria."""
    points = np.concatenate(ridge.strokes.lines)
    land = AFRICA.mask("Africa", Sheet(w=640, h=640, gran_px=3))
    column, row = points.astype(int).T
    assert land[row, column].min() > 0.3
    lng, lat = AFRICA.read(points)
    assert not ((lng > 32.2) & (lng < 33.5) & (lat > -2) & (lat < -0.5)).any()


def test_strokes_run_down_the_fall_of_the_land(ridge: Hachures) -> None:
    """Off a ridge that runs north and south they go east and west, away from it and level on the page."""
    for rows, way in zip(_sides(ridge), (-1, 1), strict=True):
        ends = np.array([ridge.strokes.lines[n][-1] - ridge.strokes.lines[n][0] for n in rows])
        assert len(ends) > 20
        assert (way * ends[:, 0] > 0).all()
        assert np.median(np.abs(ends[:, 1] / ends[:, 0])) < 0.2


def test_steeper_land_has_shorter_and_blacker_strokes(ridge: Hachures) -> None:
    """The steep side has strokes under two thirds as long as the gentle side's, and wider."""
    strokes = ridge.strokes
    (gentle, steep), (thin, thick) = (
        [np.median([measure(n) for n in rows]) for rows in _sides(ridge)]
        for measure in (
            lambda n: np.hypot(*(strokes.lines[n][-1] - strokes.lines[n][0])),
            lambda n: strokes.widths[n].max(),
        )
    )
    assert steep < 0.67 * gentle
    assert thick > 1.1 * thin


def test_level_land_is_bare() -> None:
    """A plain has no strokes, and is drawn as no lines at all."""
    plain = Surface(np.full((len(LATS), len(LNGS)), 300.0), LNGS, LATS)
    assert not Hachures(AFRICA, plain).drawn(PLAIN).lines


def _hill(steep: float, wide: float) -> Surface:
    """A plain that rises a little to the north, with a cone on it at 20 east on the equator, so steep and so many degrees across its foot."""
    lng, lat = np.meshgrid(LNGS, LATS)
    away = np.hypot(lng - 20, lat)
    return Surface(500 + 2 * lat + steep * np.maximum(wide - away, 0), LNGS, LATS)


def test_a_hill_has_strokes_and_the_plain_about_it_none() -> None:
    """A cone 16 degrees across has strokes on every side, and nothing two degrees past its foot has any, though the plain is not quite level."""
    strokes = Hachures(AFRICA, _hill(200, 8), of="Africa").strokes
    lng, lat = AFRICA.read(np.array([line.mean(axis=0) for line in strokes.lines]))
    assert np.hypot(lng - 20, lat).max() < 10
    assert len(set(np.floor(np.degrees(np.arctan2(lat, lng - 20)) / 45).tolist())) == 8


def test_a_rise_too_small_to_be_a_range_is_left_bare() -> None:
    """Beside a hill 16 degrees across, one as steep and two across has no strokes, and has some when `level` is 0."""
    lng, lat = np.meshgrid(LNGS, LATS)
    knoll = 200 * np.maximum(1.5 - np.hypot(lng - 24, lat + 20), 0)
    both = replace(_hill(200, 8), values=np.asarray(_hill(200, 8).values) + knoll)
    for level, some in ((0.5, False), (0.0, True)):
        strokes = Hachures(AFRICA, both, of="Africa", level=level).strokes
        at = AFRICA.read(np.array([line.mean(axis=0) for line in strokes.lines]))
        assert (np.hypot(at[0] - 24, at[1] + 20) < 2).any() == some


def test_the_side_away_from_the_light_is_the_darker() -> None:
    """With no light asked for the south-east of a cone has strokes over half as wide again as the north-west's."""
    strokes = Hachures(AFRICA, _hill(200, 8), of="Africa").strokes
    lng, lat = AFRICA.read(np.array([line.mean(axis=0) for line in strokes.lines]))
    wide = np.array([each.max() for each in strokes.widths])
    shade, sun = (lng > 21) & (lat < -1), (lng < 19) & (lat > 1)
    assert np.median(wide[shade]) > 1.5 * np.median(wide[sun])


def test_the_strokes_are_drawn_as_wide_as_they_are_and_give_way(ridge: Hachures) -> None:
    """They are one set of lines with their own widths, in the colour asked for, and stop where a name stands."""
    (inked,) = replace(ridge, colour="#4a3426").drawn(PLAIN).lines
    assert (inked.colour, inked.hand, inked.gives_way) == ("#4a3426", "exact", True)
    assert inked.widths is not None
    assert len(inked.widths) == len(inked.lines)


@pytest.mark.parametrize(
    ("told", "message"),
    [
        ({"spacing_px": 0}, "spacing_px and row_px are over 0"),
        ({"row_px": -1}, "spacing_px and row_px are over 0"),
        ({"level": -0.1}, "level is 0"),
    ],
    ids=["spacing", "row", "level"],
)
def test_a_length_that_no_stroke_has_is_refused(told, message: str) -> None:
    """Both lengths are over 0, and the ground that is bare is not under it."""
    with pytest.raises(ValueError, match=message):
        Hachures(AFRICA, RIDGE, **told)
