"""The godwits' year says of its birds what the table says.

The literals were counted and read from the study's own table of stops, not worked out by the picture.
"""

from types import SimpleNamespace

import numpy as np
import pytest

from support.examples import load_script
from support.pictures import PICTURES_DIR


@pytest.fixture(scope="module")
def picture() -> SimpleNamespace:
    """The picture's script, which is not painted here."""
    return SimpleNamespace(**load_script(PICTURES_DIR / "godwits_year.py", "godwits_year_read"))


def test_every_flight_is_in_its_season(picture: SimpleNamespace) -> None:
    """Nineteen flights go north, eighteen on to Alaska, eighteen home, and thirty stay within Alaska."""
    flights = picture.Flights.read(picture.TABLE)
    assert np.bincount(flights.season).tolist() == [19, 18, 18, 30]


def test_seventeen_birds_leave_alaska_and_sixteen_cross_without_a_stop(
    picture: SimpleNamespace,
) -> None:
    """The story's counts, and its seven to eleven days and nineteen, are the table's."""
    flights = picture.Flights.read(picture.TABLE)
    leaving = (flights.season == 2) & (flights.leaves[:, 1] > 0)
    crossed = leaving & (flights.lands[:, 0] > 160)
    assert (np.unique(flights.bird).size, leaving.sum(), crossed.sum()) == (18, 17, 16)
    days = np.sort(flights.days[crossed]).round()
    assert (days[0], days[-2], days[-1]) == (7, 11, 19)


def test_the_notes_give_each_bird_its_own_figures(picture: SimpleNamespace) -> None:
    """What is lettered beside a bird's line is that bird's distance and days."""
    with np.load(picture.TABLE, allow_pickle=False) as held:
        notes, _ = picture.birds(picture.the_map(), {name: held[name] for name in held.files})
    assert [note.text for note in notes] == [
        "10,870 km in 7 days, the quickest",
        "11,340 km in 19 days",
        "11,920 km in 10 days, the farthest",
        "by way of Sydney, and thirty-eight days there",
    ]
