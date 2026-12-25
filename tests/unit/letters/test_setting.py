"""Tests for the hand's setting and its marks: construction, identity and defaults."""

import dataclasses
from typing import Any

import numpy as np
import pytest

from pyntpot.letters.setting import DEFAULT_LINE_PX, Mark, Setting

#: A straight line a name could be written along, in display pixels.
LINE = ((10.0, 40.0), (60.0, 38.0), (110.0, 41.0))


class TestSetting:
    """A setting is one frozen, hashable request that says plainly how it is set."""

    def test_a_setting_along_a_line_keeps_what_it_was_given(self) -> None:
        """A name along a line carries its text, size, path and manner unchanged."""
        setting = Setting("Grasmere", 14.0, path=LINE, slant=0.22, tracking=0.24, ink="water")
        assert setting.text == "Grasmere"
        assert setting.size == 14.0
        assert setting.path == LINE
        assert setting.anchor is None
        assert (setting.slant, setting.tracking, setting.ink) == (0.22, 0.24, "water")

    def test_a_path_given_as_an_array_is_kept_as_float_pairs(self) -> None:
        """An `(n, 2)` array, a list and a tuple of the same points make one equal, hashable setting, copied from the array."""
        points = np.array(LINE)
        setting = Setting("Grasmere", 14.0, path=points)
        points[0] = 0.0
        same = Setting("Grasmere", 14.0, path=[(10, 40), (60, 38), (110, 41)])
        assert setting.path == LINE
        assert isinstance(setting.path, tuple)
        assert {type(number) for point in setting.path for number in point} == {float}
        assert len({setting, same, Setting("Grasmere", 14.0, path=LINE)}) == 1

    @pytest.mark.parametrize(
        "path",
        [np.zeros((3, 3)), np.zeros(4), [(0.0, 1.0), (2.0,)]],
        ids=["three-columns", "flat", "ragged"],
    )
    def test_a_path_that_is_not_points_is_refused(self, path: Any) -> None:
        """A path whose rows are not two numbers raises a `ValueError` that says what a path is."""
        with pytest.raises(ValueError, match=r"^a path to write along is \(x, y\) points or an"):
            Setting("Tweed", 14.0, path=path)

    def test_a_flat_setting_defaults_to_one_upright_row_in_label_ink(self) -> None:
        """A flat setting with only an anchor is upright, untracked, label ink, washed."""
        setting = Setting("Keswick", 20.0, anchor=(40.0, 30.0))
        assert setting.align == "start"
        assert (setting.slant, setting.tracking) == (0.0, 0.0)
        assert setting.ink == "label"
        assert setting.lines == ()
        assert setting.backing_wash is True

    def test_equal_settings_are_equal_and_hash_alike(self) -> None:
        """Two settings built from the same values are one key."""
        one = Setting("Aviemore", 16.0, anchor=(5.0, 6.0), lines=("Avie", "more"))
        two = Setting("Aviemore", 16.0, anchor=(5.0, 6.0), lines=("Avie", "more"))
        assert one == two
        assert hash(one) == hash(two)
        assert len({one, two}) == 1

    def test_a_changed_field_is_a_different_setting(self) -> None:
        """Any one field changed makes a setting that is not equal to the first."""
        one = Setting("Settle", 16.0, anchor=(5.0, 6.0))
        assert dataclasses.replace(one, ink="route") != one
        assert dataclasses.replace(one, align="middle") != one

    def test_a_setting_is_frozen(self) -> None:
        """A setting cannot be changed after it is built."""
        setting = Setting("Hawes", 16.0, anchor=(5.0, 6.0))
        with pytest.raises(dataclasses.FrozenInstanceError):
            delattr(setting, "text")

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({}, "a setting is set from an anchor or along a path, exactly one"),
            (
                {"anchor": (1.0, 2.0), "path": LINE},
                "a setting is set from an anchor or along a path, exactly one",
            ),
            ({"path": ((1.0, 2.0),)}, "a path to write along needs at least two points"),
            (
                {"path": LINE, "lines": ("Tw", "eed")},
                "a setting along a path writes one line from the path's start",
            ),
            (
                {"path": LINE, "align": "middle"},
                "a setting along a path writes one line from the path's start",
            ),
        ],
        ids=["neither", "both", "one-point-path", "path-with-lines", "path-with-align"],
    )
    def test_an_unclear_setting_is_refused(self, kwargs: dict[str, Any], message: str) -> None:
        """A setting that is not plainly flat or plainly along one line is refused, saying which rule it breaks."""
        with pytest.raises(ValueError, match=f"^{message}$"):
            Setting("Tweed", 14.0, **kwargs)


class TestMark:
    """A mark is one stroke in display pixels with pinned defaults."""

    def test_a_mark_defaults_to_a_washed_glyph_in_label_ink_at_the_line_size(self) -> None:
        """A mark given only points is a glyph, label ink, 20 px, no pen tilt, no line angle, washed."""
        mark = Mark(pts=[(0.0, 0.0), (1.0, 1.0)])
        assert mark.role == "glyph"
        assert mark.ink == "label"
        assert mark.size == 20.0
        assert mark.pen == 0.0
        assert mark.line_angle == 0.0
        assert mark.backing_wash is True

    def test_the_default_line_size_is_twenty_pixels(self) -> None:
        """The default type size is the pinned 20 display pixels."""
        assert DEFAULT_LINE_PX == 20.0
