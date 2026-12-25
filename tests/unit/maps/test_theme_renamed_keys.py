"""A theme's renamed keys: an old key is refused at its line with what it is called now."""

import pytest

from pyntpot.maps.style import _groups
from pyntpot.maps.theme_check import RENAMED_KEYS, check_theme
from pyntpot.maps.theme_errors import ThemeProblem

from support.theme_files import theme_file


def _check(
    text: str, renamed: dict[tuple[str, ...], str] | None = None
) -> tuple[dict[str, object], tuple[ThemeProblem, ...]]:
    """Check the inline theme `text` against the style's own groups."""
    if renamed is None:
        return check_theme(theme_file(text), _groups())
    return check_theme(theme_file(text), _groups(), renamed=renamed)


def _found(text: str) -> list[tuple[str, int | None, str]]:
    """Each problem checking `text` finds, as its key, line and message."""
    _table, problems = _check(text)
    return [(problem.key, problem.line, problem.message) for problem in problems]


class TestRenamedKeys:
    """A key in the renamed table is told its new name; the real table is pinned."""

    def test_a_renamed_key_names_its_new_name(self):
        """A key in the renamed table is told what it is called now, with no suggestion."""
        table, problems = _check("wash:\n  bloom: true\n", renamed={("wash", "bloom"): "blooms"})
        assert table == {"wash": {}}
        assert [(p.key, p.line, p.message) for p in problems] == [
            ("wash.bloom", 2, "renamed to blooms")
        ]

    def test_the_old_route_ink_key_says_it_was_renamed(self):
        """The route ink's old key is refused at its line with its new name."""
        assert _found("route_ink:\n  style: pen\n") == [
            ("route_ink.style", 2, "renamed to drawn_as")
        ]

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("face:\n  label_route: outline\n", ("face.label_route", 2, "renamed to label_trace")),
            ("nib:\n  label_wash: false\n", ("nib.label_wash", 2, "renamed to label_backing_wash")),
            (
                "nib:\n  label_wash_alpha: 0.4\n",
                ("nib.label_wash_alpha", 2, "renamed to label_backing_wash_alpha"),
            ),
            (
                "nib:\n  label_wash_dark_floor: 0.3\n",
                ("nib.label_wash_dark_floor", 2, "renamed to label_backing_wash_dark_floor"),
            ),
            (
                "nib:\n  label_wash_spread: 0.5\n",
                ("nib.label_wash_spread", 2, "renamed to label_backing_wash_spread"),
            ),
        ],
        ids=["label_route", "label_wash", "alpha", "dark_floor", "spread"],
    )
    def test_an_old_lettering_key_says_it_was_renamed(
        self, text: str, expected: tuple[str, int, str]
    ) -> None:
        """The face's old trace key and the nib's four old backing wash keys name their new names."""
        assert _found(text) == [expected]

    def test_the_real_renamed_table_holds_exactly_its_seven_rows(self):
        """The real renamed table holds `drawn_as`, the moved transparency and the five lettering keys."""
        assert RENAMED_KEYS == {
            ("route_ink", "style"): "drawn_as",
            ("paper", "pigment_transparency"): "cover.pigments.<class>.transparency",
            ("face", "label_route"): "label_trace",
            ("nib", "label_wash"): "label_backing_wash",
            ("nib", "label_wash_alpha"): "label_backing_wash_alpha",
            ("nib", "label_wash_dark_floor"): "label_backing_wash_dark_floor",
            ("nib", "label_wash_spread"): "label_backing_wash_spread",
        }
