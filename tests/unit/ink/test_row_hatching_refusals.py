"""What hachures refuse: heights and rows that cannot be drawn, more rows than there may be, and a light that is none."""

from typing import Any

import numpy as np
import pytest

from pyntpot.ink import Light, hatch_rows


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


@pytest.mark.parametrize(
    ("row", "told"),
    [(0.001, "20,000 rows"), (1e-300, "2e\\+301 rows"), (5e-324, "inf rows")],
    ids=["small", "tiny", "the least there is"],
)
def test_more_rows_than_can_be_drawn_are_refused(row: float, told: str) -> None:
    """Twenty metres in rows of a millimetre would take 20,000 of them, and the message has that number."""
    slope = np.tile(np.linspace(-5, 15, 40), (9, 1))
    with pytest.raises(ValueError, match=f"row is {row:g}, and heights from -5 to 15 .* {told}"):
        hatch_rows(slope, row=row)


def test_as_many_rows_as_there_may_be_are_drawn() -> None:
    """Ten thousand rows are let through, and one more is not."""
    slope = np.tile(np.linspace(0, 10_000, 4), (4, 1))
    assert hatch_rows(slope, row=1, spacing_px=9).lines == []
    with pytest.raises(ValueError, match="10,001 rows"):
        hatch_rows(1.0001 * slope, row=1, spacing_px=9)
