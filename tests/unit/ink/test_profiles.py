"""Tests for the profiles along a stroke: its density, and the pigments it is mixed from."""

import numpy as np
import pytest

from pyntpot.ink import (
    Along,
    Brush,
    Sheet,
    brush_from_id,
    ink_aux,
    ink_density,
    pigment_densities,
    stamp,
    stamp_along,
)
from pyntpot.ink.profiles import at_stamps
from pyntpot.ink.stroke import Trace

H, W = 60, 220
LINE = np.array([(20.0, 30.0), (200.0, 30.0)])
#: A dry brush with the reservoir and the directional break on, and a pen with a set-down blot.
BRUSH_IDS = ("TRK4-d", "MAJ6-e")


def _brush(brush_id: str = "TRK4-d") -> Brush:
    """One default-look brush, eight render pixels wide."""
    return brush_from_id(brush_id, 4.0, scale=2.0)[0]


def _laid(
    brush: Brush,
    *,
    pigments: int = 1,
    line: np.ndarray = LINE,
    density: np.ndarray | None = None,
    mix: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """Every accumulator of one stroke, the ink's own under `ink`."""
    acc = np.zeros((H, W), np.float32)
    aux = ink_aux((H, W), brush, pigments=pigments)
    along = Along(density=density, mix=mix)
    stamp_along(acc, line, brush, np.random.default_rng(7), along, aux)
    return {"ink": acc, **(aux or {})}


@pytest.mark.parametrize("brush_id", BRUSH_IDS)
class TestDensityProfile:
    """`Along`'s `density`: how much ink each stamp adds."""

    @pytest.mark.parametrize("ones", [1, 24], ids=["one-value", "many"])
    def test_a_profile_of_ones_changes_no_bit(self, brush_id: str, ones: int) -> None:
        """A stroke at a density of 1 all along is the stroke with no profile, in every bit."""
        plain = _laid(_brush(brush_id))
        profiled = _laid(_brush(brush_id), density=np.ones(ones))
        assert plain.keys() == profiled.keys()
        assert all(np.array_equal(plain[k], profiled[k]) for k in plain)

    def test_it_scales_every_accumulator_alike(self, brush_id: str) -> None:
        """At a quarter density each accumulator holds a quarter, the blot and the reservoir too."""
        plain = _laid(_brush(brush_id))
        quarter = _laid(_brush(brush_id), density=np.array([0.25]))
        for key, whole in plain.items():
            np.testing.assert_allclose(quarter[key], whole * 0.25, rtol=1e-5, atol=1e-6)

    def test_it_is_read_from_the_start_to_the_end(self, brush_id: str) -> None:
        """A profile falling from 1 to 0 keeps three quarters of the ink a quarter of the way along."""
        brush = _brush(brush_id)
        plain = _laid(brush)["ink"].sum(axis=0)
        falling = _laid(brush, density=np.array([1.0, 0.0]))["ink"].sum(axis=0)
        kept = falling[60:170] / plain[60:170]
        np.testing.assert_allclose(kept, (200.0 - np.arange(60, 170)) / 180.0, atol=0.03)

    def test_a_stroke_of_no_density_lays_nothing(self, brush_id: str) -> None:
        """A density of 0 leaves every accumulator empty."""
        assert not any(a.any() for a in _laid(_brush(brush_id), density=np.zeros(3)).values())


class TestPigmentMix:
    """`Along`'s `mix` and `pigment_densities`: one stroke in several pigments."""

    @pytest.mark.parametrize("brush_id", BRUSH_IDS)
    def test_a_mix_moves_no_other_accumulator(self, brush_id: str) -> None:
        """The ink, the reservoir and the break of a mixed stroke are the plain stroke's own bits."""
        plain = _laid(_brush(brush_id))
        mixed = _laid(_brush(brush_id), pigments=2, mix=np.array([[1.0, 0.0], [0.0, 1.0]]))
        assert all(np.array_equal(plain[k], mixed[k]) for k in plain)

    @pytest.mark.parametrize("brush_id", BRUSH_IDS)
    def test_the_pigments_hold_the_ink_between_them(self, brush_id: str) -> None:
        """Three pigments' accumulators sum to the ink, blot included, whatever the rows sum to."""
        mix = np.array([[2.0, 1.0, 0.0], [0.0, 3.0, 0.5], [0.0, 0.0, 0.2]])
        got = _laid(_brush(brush_id), pigments=3, mix=mix, density=np.array([0.7, 0.4]))
        total = got["pigment0"] + got["pigment1"] + got["pigment2"]
        np.testing.assert_allclose(total, got["ink"], rtol=1e-4, atol=1e-5)
        assert got["pigment0"][:, :60].sum() > 0

    def test_the_blend_runs_from_the_first_pigment_to_the_last(self) -> None:
        """A two pigment blend is all the first at the start, half and half midway, all the second at the end."""
        got = _laid(_brush(), pigments=2, mix=np.array([[1.0, 0.0], [0.0, 1.0]]))
        cols = got["pigment1"].sum(axis=0) / np.maximum(got["ink"].sum(axis=0), 1e-6)
        assert cols[24] < 0.06
        assert cols[110] == pytest.approx(0.5, abs=0.03)
        assert cols[195] > 0.94

    def test_a_stroke_with_no_mix_is_all_the_first_pigment(self) -> None:
        """A stroke given no mix puts all its ink into the first of the pigments kept."""
        got = _laid(_brush(), pigments=2)
        assert np.array_equal(got["pigment0"], got["ink"])
        assert not got["pigment1"].any()

    def test_a_pigment_the_stroke_never_uses_is_passed_over(self) -> None:
        """A stroke all in the second of three pigments leaves the first and the third empty."""
        got = _laid(_brush(), pigments=3, mix=np.array([[0.0, 1.0, 0.0]]))
        assert np.array_equal(got["pigment1"], got["ink"])
        assert not got["pigment0"].any() and not got["pigment2"].any()

    def test_the_densities_sum_to_the_one_they_split(self) -> None:
        """A bled stroke's two densities are never negative and sum to the whole, soft edge included."""
        brush = _brush("RIV1-a")
        assert brush.bleed > 0.35
        got = _laid(brush, pigments=2, mix=np.array([[1.0, 0.0], [0.0, 1.0]]))
        acc = got.pop("ink")
        dens = ink_density(acc, brush, Sheet(w=W, h=H, gran_px=6.0, seed=3), got)
        first, second = pigment_densities(dens, got, brush)
        assert first.dtype == second.dtype == np.float32
        assert min(first.min(), second.min()) >= 0.0
        np.testing.assert_allclose(first + second, dens, atol=1e-6)
        # The last fifth of the stroke is the second pigment's, on the paper the bleed alone reached.
        bled = (acc == 0) & (dens > 1e-3)
        bled[:, :165] = False
        assert bled.any()
        assert np.all(second[bled] > 0.7 * dens[bled])

    def test_a_crossing_holds_the_pigments_that_cross(self) -> None:
        """Where a stroke's first pigment crosses its last, the middle one is absent."""
        there = np.array([(20.0, 30.0), (150.0, 30.0), (150.0, 8.0), (60.0, 8.0), (60.0, 55.0)])
        blend = np.array([[1.0, 0.0, 0.0]] * 4 + [[0.0, 1.0, 0.0]] + [[0.0, 0.0, 1.0]] * 2)
        brush = _brush()
        got = _laid(brush, pigments=3, line=there, mix=blend)
        first, middle, last = pigment_densities(np.ones((H, W), np.float32), got, brush)
        assert min(first[30, 60], last[30, 60]) > 0.2
        assert middle[30, 60] < 0.05

    def test_bare_paper_goes_to_the_first_pigment(self) -> None:
        """Where no ink was laid the first pigment takes whatever density there is."""
        brush = _brush()
        aux = ink_aux((4, 5), brush, pigments=2)
        first, second = pigment_densities(np.full((4, 5), 0.5, np.float32), aux, brush)
        assert np.all(first == 0.5) and not second.any()


class TestRefusals:
    """What the profiles refuse, before anything is drawn or laid."""

    @pytest.mark.parametrize(
        ("density", "message"),
        [
            ([], "one value or more"),
            ([[1.0, 1.0]], "one value or more"),
            ([1.0, -0.1], "0 or more"),
            ([1.0, np.nan], "finite"),
            ([np.inf], "finite"),
        ],
        ids=["empty", "two-dimensional", "negative", "nan", "infinite"],
    )
    def test_a_bad_density_profile_is_refused(self, density: list[float], message: str) -> None:
        """A density that is empty, of two ranks, negative or not finite raises `ValueError`."""
        with pytest.raises(ValueError, match=f"^a density profile must be .*{message}"):
            _laid(_brush(), density=np.array(density))

    @pytest.mark.parametrize(
        ("mix", "message"),
        [
            ([0.5, 0.5], "shaped"),
            (np.zeros((0, 2)), "shaped"),
            ([[1.0, -0.1]], "^a mix must be .*0 or more"),
            ([[1.0, np.nan]], "finite"),
            ([[1.0, 0.0], [0.0, 0.0]], "^every sample .* at least one pigment"),
            ([[1.0, 0.0, 0.0]], r"has 3 pigments and aux keeps 2.*pigments=3"),
        ],
        ids=["flat", "empty", "negative", "nan", "no-pigment", "another-count"],
    )
    def test_a_bad_mix_is_refused(self, mix: list[list[float]], message: str) -> None:
        """A mix of the wrong shape, sign or count raises `ValueError`."""
        with pytest.raises(ValueError, match=message):
            _laid(_brush(), pigments=2, mix=np.array(mix))

    def test_a_refusal_lays_nothing_and_draws_nothing(self) -> None:
        """A refused stroke leaves the accumulator empty and the generator where it was."""
        acc, rng = np.zeros((H, W), np.float32), np.random.default_rng(7)
        with pytest.raises(ValueError, match="aux keeps 0"):
            stamp_along(acc, LINE, _brush(), rng, Along(mix=np.array([[1.0, 1.0]])))
        assert not acc.any()
        assert rng.random() == np.random.default_rng(7).random()

    def test_splitting_without_pigments_is_refused(self) -> None:
        """A density with no pigments kept beside it cannot be split."""
        dens, brush = np.zeros((H, W), np.float32), _brush()
        for aux in (None, ink_aux((H, W), brush)):
            with pytest.raises(ValueError, match=r"^aux keeps no pigments.*pigments=2"):
                pigment_densities(dens, aux, brush)

    def test_splitting_a_density_of_another_shape_is_refused(self) -> None:
        """A density that is not the accumulators' shape cannot be split among them."""
        brush = _brush()
        aux = ink_aux((H, W), brush, pigments=2)
        with pytest.raises(ValueError, match=r"shape \(4, 5\) on pigments of \(60, 220\)"):
            pigment_densities(np.zeros((4, 5), np.float32), aux, brush)


def test_the_width_profile_is_the_plain_stamps_own() -> None:
    """`Along`'s `width` gives the stroke `stamp`'s `wprof` gives, in every bit, and not the plain one."""
    taper = np.array([0.2, 1.0, 0.4])
    plain, wprof, along = (np.zeros((H, W), np.float32) for _ in range(3))
    stamp(plain, LINE, _brush(), np.random.default_rng(7))
    stamp(wprof, LINE, _brush(), np.random.default_rng(7), wprof=taper)
    stamp_along(along, LINE, _brush(), np.random.default_rng(7), Along(width=taper))
    assert np.array_equal(wprof, along)
    assert not np.array_equal(plain, along)


def test_every_accumulator_is_float32() -> None:
    """The reservoir, the break and each pigment are kept in float32, as the ink is."""
    aux = ink_aux((4, 5), _brush(), pigments=2)
    assert aux is not None
    assert {key: a.dtype for key, a in aux.items()} == dict.fromkeys(
        ("res", "tooth", "pigment0", "pigment1"), np.dtype(np.float32)
    )


def test_a_profile_is_read_evenly_from_end_to_end() -> None:
    """A profile of 0, 1 and 3 over a 100 px stroke reads 0.5 at 25 px and 2 at 75 px."""
    t = np.array([0.0, 25.0, 50.0, 75.0, 100.0], np.float32)
    level = np.zeros(5, np.float32)
    stroke = Trace(t, level, level, level + 1.0, t, 100.0)
    read = at_stamps(np.array([0.0, 1.0, 3.0]), stroke)
    np.testing.assert_allclose(read, [0.0, 0.5, 1.0, 2.0, 3.0], atol=1e-6)
    assert read.dtype == np.float32


def test_the_profiles_draw_nothing_from_the_generator() -> None:
    """The generator is left where the same stroke with no profile leaves it."""
    after = []
    for density in (None, np.array([1.0, 0.2])):
        rng = np.random.default_rng(7)
        stamp_along(np.zeros((H, W), np.float32), LINE, _brush(), rng, Along(density=density))
        after.append(rng.random())
    assert after[0] == after[1]
