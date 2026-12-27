"""Pen shading: where the strokes run, how close they lie, and what they never do."""

import numpy as np
import pytest

from pyntpot.ink.hatching import hatch
from pyntpot.ink.placed_points import PlacedPoints

S = 160


def flat(tone: float) -> np.ndarray:
    """An even tone over a small plate."""
    return np.full((S, S), tone, np.float32)


def length(lines: list[np.ndarray]) -> float:
    """How far a pen travels to draw them all."""
    return float(sum(np.hypot(*np.diff(line, axis=0).T).sum() for line in lines))


def side(a: np.ndarray, b: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Which side of the line from `a` to `b` a point lies on, as a sign."""
    along, off = b - a, p - a
    return along[..., 0] * off[..., 1] - along[..., 1] * off[..., 0]


def circles() -> np.ndarray:
    """An angle that runs round the middle of the plate."""
    yy, xx = np.mgrid[0:S, 0:S] - S / 2
    return np.arctan2(yy, xx) + np.pi / 2


class TestTone:
    """The tone sets how close the strokes lie, and where there are none."""

    def test_a_darker_tone_takes_more_ink(self) -> None:
        """The strokes on a darker plate are longer in all, in the order of the tones."""
        drawn = [length(hatch(flat(tone), angle=0.4)) for tone in (0.1, 0.4, 0.7, 1.0)]
        assert drawn == sorted(drawn)
        assert drawn[3] > 2 * drawn[0]

    def test_no_stroke_enters_bare_paper(self) -> None:
        """Every point of every stroke lies where the tone is over 0."""
        tone = flat(0.8)
        tone[40:120, 60:110] = 0.0
        lines = hatch(tone, angle=0.2)
        at = np.concatenate(lines).astype(int)
        assert len(lines) > 50
        assert (tone[at[:, 1], at[:, 0]] > 0).all()

    def test_a_plate_of_no_tone_is_bare(self) -> None:
        """No tone anywhere gives no strokes."""
        assert hatch(flat(0.0), angle=0.0) == []

    def test_the_spacing_is_the_one_asked_for(self) -> None:
        """At full tone the strokes start the nearer spacing apart, and at the palest the farther."""
        dark = hatch(flat(1.0), angle=0.0, spacing_px=(4.0, 16.0))
        pale = hatch(flat(0.001), angle=0.0, spacing_px=(4.0, 16.0))
        assert S * S / length(dark) == pytest.approx(4.0 * 1.3, rel=0.25)
        assert S * S / length(pale) == pytest.approx(16.0 * 1.3, rel=0.25)


class TestAngle:
    """The strokes follow the angle, a number or a field."""

    @pytest.mark.parametrize("angle", [0.0, 0.7, -1.2, 2.6], ids=["flat", "down", "up", "back"])
    def test_a_number_gives_straight_strokes_that_way(self, angle: float) -> None:
        """Every step of every stroke runs along the one angle, y down, and in its sense."""
        steps = np.concatenate([np.diff(line, axis=0) for line in hatch(flat(0.5), angle=angle)])
        assert np.allclose(np.arctan2(steps[:, 1], steps[:, 0]), angle, atol=1e-6)

    def test_a_field_is_followed(self) -> None:
        """Strokes round a centre keep their distance from it."""
        for line in hatch(flat(0.6), angle=circles(), length_px=40.0):
            away = np.hypot(*(line - S / 2).T)
            if away.min() > 15:
                assert np.ptp(away) < 3.0

    def test_a_half_turn_is_the_same_direction(self) -> None:
        """Turning the angle half round at random pixels gives the same strokes, either way along."""
        turned = circles() + np.pi * np.random.default_rng(3).integers(0, 2, (S, S))
        plain, flipped = hatch(flat(0.6), angle=circles()), hatch(flat(0.6), angle=turned)
        assert len(plain) == len(flipped)
        for a, b in zip(plain, flipped, strict=True):
            assert np.allclose(a, b, atol=1e-6) or np.allclose(a, b[::-1], atol=1e-6)

    def test_no_stroke_turns_back(self) -> None:
        """A stroke round a tight centre ends before it has turned a right angle either way."""
        for line in hatch(flat(1.0), angle=circles(), length_px=400.0):
            steps = np.diff(line, axis=0)
            assert ((steps[:-1] * steps[1:]).sum(axis=1) > 0).all()
            assert (steps @ (line[-1] - line[0]) > 0).all()

    def test_no_angle_means_no_stroke(self) -> None:
        """Where the angle is not finite nothing is drawn."""
        angle = np.zeros((S, S))
        angle[:, 80:] = np.nan
        assert max(line[:, 0].max() for line in hatch(flat(0.8), angle=angle)) < 80


class TestStrokes:
    """What comes back, and what it repeats for."""

    def test_the_strokes_stay_on_the_plate(self) -> None:
        """Every point has a pixel under it, and every stroke is long enough to draw."""
        lines = hatch(flat(1.0), angle=0.9)
        every = np.concatenate(lines)
        assert every.min() >= 0
        assert every.max() < S
        assert min(length([line]) for line in lines) >= 2.5 * 3.0 - 1e-6

    def test_one_spacing_under_a_pixel_is_kept(self) -> None:
        """Both spacings may be one number, and under a pixel strokes still keep apart."""
        lines = hatch(np.ones((24, 24)), angle=0.0, spacing_px=(0.8, 0.8), length_px=200.0)
        rows = np.sort([line[0, 1] for line in lines if np.ptp(line[:, 0]) > 20])
        assert len(rows) > 10
        assert np.diff(rows).min() > 0.3

    @pytest.mark.parametrize("near", [0.8, 1.0, 3.0], ids=["under-a-pixel", "a-pixel", "wide"])
    def test_no_two_strokes_cross(self, near: float) -> None:
        """Where the angle jumps every few pixels, no step of one stroke crosses a step of another."""
        turn = np.random.default_rng(1).uniform(0, 6.3, (8, 8)).repeat(6, 0).repeat(6, 1)
        lines = hatch(np.ones((48, 48)), angle=turn, spacing_px=(near, near), length_px=30.0)
        ends = np.concatenate([np.hstack([line[:-1], line[1:]]) for line in lines])
        owner = np.repeat(np.arange(len(lines)), [len(line) - 1 for line in lines])
        a, b = ends[:, None, :2], ends[:, None, 2:]
        c, d = ends[None, :, :2], ends[None, :, 2:]
        apart = side(a, b, c) * side(a, b, d) < 0
        across = side(c, d, a) * side(c, d, b) < 0
        assert not (apart & across & (owner[:, None] != owner[None])).any()

    def test_a_length_too_short_to_keep_gives_no_strokes(self) -> None:
        """A stroke under two and a half of the nearest spacing is left out, and so all of these are."""
        assert hatch(flat(0.5), angle=0.0, spacing_px=(10.0, 20.0), length_px=17.0) == []
        assert hatch(flat(0.5), angle=0.0, spacing_px=(10.0, 20.0), length_px=40.0)

    def test_strokes_are_about_as_long_as_asked(self) -> None:
        """No stroke is longer than 1.4 times the length, and some come near the length itself."""
        far = [length([line]) for line in hatch(flat(0.1), angle=0.0, length_px=40.0)]
        assert max(far) <= 1.4 * 40.0
        assert max(far) > 40.0

    def test_the_strokes_repeat_for_a_seed(self) -> None:
        """One seed gives one set of strokes, and another seed another."""
        first, again = hatch(flat(0.5), angle=0.3, seed=4), hatch(flat(0.5), angle=0.3, seed=4)
        assert all(np.array_equal(a, b) for a, b in zip(first, again, strict=True))
        assert not np.array_equal(first[0], hatch(flat(0.5), angle=0.3, seed=5)[0])


class TestPlaced:
    """The points of the strokes placed so far, looked up by where they are."""

    def test_near_finds_what_a_search_of_every_point_finds(self) -> None:
        """A point is near when one placed is nearer than the gap, wherever on the plate they are."""
        rng = np.random.default_rng(2)
        placed = PlacedPoints((98, 161), 9.0)
        points = rng.uniform(0, (161, 98), (60, 2))
        placed.add([(float(x), float(y)) for x, y in points])
        for x, y in rng.uniform(0, (161, 98), (600, 2)):
            for gap in (2.0, 9.0):
                away = np.hypot(points[:, 0] - x, points[:, 1] - y)
                assert placed.near(float(x), float(y), gap) == bool((away < gap).any())

    def test_a_point_just_as_far_as_the_gap_is_not_near(self) -> None:
        """The gap itself is far enough."""
        placed = PlacedPoints((20, 20), 5.0)
        placed.add([(4.0, 4.0)])
        assert not placed.near(7.0, 4.0, 3.0)
        assert placed.near(6.9, 4.0, 3.0)


class TestRefusals:
    """Arguments that mean nothing are refused by name."""

    @pytest.mark.parametrize(
        ("given", "message"),
        [
            ({"tone": flat(1.5)}, "tone goes over 1"),
            ({"tone": flat(-0.5)}, "tone has a value under 0"),
            ({"tone": np.zeros(9)}, r"tone has shape \(9,\), and a tone is \(h, w\)"),
            (
                {"angle": np.zeros((S, 3))},
                r"angle has shape \(160, 3\), and the tone is \(160, 160\)",
            ),
            ({"spacing_px": (8.0, 4.0)}, r"spacing_px is \(nearest, farthest\), both over 0"),
            ({"spacing_px": (0.0, 4.0)}, r"spacing_px is \(nearest, farthest\), both over 0"),
            ({"spacing_px": (4.0, np.inf)}, r"spacing_px is \(nearest, farthest\), both over 0"),
            ({"length_px": float("nan")}, "length_px has a value that is not finite"),
        ],
        ids=[
            "over-1",
            "negative",
            "flat-array",
            "angle-shape",
            "order",
            "zero",
            "endless",
            "length",
        ],
    )
    def test_a_wrong_argument_is_refused(self, given: dict[str, object], message: str) -> None:
        """A tone, angle, spacing or length that means nothing raises, naming the argument."""
        settings: dict[str, object] = {"tone": flat(0.5), "angle": 0.0} | given
        with pytest.raises(ValueError, match=f"^{message}"):
            hatch(settings.pop("tone"), **settings)  # ty: ignore[invalid-argument-type]
