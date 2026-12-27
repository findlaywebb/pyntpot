"""Pen shading: where the strokes run, how close they lie, and what they never do."""

import numpy as np
import pytest

from pyntpot.ink.hatching import hatch

S = 160


def flat(tone: float) -> np.ndarray:
    """An even tone over a small plate."""
    return np.full((S, S), tone, np.float32)


def length(lines: list[np.ndarray]) -> float:
    """How far a pen travels to draw them all."""
    return float(sum(np.hypot(*np.diff(line, axis=0).T).sum() for line in lines))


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
            ({"length_px": float("nan")}, "length_px has a value that is not finite"),
        ],
        ids=["over-1", "negative", "flat-array", "angle-shape", "order", "zero", "length"],
    )
    def test_a_wrong_argument_is_refused(self, given: dict[str, object], message: str) -> None:
        """A tone, angle, spacing or length that means nothing raises, naming the argument."""
        settings: dict[str, object] = {"tone": flat(0.5), "angle": 0.0} | given
        with pytest.raises(ValueError, match=f"^{message}"):
            hatch(settings.pop("tone"), **settings)  # ty: ignore[invalid-argument-type]
