"""A wash whose body and pool are fields: the same wash for a number, a graded one for an array."""

import hashlib

import numpy as np
import pytest

from pyntpot.ink.checks import checked
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import WashOptions, wash

H, W = 96, 128
#: No paper in it, so what a wash lays depends on the body and the pool alone.
SMOOTH = WashOptions(wobble=0.0, dry=0.0, gran=0.0, uneven=0.0, tooth=0.0)
#: The first half of the sha256 of `block()` washed with a body of 0.52 and a pool of 0.2,
#: taken before `wash` took fields.
BEFORE = "03dbb741d4450e3464b5b3c7eedd7e26"


def block() -> tuple[Sheet, np.ndarray]:
    """A sheet and a block of cover over most of it."""
    cover = np.zeros((H, W), np.float32)
    cover[8:88, 10:118] = 1.0
    return Sheet(w=W, h=H, gran_px=6.0, seed=7), cover


def field(value: float) -> np.ndarray:
    """An array of one number, as large as the block's sheet."""
    return np.full((H, W), value, np.float32)


class TestNumbers:
    """A number paints what it painted before a field was allowed."""

    def test_a_number_paints_the_pixels_it_did(self, golden_tolerance: bool) -> None:
        """The density of a plain wash is the pinned one, to the bit on the pinning machine."""
        if golden_tolerance:
            pytest.skip("a float's last bit is the pinning machine's own")
        sheet, cover = block()
        got = wash(cover, sheet, body=0.52, pool=0.2)
        assert hashlib.sha256(got.tobytes()).hexdigest()[:32] == BEFORE

    def test_an_even_field_paints_as_its_number_does(self) -> None:
        """An array filled with one number and the number itself lay the same density."""
        sheet, cover = block()
        plain = wash(cover, sheet, body=0.5, pool=0.25)
        assert np.array_equal(wash(cover, sheet, body=field(0.5), pool=field(0.25)), plain)


class TestFields:
    """An array sets the strength pixel by pixel, at the edge as well as inside it."""

    def test_a_graded_body_fades_where_the_field_does(self) -> None:
        """A body that rises to the east lays more there, in the field's own proportion."""
        sheet, cover = block()
        ramp = np.broadcast_to(np.linspace(0.0, 1.0, W, dtype=np.float32), (H, W))
        got = wash(cover, sheet, body=ramp, pool=0.0, options=SMOOTH)
        assert got[48, 40] == pytest.approx(ramp[48, 40], abs=0.01)
        assert got[48, 90] == pytest.approx(ramp[48, 90], abs=0.01)

    def test_a_graded_pool_fades_the_edge_alone(self) -> None:
        """A pool that is 0 in the west leaves that edge as pale as the middle, and not the east's."""
        sheet, cover = block()
        pool = np.where(np.arange(W) < W / 2, 0.0, 0.4) * np.ones((H, 1))
        got = wash(cover, sheet, body=0.3, pool=pool, options=SMOOTH)
        middle, west, east = got[48, 64], got[48, 10:22].max(), got[48, 106:118].max()
        assert west == pytest.approx(middle, abs=0.01)
        assert east > middle + 0.1

    def test_a_field_is_left_as_it_was(self) -> None:
        """The caller's arrays are read and never written."""
        sheet, cover = block()
        body, pool = field(0.4), field(0.2)
        wash(cover, sheet, body=body, pool=pool)
        assert (body == np.float32(0.4)).all()
        assert (pool == np.float32(0.2)).all()


class TestChecked:
    """What the check gives back."""

    def test_a_number_comes_back_as_it_was_and_a_field_as_float32(self) -> None:
        """A number is not made an array, and an array of whole numbers is made one of floats."""
        assert type(checked("body", 0.5)) is float
        got = checked("body", np.ones((2, 3), int))
        assert got.dtype == np.float32
        assert got.shape == (2, 3)


class TestRefusals:
    """A strength that means nothing is refused by name, whatever is under it."""

    @pytest.mark.parametrize("name", ["body", "pool"])
    @pytest.mark.parametrize(
        ("value", "message"),
        [
            (np.zeros((H, W - 1)), r"has shape \(96, 127\), and the sheet is \(96, 128\)"),
            (np.full((H, W), np.nan), "has a value that is not finite"),
            (np.full((H, W), -0.1), "has a value under 0"),
            (float("inf"), "has a value that is not finite"),
            (-0.1, "has a value under 0"),
        ],
        ids=["shape", "not-finite-field", "negative-field", "not-finite", "negative"],
    )
    @pytest.mark.parametrize("filled", [1.0, 0.0], ids=["cover", "no-cover"])
    def test_a_wrong_strength_is_refused(
        self, name: str, value: float | np.ndarray, message: str, filled: float
    ) -> None:
        """A wrong shape, a value that is not finite and one under 0 each raise, naming the argument."""
        sheet, cover = block()
        body, pool = (value, 0.2) if name == "body" else (0.5, value)
        with pytest.raises(ValueError, match=f"^{name} {message}$"):
            wash(cover * np.float32(filled), sheet, body=body, pool=pool)
