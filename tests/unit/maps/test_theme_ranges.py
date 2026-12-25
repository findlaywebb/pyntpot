"""A theme's numbers are range-checked at load, from one table the schema is written from too."""

import dataclasses
import operator
import typing
from pathlib import Path
from typing import Any

import pytest

from pyntpot.maps import Style
from pyntpot.maps.style import _groups
from pyntpot.maps.theme_check import check_theme
from pyntpot.maps.theme_errors import ThemeError
from pyntpot.maps.theme_ranges import STYLE_RANGES, Range, range_at
from pyntpot.maps.theme_schema import theme_schema

from support import REPO_ROOT
from support.theme_files import theme_file, write_theme

#: The gaps a name is tried at from its anchor, `PlacementStyle`'s two ladders.
RAILS = tuple[float, float, float, float]

#: The types a ranged field may have: a number, or a fixed tuple of numbers.
NUMERIC = (int, float, tuple[int, int], tuple[float, float], RAILS)


def _found(text: str) -> list[tuple[str, int | None, str]]:
    """Each problem checking the inline theme `text` finds, as its key, line and message."""
    _table, problems = check_theme(theme_file(text), _groups())
    return [(problem.key, problem.line, problem.message) for problem in problems]


def _numbers(value: float | tuple[float, ...]) -> tuple[float, ...]:
    """The numbers of a field's value: itself, or each item of a tuple."""
    return value if isinstance(value, tuple) else (value,)


class TestRange:
    """One field's bounds: what lies inside, and how a value outside is described."""

    @pytest.mark.parametrize(
        ("bounds", "value"),
        [
            (Range(low=0.0, high=1.0), 0.0),
            (Range(low=0.0, high=1.0), 1.0),
            (Range(low=1), 1),
            (Range(above=0), 0.001),
            (Range(high=100), -5),
        ],
        ids=["low-end", "high-end", "at-the-least", "just-above", "no-lower-bound"],
    )
    def test_a_value_inside_is_no_problem(self, bounds: Range, value: float) -> None:
        """A value on or inside the bounds is not a problem."""
        assert bounds.problem(value) is None

    @pytest.mark.parametrize(
        ("bounds", "value", "message"),
        [
            (Range(low=0.0, high=1.0), 2.0, "2.0 is not from 0 to 1"),
            (Range(low=0.0, high=0.9), -0.1, "-0.1 is not from 0 to 0.9"),
            (Range(low=1), 0, "0 is not 1 or more"),
            (Range(above=0), 0.0, "0.0 is not more than 0"),
            (Range(high=100), 101, "101 is not 100 or less"),
            (Range(above=0, high=5), 6.0, "6.0 is not more than 0 and 5 or less"),
            (Range(low=0), float("inf"), "inf is not 0 or more"),
            (Range(low=0.0, high=1.0), float("nan"), "nan is not from 0 to 1"),
        ],
        ids=["over", "under", "below-one", "open-end", "above-most", "open-pair", "inf", "nan"],
    )
    def test_a_value_outside_is_described_with_the_bounds(
        self, bounds: Range, value: float, message: str
    ) -> None:
        """A value outside the bounds, or not finite, is a problem naming the value and bounds."""
        assert bounds.problem(value) == message

    @pytest.mark.parametrize(
        ("bounds", "keywords"),
        [
            (Range(low=0.0, high=1.0), {"minimum": 0.0, "maximum": 1.0}),
            (Range(low=1), {"minimum": 1}),
            (Range(above=0), {"exclusiveMinimum": 0}),
            (Range(high=100), {"maximum": 100}),
        ],
        ids=["both", "least", "open", "most"],
    )
    def test_the_schema_keywords_state_the_bounds(
        self, bounds: Range, keywords: dict[str, float]
    ) -> None:
        """A range's JSON Schema keywords are its bounds, a missing bound left out."""
        assert bounds.schema() == keywords


