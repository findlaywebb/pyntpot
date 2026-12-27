"""The data files the showpieces read hold what their README says they hold."""

import json

import numpy as np
import pytest

from support.examples import EXAMPLES_DIR

DATA = EXAMPLES_DIR / "data"
SEMIQUAVERS_IN_A_BAR = 16


@pytest.fixture(scope="module")
def notes():
    """The prelude's notes: start, pitch and length."""
    return np.array(json.loads((DATA / "prelude.json").read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def sky():
    """The arrays of the sky file."""
    with np.load(DATA / "sky.npz") as held:
        return {name: held[name] for name in held.files}


class TestThePrelude:
    """The prelude in C, BWV 846, as its edition has it."""

    def test_it_is_whole(self, notes):
        """There are 549 notes in 35 bars, and none is struck after the piece has ended."""
        assert len(notes) == 549
        assert set(notes[:, 0] // SEMIQUAVERS_IN_A_BAR) == set(range(35))

    def test_every_bar_but_the_last_three_is_five_notes_twice(self, notes):
        """Bars 1 to 32 hold sixteen notes of five pitches, the second half as the first."""
        for bar in range(32):
            struck = notes[notes[:, 0] // SEMIQUAVERS_IN_A_BAR == bar]
            assert len(struck) == 16
            assert len(set(struck[:, 1])) == 5
            assert (struck[:8, 1] == struck[8:, 1]).all()

    def test_it_opens_and_closes_on_c(self, notes):
        """The first note is middle C, and the last chord stands on the C two octaves under it."""
        assert notes[0, 1] == 60
        assert notes[notes[:, 0] == notes[:, 0].max(), 1].min() == 36


class TestTheSky:
    """The stars, their constellations and the Milky Way."""

    def test_the_stars_are_the_ones_an_eye_can_see(self, sky):
        """There are 3,856 stars to magnitude 6, all north of 38 degrees south."""
        ra, dec, magnitude, _ = sky["star"].T
        assert len(ra) == 3856
        assert -180 <= ra.min() < ra.max() < 360
        assert dec.min() > -38
        assert magnitude.max() <= 6

    def test_the_brightest_star_is_sirius(self, sky):
        """The brightest star is named Sirius, and stands where Sirius does."""
        brightest = sky["star"][:, 2].argmin()
        assert str(sky["name"][brightest]) == "Sirius"
        assert sky["star"][brightest, 0] % 360 == pytest.approx(101.29, abs=0.02)
        assert sky["star"][brightest, 1] == pytest.approx(-16.72, abs=0.02)

    def test_the_milky_way_runs_through_cygnus_and_not_the_pole(self, sky):
        """The grid is bright beside Deneb and bare at the pole."""
        level = sky["milky_way"]
        assert level.shape == (264, 720)
        assert level[0].max() == 0
        assert level[(90 - 42) * 2, 309 * 2] > 0


class TestTheHills:
    """The heights of Yr Wyddfa, and the Cuillin's skyline."""

    def test_the_heights_are_the_mountains(self):
        """The highest cell is within 25 metres of the summit's 1,085, and none is under the sea."""
        with np.load(DATA / "yr-wyddfa.npz") as held:
            height = held["height"]
        assert 1060 <= height.max() <= 1085
        assert height.min() > 0

    def test_the_skyline_is_seven_bands_from_the_nearest(self):
        """Each band has one height in degrees a bearing, and the bands run outward."""
        with np.load(DATA / "cuillin.npz") as held:
            skyline, bands, bearing = held["skyline"], held["band_m"], held["azimuth"]
        assert skyline.shape == (7, len(bearing))
        assert (np.diff(bands) > 0).all()
        assert (np.diff(bearing) > 0).all()
        assert -1 < skyline.min() < skyline.max() < 10
