"""The Sun and Moon stand where the United States Naval Observatory says they do.

The literals are the observatory's rise and set times for 54.43 north, 2.96 west, and its full
moons, all for 2027 and in universal time.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import pytest

from support.examples import load_script
from support.pictures import PICTURES_DIR

AMBLESIDE = (54.43, -2.96)
#: Each day's sunrise and sunset.
SUN = {
    "01-15": ("08:25", "16:18"),
    "03-20": ("06:15", "18:25"),
    "06-21": ("03:36", "20:51"),
    "08-12": ("04:42", "19:50"),
    "10-31": ("07:11", "16:39"),
    "12-22": ("08:32", "15:49"),
}
#: How low the Sun's centre is when it is seen to rise or set.
RIM = -0.833
FULL_MOONS = (
    "01-22 12:17",
    "02-20 23:23",
    "03-22 10:44",
    "04-20 22:27",
    "05-20 10:59",
    "06-19 00:44",
    "07-18 15:45",
    "08-17 07:29",
    "09-15 23:03",
    "10-15 13:47",
    "11-14 03:26",
    "12-13 16:09",
)


@pytest.fixture(scope="module")
def sky() -> dict[str, Any]:
    """The helper's names, loaded once: they are functions and never change."""
    return load_script(PICTURES_DIR / "sky_positions.py", "example_sky_positions")


def at(text: str) -> datetime:
    """A time in 2027 as the tables above write it."""
    return datetime.fromisoformat(f"2027-{text}").replace(tzinfo=UTC)


@pytest.mark.parametrize("day", SUN, ids=str)
def test_the_sun_rises_and_sets_when_it_is_published_to(sky, day):
    """At each published time the Sun crosses the horizon within three minutes, the right way."""
    for time, way in zip(SUN[day], (1, -1), strict=True):
        when = at(f"{day} {time}")
        near = [sky["days"](when + timedelta(minutes=m)) for m in (-3, 3)]
        before, after = sky["sun_altitude"](np.array(near), AMBLESIDE) - RIM
        assert way * before < 0 < way * after


@pytest.mark.parametrize("full", FULL_MOONS, ids=[f[:5] for f in FULL_MOONS])
def test_the_moon_is_full_when_it_is_published_to_be(sky, full):
    """At each published full moon the Moon is opposite the Sun within an hour, and all of it is lit."""
    near = np.array([sky["days"](at(full) + timedelta(hours=h)) for h in (-1, 1)])
    before, after = sky["moon_ahead"](near)
    assert before < 180 < after
    assert sky["moon_lit"](near).min() > 0.99


def test_a_full_moon_is_up_when_the_sun_is_down(sky):
    """In the middle of a midwinter night the full Moon is high and the Sun is far below."""
    midnight = np.array([sky["days"](at("12-14 00:12"))])
    assert sky["moon_altitude"](midnight, AMBLESIDE)[0] > 55
    assert sky["sun_altitude"](midnight, AMBLESIDE)[0] < -50