class TestTheTable:
    """`STYLE_RANGES` names real numeric fields, and the default look lies inside it."""

    @pytest.mark.parametrize("path", sorted(STYLE_RANGES), ids=".".join)
    def test_each_path_is_a_numeric_field_of_the_model(self, path: tuple[str, ...]) -> None:
        """Every ranged key path is a group's field typed as a number or a tuple of numbers."""
        hint: typing.Any = _groups()[path[0]]
        for field in path[1:]:
            hint = typing.get_type_hints(hint)[field]
        assert hint in NUMERIC

    @pytest.mark.parametrize("path", sorted(STYLE_RANGES), ids=".".join)
    def test_each_default_lies_in_its_range(self, path: tuple[str, ...]) -> None:
        """The default look's value for every ranged field is inside the field's range."""
        value = operator.attrgetter(".".join(path))(Style())
        assert [STYLE_RANGES[path].problem(number) for number in _numbers(value)] == [None] * len(
            _numbers(value)
        )

    @pytest.mark.parametrize("path", sorted(STYLE_RANGES), ids=".".join)
    def test_each_range_has_a_bound_and_one_lower_bound_at_most(
        self, path: tuple[str, ...]
    ) -> None:
        """A range has some bound, and never both a closed and an open lower bound."""
        bounds = dataclasses.astuple(STYLE_RANGES[path])
        assert any(bound is not None for bound in bounds)
        assert STYLE_RANGES[path].low is None or STYLE_RANGES[path].above is None

    def test_a_field_with_no_entry_has_no_range(self) -> None:
        """A field whose reader takes any number, such as the pen's angle, has no range."""
        assert range_at(("nib", "label_pen_angle_deg")) is None
        assert range_at(("route_ink", "opacity")) == Range(low=0.0, high=1.0)


class TestCheckedAtLoad:
    """`theme_check` refuses a number outside its field's range, at its key and line."""

    def test_the_issues_two_values_are_refused_where_they_are_written(self) -> None:
        """A negative display width and an opacity of 2 are each a problem at their own line."""
        text = "extends: sepia\ncard:\n  display_px: -5\nroute_ink:\n  opacity: 2.0\n"
        assert _found(text) == [
            ("card.display_px", 3, "-5 is not 1 or more"),
            ("route_ink.opacity", 5, "2.0 is not from 0 to 1"),
        ]

    def test_a_refused_number_is_left_out_of_the_table(self) -> None:
        """A number outside its range does not reach the checked table; its neighbour does."""
        table, _problems = check_theme(
            theme_file("card:\n  display_px: 0\n  supersample: 3\n"), _groups()
        )
        assert table == {"card": {"supersample": 3}}

    def test_each_item_of_a_tuple_is_checked(self) -> None:
        """A fixed tuple's range is each item's, and the item outside is the one named."""
        assert _found("card:\n  dark_grid: [80, 0]\n") == [
            ("card.dark_grid", 2, "0 is not 1 or more")
        ]

    @pytest.mark.parametrize(
        ("text", "problem"),
        [
            ("paper:\n  webp_quality: 101\n", "101 is not from 0 to 100"),
            ("paper:\n  sheet_seed: -1\n", "-1 is not 0 or more"),
            ("wash:\n  separation_share: 0.95\n", "0.95 is not from 0 to 0.9"),
            ("basemap:\n  cell_m: 0\n", "0.0 is not more than 0"),
            ("wash:\n  sea_variation_amount: .inf\n", "inf is not from 0 to 1"),
            ("route_ink:\n  px: .nan\n", "nan is not 0 or more"),
        ],
        ids=["quality", "seed", "share", "divisor", "infinity", "not-a-number"],
    )
    def test_a_value_outside_names_its_bounds(self, text: str, problem: str) -> None:
        """Each kind of range refuses a value outside it with the bounds in the message."""
        assert [message for _key, _line, message in _found(text)] == [problem]

    @pytest.mark.parametrize(
        "text",
        [
            "route_ink:\n  opacity: 0\n",
            "route_ink:\n  opacity: 1\n",
            "card:\n  display_px: 1\n  supersample: 1\n  dark_grid: [1, 1]\n",
            "paper:\n  webp_quality: 0\n  paper_quality: 100\n",
            "nib:\n  label_pen_angle_deg: -400.0\n",
        ],
        ids=["least-share", "most-share", "least-card", "quality-ends", "unranged"],
    )
    def test_a_value_on_a_bound_or_with_no_range_loads(self, text: str) -> None:
        """A value on its bound, and any number for a field with no range, is no problem."""
        assert _found(text) == []

    def test_a_wrong_type_is_reported_once_as_a_type(self) -> None:
        """A value of the wrong type is a type problem, with no range problem beside it."""
        assert _found('route_ink:\n  opacity: "2"\n') == [
            ("route_ink.opacity", 2, "'2' is not a number")
        ]

    def test_style_from_yaml_names_the_file_the_key_and_the_line(self, tmp_path: Path) -> None:
        """Loading a theme with a number out of range raises with its file, key and line."""
        path = write_theme(tmp_path, "wide.yaml", "extends: sepia\nroute_ink:\n  opacity: 2.0\n")
        with pytest.raises(ThemeError) as caught:
            Style.from_yaml(path)
        assert f"{path}:3: route_ink.opacity: 2.0 is not from 0 to 1" in str(caught.value)


