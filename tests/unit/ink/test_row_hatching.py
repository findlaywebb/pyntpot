"""Hachures in rows: where each stroke starts, runs and ends, how wide it is, and what they are read from."""

from typing import Any

import numpy as np
import pytest

from pyntpot.ink import HatchedRows, Light, hatch_rows

#: The side of the plate, and its middle, in pixels.
SIDE, MIDDLE = 240, 120.0


def _plate(per: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """How far down and across from the middle each pixel is, with `per` pixels to a unit."""
    down, across = (np.mgrid[0 : SIDE * per, 0 : SIDE * per] + 0.5) / per - MIDDLE
    return down, across


def cone(per: int = 1) -> np.ndarray:
    """A round hill 60 high that falls 1 in 2 all the way out."""
    return (60 - np.hypot(*_plate(per)) / 2).astype(np.float32)


def ridge() -> np.ndarray:
    """A crest 60 high down the middle of the plate, falling 1 in 2 to each side."""
    return (60 - np.abs(_plate()[1]) / 2).astype(np.float32)


def hills(per: int = 1) -> np.ndarray:
    """Three hills of different heights and widths, that run into one another, and a pit."""
    down, across = _plate(per)
    field = np.zeros_like(down)
    for high, x, y, wide in (
        (60, -50, -35, 45),
        (45, 40, 10, 30),
        (30, -10, 70, 38),
        (-25, 75, -70, 25),
    ):
        field += high * np.exp(-((across - x) ** 2 + (down - y) ** 2) / (2 * wide**2))
    return field.astype(np.float32)


def ends(rows: HatchedRows) -> tuple[np.ndarray, np.ndarray]:
    """The top and the foot of each stroke, from the middle of the plate."""
    tops, feet = zip(*[(line[0], line[-1]) for line in rows.lines], strict=True)
    return np.array(tops) - MIDDLE, np.array(feet) - MIDDLE


def out(at: np.ndarray) -> np.ndarray:
    """How far each place is from the middle."""
    return np.hypot(*at.T)


def lengths(rows: HatchedRows) -> np.ndarray:
    """How long each stroke is, end to end."""
    top, foot = ends(rows)
    return np.hypot(*(foot - top).T)


def widest(rows: HatchedRows) -> np.ndarray:
    """How wide each stroke is where it is widest."""
    return np.array([width.max() for width in rows.widths])


def beside(rows: HatchedRows, degrees: float) -> np.ndarray:
    """Which strokes of a cone lie within 20 degrees of a bearing from its middle, clockwise from the top."""
    x, y = ends(rows)[0].T
    off = np.degrees(np.arctan2(x, -y)) - degrees
    return np.abs((off + 180) % 360 - 180) < 20


class TestRows:
    """Strokes stand in rows, and each is as long as its row is wide."""

    def test_a_stroke_runs_straight_down_the_fall(self) -> None:
        """On a cone each stroke goes straight outward from its top to its foot."""
        top, foot = ends(hatch_rows(cone(), row=12))
        way = (foot - top) / np.hypot(*(foot - top).T)[:, None]
        assert (way * top / out(top)[:, None]).sum(1).min() > 0.99

    def test_a_stroke_fills_its_own_row(self) -> None:
        """No stroke crosses a multiple of the row's height, and half of them reach nine tenths of the way across."""
        top, foot = ends(hatch_rows(cone(), row=12))
        high, low = (60 - out(end) / 2 for end in (top, foot))
        row = np.floor((high + low) / 24)
        assert (high <= 12 * row + 12.01).all()
        assert (low >= 12 * row - 0.01).all()
        assert np.median(high - low) > 0.9 * 12

    def test_the_rows_come_from_the_lowest(self) -> None:
        """The strokes are given row by row, going up the hill."""
        middles = np.concatenate(ends(hatch_rows(cone(), row=12))).reshape(2, -1, 2).mean(0)
        row = np.floor((60 - out(middles) / 2) / 12)
        assert (np.diff(row) >= 0).all()
        assert {0, 1, 2, 3, 4} <= set(row)

    def test_heights_under_nothing_have_rows_too(self) -> None:
        """A hill whose foot is below 0 has the rows it would have a whole number of rows higher."""
        high, low = hatch_rows(cone(), row=12), hatch_rows(cone() - 48, row=12)
        assert len(low.lines) == pytest.approx(len(high.lines), abs=5)
        assert sorted(lengths(low))[len(low.lines) // 2] == pytest.approx(
            np.median(lengths(high)), abs=1
        )

    def test_steeper_ground_has_shorter_strokes(self) -> None:
        """Twice the slope halves a row, and its strokes."""
        gentle, steep = (lengths(hatch_rows(k * cone(), row=24)) for k in (1, 2))
        assert np.median(steep) == pytest.approx(np.median(gentle) / 2, rel=0.1)

    def test_a_cliff_is_drawn(self) -> None:
        """Where a row is narrower than the strokes' own spacing it still has strokes, on both sides of the crest."""
        rows = hatch_rows(20 * ridge(), row=30)
        assert np.median(lengths(rows)) == pytest.approx(2.4, abs=0.2)
        assert len(rows.lines) > 0.8 * 2 * (1200 / 30) * SIDE / 4.5

    def test_no_stroke_is_over_the_longest(self) -> None:
        """On ground where a row is 30 spacings wide the strokes are 22 long, about its middle."""
        rows = hatch_rows(cone(), row=30, spacing_px=2.0)
        long, (top, foot) = lengths(rows), ends(rows)
        apart = 2 * (1 + 0.9 / 3)
        assert long.max() == pytest.approx(22 * apart, abs=0.6)
        middles = ((out(top) + out(foot)) / 2)[long > 22 * apart - 2]
        assert np.abs(middles % 60 - 30).max() < 1.5
        assert len(middles) > 30


class TestSpacing:
    """How far apart the strokes stand."""

    @pytest.mark.parametrize(
        ("steps", "apart"), [(3, 4.5), (6, 5.25), (12, 5.625)], ids=["steep", "middling", "gentle"]
    )
    def test_the_spacing_opens_on_gentle_ground(self, steps: float, apart: float) -> None:
        """Strokes stand 4.5 apart where a row is three spacings wide, and up to a third more where it is wider."""
        # Down one side of a ridge the lines are straight, and a row has a stroke for each spacing of the plate.
        rows = hatch_rows(ridge()[:, : SIDE // 2], row=steps * 4.5 / 2)
        middles = np.array([line[len(line) // 2] for line in rows.lines])
        first = np.abs(middles[:, 0] - middles[0, 0]) < steps * 4.5 / 3
        assert np.count_nonzero(first) == pytest.approx(SIDE / apart, abs=1)
        gaps = np.diff(np.sort(middles[first, 1]))
        assert np.std(gaps) == pytest.approx(0.1 * apart * np.sqrt(2), rel=0.4)

    def test_every_other_stroke_ends_where_they_crowd(self) -> None:
        """Near the top of a cone neighbours close to half their spacing, and half of them end short of it."""
        top, _ = ends(hatch_rows(cone(), row=12))
        far = out(top[out(top) < 24])
        assert (far < 6).sum() == pytest.approx(len(far) / 2, abs=2)

    def test_a_line_has_seven_strokes_or_none(self) -> None:
        """A line seven spacings long has its strokes, and one of six has none."""
        for tall, strokes in ((8, 7), (7, 0)):
            slope = np.tile(np.arange(12.0), (tall, 1))
            assert len(hatch_rows(slope, row=3, spacing_px=1, seed=2).lines) == 4 * strokes

    def test_a_short_line_costs_the_others_nothing(self) -> None:
        """A small rise in the plate's corner has no strokes, and the hill at the same height has all its own."""
        down, across = _plate()
        corner = 28 - 4 * np.hypot(across + MIDDLE, down + MIDDLE)
        both = hatch_rows(np.maximum(cone(), corner), row=40)
        assert len(both.lines) == len(hatch_rows(cone(), row=40).lines) > 0

    def test_a_spike_is_no_star(self) -> None:
        """A line round the hill that is too short for seven strokes has none."""
        assert out(np.concatenate(ends(hatch_rows(cone(), row=2)))).min() > 4


class TestWhite:
    """What is left as paper."""

    def test_no_stroke_crosses_a_crest(self) -> None:
        """A row higher than the crest has strokes on both sides of it, each going outward all the way."""
        rows = hatch_rows(ridge(), row=40)
        across = [line[:, 0] - MIDDLE for line in rows.lines]
        assert all((np.diff(np.abs(x)) > 0).all() and np.ptp(np.sign(x)) == 0 for x in across)
        assert {np.sign(x[0]) for x in across} == {-1, 1}

    def test_level_ground_is_bare(self) -> None:
        """The flat top of a hill has no stroke, nor has ground where a row is over 34 spacings wide."""
        rows = hatch_rows(np.minimum(cone(), 40), row=16)
        assert out(np.concatenate(ends(rows))).min() > 38
        assert hatch_rows(cone() / 40, row=2).lines == []
        assert hatch_rows(cone() / 30, row=2).lines != []
        slope = np.tile(np.arange(60.0), (20, 1))
        assert hatch_rows(slope, row=34, spacing_px=1).lines != []

    def test_a_stroke_stops_at_what_is_bare_and_no_other_moves(self) -> None:
        """No point lies in a name's place; strokes run up to it; and those that miss it are as they were without it."""
        down, across = _plate()
        name = (np.abs(across - 60) < 21) & (np.abs(down) < 8)
        free, kept = hatch_rows(ridge(), row=12), hatch_rows(ridge(), row=12, bare=name)

        def touches(line: np.ndarray) -> bool:
            """Whether a point of a stroke has a pixel of the name under it."""
            x, y = line.astype(int).T
            return bool(name[y, x].any())

        assert not any(map(touches, kept.lines))
        still = {line.tobytes() for line in kept.lines}
        assert {line.tobytes() for line in free.lines if not touches(line)} <= still
        cut = [
            line for line in kept.lines if line.tobytes() not in {f.tobytes() for f in free.lines}
        ]
        assert 0 < len(cut) < sum(map(touches, free.lines))

    def test_a_half_covered_pixel_is_not_bare(self) -> None:
        """A mask of a half everywhere takes nothing out, and one a little over takes everything."""
        half = np.full((SIDE, SIDE), 0.5)
        free = hatch_rows(ridge(), row=12)
        assert len(hatch_rows(ridge(), row=12, bare=half).lines) == len(free.lines)
        assert hatch_rows(ridge(), row=12, bare=half + 0.01).lines == []

    def test_unknown_ground_is_bare(self) -> None:
        """Round a hole in the heights every stroke is whole numbers, and none enters it."""
        field = cone()
        field[60:90, 40:80] = np.nan
        field[150, 150] = np.inf
        points = np.concatenate(hatch_rows(field, row=12).lines)
        assert np.isfinite(points).all()
        x, y = points.astype(int).T
        assert np.isfinite(field[y, x]).all()
        assert len(points) > 5000

    def test_nothing_is_known_nothing_is_drawn(self) -> None:
        """Heights that are all missing, or all one, have no strokes."""
        for field in (np.full((9, 9), np.nan), np.full((9, 9), 5.0)):
            rows = hatch_rows(field, row=2)
            assert (rows.lines, rows.widths) == ([], [])

    def test_a_stroke_cut_to_a_speck_is_left_out(self) -> None:
        """Where a mask leaves less than six steps, 1.2 spacings, of a stroke there is none."""
        _, across = _plate()
        rows = hatch_rows(ridge(), row=20, bare=np.abs(np.abs(across) - 70) < 27)
        assert lengths(rows).min() >= 1.2 * 4.5 - 0.01

    def test_strokes_stay_on_the_plate(self) -> None:
        """They run up to the edge and no point is over it."""
        points = np.concatenate(hatch_rows(cone(), row=12).lines)
        assert points.min() >= 0
        assert points.max() < SIDE
        assert points.min() < 2
        assert points.max() > SIDE - 2


class TestEdges:
    """What a stroke does at the edge of the plate."""

    @pytest.mark.parametrize("across", [True, False], ids=["x", "y"])
    @pytest.mark.parametrize("rises", [1, -1], ids=["up", "down"])
    def test_a_stroke_may_end_on_the_first_edge_and_not_on_the_last(
        self, *, across: bool, rises: int
    ) -> None:
        """In steps of one pixel from a whole number, it ends at 0 at the one edge and a pixel short of the other."""
        field = rises * (np.tile(np.arange(16.0), (40, 1)) + 2.5)
        rows = hatch_rows(field if across else field.T, row=10, spacing_px=5)
        run = np.concatenate(rows.lines)[:, 0 if across else 1]
        assert (run.min(), run.max()) == (0, 15)

    @pytest.mark.parametrize("across", [True, False], ids=["x", "y"])
    def test_a_row_that_ends_at_the_edge_is_filled(self, *, across: bool) -> None:
        """In the last half pixel the height is its edge's, so every stroke runs to within a step of the edge."""
        field = np.tile(np.arange(15.0) + 0.5, (200, 1))
        rows = hatch_rows(field if across else field.T, row=3, spacing_px=1)
        far = np.array([line[:, 0 if across else 1].max() for line in rows.lines])
        # The last row's middle is at 13.5, and a step is a fifth of a pixel.
        last = far[far > 13.5]
        assert len(last) > 150
        assert last == pytest.approx(14.9)

    def test_a_plate_may_be_narrower_than_a_stroke(self) -> None:
        """Strokes that leave a narrow plate at once hinder none that run down it."""
        down, across = np.mgrid[0:90, 0:18] + 0.5
        # The top third falls to the left, over the edge, and the rest falls down the plate.
        rows = hatch_rows(np.where(down < 30, across + 19.4, 95 - down), row=40, spacing_px=1.5)
        points = np.concatenate(rows.lines)
        assert points.min() >= 0
        assert (points < (18, 90)).all()
        assert max(np.ptp(line[:, 1]) for line in rows.lines) > 18


class TestWidths:
    """How wide a stroke is, and so how dark the ground."""

    def test_a_stroke_is_thick_at_its_top_and_thin_at_its_foot(self) -> None:
        """Each is widest near its top and about half that at its foot, and there is one array of widths a stroke."""
        rows = hatch_rows(cone(), row=12)
        assert len(rows.widths) == len(rows.lines)
        widths = np.array(rows.widths)
        assert (widths[:, :3].min(axis=1) > widths[:, 3:].max(axis=1) - 0.35).all()
        assert widths[:, 0] / widths.max(axis=1) == pytest.approx(0.90, abs=0.01)
        assert widths[:, -1] / widths.max(axis=1) == pytest.approx(0.56, abs=0.01)
        assert (np.diff(widths[:, 2:], axis=1) < 0).all()

    def test_the_shaded_side_is_the_darker(self) -> None:
        """Strokes on the lower right of a steep cone cover 0.78 of the paper, and on the upper left 0.34."""
        rows = hatch_rows(4 * cone(), row=20)
        dark, lit = (np.mean(widest(rows)[beside(rows, way)]) for way in (135, 315))
        assert dark / 4.5 == pytest.approx(0.77, abs=0.02)
        assert lit / 4.5 == pytest.approx(0.345, abs=0.015)

    @pytest.mark.parametrize("azimuth", [0, 90, 200])
    def test_the_light_is_where_it_is_said_to_be(self, azimuth: float) -> None:
        """Turn the light, and the side toward it is the lit one and the far side the dark one."""
        light = Light(azimuth_deg=azimuth, lit=0.3, shaded=0.9)
        rows = hatch_rows(4 * cone(), row=20, light=light)
        near, far = (np.mean(widest(rows)[beside(rows, azimuth + k)]) for k in (0, 180))
        assert near / 4.5 == pytest.approx(0.305, abs=0.015)
        assert far / 4.5 == pytest.approx(0.88, abs=0.02)

    def test_gentler_ground_is_paler(self) -> None:
        """The share of the paper covered falls with the slope, and no stroke is under 0.29 of the spacing."""
        dark = Light(lit=0.7, shaded=0.7)
        steep, half, gentle = (
            np.mean(widest(hatch_rows(k * cone(), row=20, light=dark))) for k in (3.0, 1.0, 0.5)
        )
        assert steep / 4.5 == pytest.approx(0.69, abs=0.01)
        assert half / 4.5 == pytest.approx(
            0.7 * (13.5 / 40) ** 0.55 * (1 + (1 - 13.5 / 40) / 3), abs=0.02
        )
        assert gentle < half
        faint = hatch_rows(cone(), row=20, light=Light(lit=0.0, shaded=0.0))
        assert np.mean(widest(faint)) == pytest.approx(0.29 * 4.5, rel=0.02)
        assert np.std(widest(faint)) == pytest.approx(0.08 * 0.29 * 4.5, rel=0.15)


class TestProof:
    """The same hills sampled finer, with their spacing in proportion."""

    @pytest.mark.parametrize("per", [2, 3])
    def test_a_proof_has_the_prints_strokes(self, per: int) -> None:
        """Nineteen in twenty have a stroke of the other's with its top, foot and width in the same place, in proportion."""
        small = hatch_rows(hills(), row=8, seed=3)
        large = hatch_rows(hills(per), row=8, spacing_px=4.5 * per, seed=3)
        assert len(small.lines) == pytest.approx(len(large.lines), rel=0.01)
        one, two = (
            np.column_stack([[line[[0, -1]].ravel() for line in rows.lines], widest(rows)]) / size
            for rows, size in ((small, 1), (large, per))
        )
        off = np.array([np.abs(two - stroke).max(axis=1).min() for stroke in one])
        assert np.mean(off < 1.5) > 0.95


def test_the_seed_changes_the_strokes_and_nothing_else_does() -> None:
    """One seed gives the same strokes twice, and another gives others."""
    one, same, other = (hatch_rows(cone(), row=12, seed=seed) for seed in (1, 1, 2))
    assert all(map(np.array_equal, one.lines + one.widths, same.lines + same.widths))
    assert not np.array_equal(one.lines[0], other.lines[0])


def test_heights_may_be_whole_numbers_and_are_not_changed() -> None:
    """A field of integers is read as it is, and the caller's array is left alone."""
    field = np.rint(20 * cone()).astype(np.int32)
    before = field.copy()
    assert len(hatch_rows(field, row=240).lines) > 200
    assert np.array_equal(field, before)


@pytest.mark.parametrize(
    ("wrong", "says"),
    [
        ({"height": np.zeros(9)}, "height has shape"),
        ({"height": np.zeros((1, 9))}, "height has shape"),
        ({"bare": np.zeros((3, 4))}, r"bare has shape \(3, 4\), and the heights are \(9, 9\)"),
        ({"row": 0.0}, "row is over 0"),
        ({"row": np.inf}, "row is over 0"),
        ({"spacing_px": 0.0}, "spacing_px is over 0"),
        ({"spacing_px": np.nan}, "spacing_px is over 0"),
    ],
    ids=["a-line", "one-row", "other-mask", "no-row", "endless-row", "no-spacing", "nan-spacing"],
)
def test_what_cannot_be_drawn_is_refused(wrong: dict[str, Any], says: str) -> None:
    """Each thing that makes no sense raises, and says which it is."""
    asked: dict[str, Any] = {"height": np.zeros((9, 9)), "row": 2.0, **wrong}
    with pytest.raises(ValueError, match=says):
        hatch_rows(asked.pop("height"), **asked)


@pytest.mark.parametrize(
    ("wrong", "says"),
    [
        ({"azimuth_deg": np.nan}, "azimuth_deg is an angle"),
        ({"lit": -0.1}, "lit is a share"),
        ({"shaded": 1.1}, "shaded is a share"),
    ],
    ids=["no-angle", "under", "over"],
)
def test_a_light_that_is_none_is_refused(wrong: dict[str, float], says: str) -> None:
    """An angle has to be a number and a share from 0 to 1, and both ends are allowed."""
    Light(lit=0.0, shaded=1.0)
    with pytest.raises(ValueError, match=says):
        Light(**wrong)
