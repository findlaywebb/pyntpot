"""A wash worked in a window of the sheet: the bits the whole sheet would have."""

import numpy as np
import pytest

from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import WashOptions, wash
from pyntpot.ink.windowing import window_round


def patch(shape: tuple[int, int]) -> np.ndarray:
    """A soft-edged blot in the middle of a plate."""
    rows, columns = np.ogrid[: shape[0], : shape[1]]
    away = np.hypot(rows - shape[0] * 0.55, columns - shape[1] * 0.4)
    return np.clip(28.0 - away, 0.0, 1.0).astype(np.float32)


@pytest.mark.parametrize("damp", [1.0, 3.0], ids=["as-it-comes", "wet"])
@pytest.mark.parametrize("room", [20, 40])
def test_a_wash_in_a_window_is_the_wash_of_the_whole_sheet(damp: float, room: int) -> None:
    """Cut 20 pixels wider than its cover or more, a wash is laid bit for bit the same."""
    sheet = Sheet(w=260, h=200, gran_px=5.0, seed=3, fibre=0.3, damp=damp)
    cover, strong = patch((200, 260)), WashOptions(wobble=6.0, dry=3.0, rim_px=7.0)
    window = window_round(cover, room)
    assert window is not None
    whole = wash(cover, sheet, body=0.8, pool=0.5, options=strong)
    part = wash(cover[window], sheet._window(*window), body=0.8, pool=0.5, options=strong)
    assert np.array_equal(part, whole[window])
    assert whole.sum() == pytest.approx(part.sum())
    assert part.shape < whole.shape


def test_a_window_keeps_the_sheet_and_draws_for_itself() -> None:
    """It has the sheet's damp and scale, and noise of its own that leaves the sheet's alone."""
    sheet = Sheet(w=90, h=80, gran_px=5.0, seed=3, damp=2.0, scale=0.5)
    twin = Sheet(w=90, h=80, gran_px=5.0, seed=3, damp=2.0, scale=0.5)
    one = sheet._window(slice(10, 50), slice(20, 70))
    two = sheet._window(slice(10, 50), slice(21, 71))
    assert (one.h, one.w, one.damp, one.scale) == (40, 50, 2.0, 0.5)
    assert one.seed != two.seed != sheet.seed
    assert not np.array_equal(one.noise(9.0), two.noise(9.0))
    assert np.array_equal(sheet.noise(9.0), twin.noise(9.0))


def test_the_window_stops_at_the_plates_edge() -> None:
    """A mark in a corner has room only where the plate goes on, and a bare plate has no window."""
    mask = np.zeros((30, 50), np.float32)
    assert window_round(mask, 4) is None
    mask[2, 45] = 0.1
    assert window_round(mask, 4.2) == (slice(0, 8), slice(40, 50))