class TestInTheSchema:
    """The schema states each range as `minimum`, `exclusiveMinimum` and `maximum`."""

    def test_every_range_is_written_at_its_field(self) -> None:
        """Each ranged field's schema node, or each item's of a tuple, carries the keywords."""
        schema: Any = theme_schema()
        for path, bounds in STYLE_RANGES.items():
            node = schema
            for key in path:
                node = node["properties"][key]
            for leaf in node.get("prefixItems", [node]):
                stated = {
                    k: leaf[k] for k in ("minimum", "exclusiveMinimum", "maximum") if k in leaf
                }
                assert stated == bounds.schema(), ".".join(path)

    def test_the_pinned_nodes(self) -> None:
        """The opacity, the display width and the grid cell are written as pinned here."""
        groups: Any = theme_schema()["properties"]
        opacity = groups["route_ink"]["properties"]["opacity"]
        assert (opacity["type"], opacity["minimum"], opacity["maximum"]) == ("number", 0.0, 1.0)
        width = groups["card"]["properties"]["display_px"]
        assert (width["type"], width["minimum"], "maximum" in width) == ("integer", 1, False)
        assert groups["basemap"]["properties"]["cell_m"]["exclusiveMinimum"] == 0

    def test_a_field_with_no_range_has_no_bound(self) -> None:
        """A field outside the table carries none of the three keywords."""
        groups: Any = theme_schema()["properties"]
        node = groups["nib"]["properties"]["label_pen_angle_deg"]
        assert not {"minimum", "exclusiveMinimum", "maximum"} & set(node)


#: Every theme file the repository ships: the packaged themes and the examples.
SHIPPED = sorted(
    [
        *(REPO_ROOT / "src" / "pyntpot" / "maps" / "themes").glob("*.yaml"),
        *(REPO_ROOT / "examples" / "themes").glob("*.yaml"),
    ]
)

#: The four packaged themes and the seven examples.
SHIPPED_AT_LEAST = 11


@pytest.mark.parametrize("path", SHIPPED, ids=[path.stem for path in SHIPPED])
def test_every_shipped_theme_still_loads(path: Path) -> None:
    """Each packaged and example theme lies inside every range, so it loads."""
    assert Style.from_yaml(path).digest()


def test_the_shipped_themes_are_all_found() -> None:
    """The packaged and example theme files are found, so the test above checks them."""
    assert len(SHIPPED) >= SHIPPED_AT_LEAST
