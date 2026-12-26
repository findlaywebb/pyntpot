"""The order land cover paints in: a theme states it whole, and the painter follows it."""

import dataclasses
import shutil
from pathlib import Path

import pytest

from pyntpot.maps import CoverStyle, Style, ThemeError, Track
from pyntpot.maps.cache import Cache
from pyntpot.maps.cover import COVER_ORDER, cover_order_problems
from pyntpot.maps.layers import BasemapInputs, build_basemap
from pyntpot.maps.painter.cover import _washed, paint_cover
from pyntpot.maps.painter.job import PlateStack
from pyntpot.maps.theme_schema import theme_schema

from .painter.jobs import square, tiny_job
from support.paths import FIXTURE_DIR, KEY
from support.theme_files import write_theme

#: The default order with college land moved to just above the town, so over the greens.
CAMPUS_OVER_GREENS = (
    "farmland",
    "meadow",
    "orchard",
    "scrub",
    "heath",
    "sand",
    "rock",
    "wetland",
    "built",
    "campus",
    "works",
    "wood",
)


def _theme(order: tuple[str, ...]) -> str:
    """A theme over the default whose one field is `order`, on its third line."""
    return f"extends: default\ncover:\n  cover_order: [{', '.join(order)}]\n"


def _problems(path: Path) -> list[tuple[Path, str, int | None, str]]:
    """The file, key, line and message of each problem loading the theme at `path` raises."""
    with pytest.raises(ThemeError) as caught:
        Style.from_yaml(path)
    return [(p.path, p.key, p.line, p.message) for p in caught.value.problems]


class TestTheThemeField:
    """`cover.cover_order` is a list that names every cover class once."""

    def test_the_default_keeps_quads_on_top_and_the_town_over_greens(self) -> None:
        """The default order is pinned: campus below the greens, built above them, wood last."""
        assert Style().cover.cover_order == (
            "campus",
            "farmland",
            "meadow",
            "orchard",
            "scrub",
            "heath",
            "sand",
            "rock",
            "wetland",
            "built",
            "works",
            "wood",
        )

    def test_a_theme_replaces_the_whole_order(self, tmp_path: Path) -> None:
        """A theme's list is the style's order as written, and a child that sets none inherits it."""
        parent = write_theme(tmp_path, "parent.yaml", _theme(CAMPUS_OVER_GREENS))
        child = write_theme(tmp_path, "child.yaml", "extends: parent.yaml\n")
        assert Style.from_yaml(parent).cover.cover_order == CAMPUS_OVER_GREENS
        assert Style.from_yaml(child).cover.cover_order == CAMPUS_OVER_GREENS

    @pytest.mark.parametrize(
        ("order", "messages"),
        [
            (COVER_ORDER[2:], ["leaves out campus, farmland; it must name every cover class once"]),
            ((*COVER_ORDER, "wood"), ["wood is named twice"]),
            (
                (*COVER_ORDER[:-1], "wodo"),
                [
                    "'wodo' is not a cover class; did you mean wood?",
                    "leaves out wood; it must name every cover class once",
                ],
            ),
        ],
        ids=["left-out", "twice", "misspelt"],
    )
    def test_a_bad_order_is_refused_at_its_line(
        self, tmp_path: Path, order: tuple[str, ...], messages: list[str]
    ) -> None:
        """Each problem of a partial, repeated or misspelt order names the file, key and line."""
        path = write_theme(tmp_path, "bad.yaml", _theme(order))
        assert _problems(path) == [(path, "cover.cover_order", 3, text) for text in messages]

    def test_an_order_that_is_no_list_is_refused(self, tmp_path: Path) -> None:
        """A single class name in place of the list is refused at its line."""
        path = write_theme(tmp_path, "bad.yaml", "cover:\n  cover_order: wood\n")
        assert _problems(path) == [(path, "cover.cover_order", 2, "'wood' is not a list")]

    def test_a_style_built_in_python_is_refused_too(self) -> None:
        """`CoverStyle` raises on an order that leaves a class out, naming it."""
        with pytest.raises(ValueError, match="cover_order: leaves out campus, farmland"):
            CoverStyle(cover_order=("wood",))

    def test_a_repeated_problem_is_told_once(self) -> None:
        """A class named three times is one message, not two."""
        assert cover_order_problems((*COVER_ORDER, "wood", "wood")) == ("wood is named twice",)

    def test_a_new_order_repaints_the_plates_and_not_the_lettering(self) -> None:
        """Setting the order moves `base_digest` and `digest`, and leaves `lettering_digest`."""
        base = Style()
        cover = dataclasses.replace(base.cover, cover_order=CAMPUS_OVER_GREENS)
        moved = base.model_copy(update={"cover": cover})
        assert moved.digest() != base.digest()
        assert moved.base_digest() != base.base_digest()
        assert moved.lettering_digest() == base.lettering_digest()

    def test_the_schema_lists_every_class_once(self) -> None:
        """The schema's node is an array of exactly the twelve classes, each once."""
        groups = theme_schema()["properties"]
        assert isinstance(groups, dict)
        node = groups["cover"]["properties"]["cover_order"]
        assert node["items"] == {"enum": list(COVER_ORDER)}
        assert (node["minItems"], node["maxItems"], node["uniqueItems"]) == (12, 12, True)


class TestThePaintedOrder:
    """The basemap and the painter take the style's order."""

    def test_the_basemap_carries_the_styles_order(self, tmp_path: Path) -> None:
        """Ambleside's classes come back in the reverse of the default when the style reverses it."""
        shutil.copytree(FIXTURE_DIR, tmp_path, dirs_exist_ok=True)
        inputs = BasemapInputs(KEY, Track.from_gpx(tmp_path / "track.gpx"), Cache(tmp_path), [])
        base = Style()
        cover = dataclasses.replace(base.cover, cover_order=COVER_ORDER[::-1])
        usual = build_basemap(inputs, base)
        turned = build_basemap(inputs, base.model_copy(update={"cover": cover}))
        assert usual is not None and turned is not None
        assert len(usual.layers.cover_order) > 2
        assert turned.layers.cover_order == usual.layers.cover_order[::-1]

    @pytest.mark.parametrize(
        ("order", "quad", "washes"),
        [
            (
                ("campus", "meadow", "built"),
                "meadow",
                [("meadow", [2]), ("built", [3, 1])],
            ),
            (
                ("meadow", "built", "campus"),
                "campus",
                [("meadow", [1]), ("built", [2, 3])],
            ),
        ],
        ids=["quads-on-top", "campus-over-greens"],
    )
    def test_the_order_decides_whether_a_quad_stays_green(
        self, tmp_path: Path, order: tuple[str, ...], quad: str, washes: list[tuple[str, list[int]]]
    ) -> None:
        """A quad takes the later class of the two, and campus is washed with built either way."""
        cover = {
            "campus": (square(20.0, 20.0, 150.0, 200.0),),
            "meadow": (square(60.0, 60.0, 110.0, 160.0),),
            "built": (square(160.0, 20.0, 300.0, 200.0),),
        }
        job = tiny_job(tmp_path, cover=cover, cover_order=order)
        stack = PlateStack.blank(job.shape)
        paint_cover(job, stack)
        assert order[stack.label[55, 42] - 1] == quad  # the quad's centre, (85, 110) m
        assert _washed(list(order)) == washes
