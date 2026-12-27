"""Split the golden tests into shards, so that several runners share one golden run.

`--golden-shard=K/N` (`tests/conftest.py`) keeps shard K of N; `golden.yml` gives each macOS
runner one. `parse_shard` reads the option, `keep_shard` splits the collected tests, and
`assign_shards` is the split itself.

A unit is what must stay on one runner: a test, or all the tests of one `xdist_group`, which
share a paint. Units go dearest first onto the shard with the lowest running cost,
ties by name and then to the lowest shard.

Invariants: only tests marked `golden` are split; every other test is kept in every shard.
Every golden test is in exactly one shard, because each shard computes the same assignment
of the whole golden selection, whatever order it was collected in. A test `COSTS` does not
name still gets a shard, at `DEFAULT_COST`: a wrong cost makes a shard slower, never a test
missing.

It does not measure anything, choose the number of shards, or order the tests.
"""

import re
from collections.abc import Mapping, Sequence
from typing import NamedTuple

import pytest

#: The seconds of the units that cost most, by group name, test ID or test module; the
#: most specific name wins. Measured on one Linux machine; only their proportions matter.
COSTS: dict[str, float] = {
    "default_paint": 76,
    "tests/examples/test_how_to_line_effects.py": 20,
    "tests/examples/test_how_to_line_effects.py::TestFigures::test_a_figure_is_one_image_that_is_not_flat[presets]": 40,
    "tests/examples/test_how_to_own_provider.py": 20,
    "tests/examples/test_how_to_theme.py": 10,
    "tests/examples/test_how_to_water.py": 35,
    "tests/examples/test_setting_grids.py": 12,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[explanation/map-plates.webp]": 12,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[explanation/map-stages.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[gallery/route-map.webp]": 11,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[hero.webp]": 32,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/card-sizes.webp]": 15,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/command-line.webp]": 16,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/line-effects-presets.webp]": 37,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/line-effects.webp]": 29,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-chosen.webp]": 21,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-intents.webp]": 24,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-notes.webp]": 16,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-places.webp]": 24,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-stretch.webp]": 22,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/names-wrap.webp]": 17,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/relief-fell.webp]": 22,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/relief-strength.webp]": 13,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/route-ink.webp]": 23,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/seeds.webp]": 34,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-colours.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-cover-order.webp]": 18,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-effects.webp]": 33,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-extends.webp]": 12,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-first.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-palette.webp]": 14,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-pigments.webp]": 9,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-pin-angle.webp]": 30,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-pins.webp]": 35,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-reserve.webp]": 33,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-themes.webp]": 30,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-transparency.webp]": 30,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/theme-unions.webp]": 33,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/water-bridges.webp]": 35,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/water-lines-close.webp]": 31,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[how-to/water-lines.webp]": 35,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/bold.webp]": 14,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/oxford-bold.webp]": 15,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/oxford-pen-and-ink.webp]": 15,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/oxford-sepia.webp]": 15,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/oxford-winter.webp]": 15,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/pen-and-ink.webp]": 12,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/sepia.webp]": 22,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[map-styles/winter.webp]": 16,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[painting-with-python/tree-family.webp]": 11,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[places/ambleside.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[places/oxford.webp]": 12,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[places/skye.webp]": 38,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[places/y-fenni.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[places/yr-wyddfa.webp]": 11,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[reference/style-land-cover.webp]": 10,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[reference/style-ribbon.webp]": 11,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[reference/style-rivers.webp]": 16,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[reference/style-roads.webp]": 27,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[social-preview.jpg]": 55,
    "tests/golden/test_docs_images.py::test_each_image_matches_a_fresh_paint[tutorials/route-map.webp]": 14,
    "tests/golden/test_map_styles.py": 18,
    "tests/golden/test_pictures.py": 27,
    "tests/golden/test_places.py": 18,
    "tests/golden/test_places.py::test_a_focus_place_paints_from_its_cache_alone[skye]": 71,
    "tests/golden/test_theme_preview.py": 8,
    "tests/unit/maps/test_cli.py": 19,
}

#: The cost of a unit `COSTS` does not name: the mean of the other docs images.
DEFAULT_COST = 3.6


class Shard(NamedTuple):
    """One shard of a golden run: `index` counts from 1 to `count`."""

    index: int
    count: int


def parse_shard(text: str) -> Shard:
    """Read `K/N` as shard K of N.

    Raises:
        ValueError: `text` is not two whole numbers around a `/`, or K is not between 1 and N.
    """
    match = re.fullmatch(r"([0-9]+)/([0-9]+)", text)
    if match is None:
        raise ValueError(f"golden shard {text!r} is not of the form K/N")
    shard = Shard(index=int(match[1]), count=int(match[2]))
    if not 1 <= shard.index <= shard.count:
        raise ValueError(f"golden shard {text!r}: K is not between 1 and N")
    return shard


def assign_shards(costs: Mapping[str, float], count: int) -> dict[str, int]:
    """Map each unit to its shard, from 1 to `count`, balancing the shards' total cost."""
    totals = [0.0] * count
    shards: dict[str, int] = {}
    for unit, cost in sorted(costs.items(), key=lambda item: (-item[1], item[0])):
        lightest = min(range(count), key=totals.__getitem__)
        totals[lightest] += cost
        shards[unit] = lightest + 1
    return shards


def keep_shard(
    items: Sequence[pytest.Item], shard: Shard
) -> tuple[list[pytest.Item], list[pytest.Item]]:
    """Split collected tests into those this shard runs and those it leaves to the others.

    Both lists keep the order of `items`.
    """
    unit_of = {item: _unit(item) for item in items if item.get_closest_marker("golden")}
    shards = assign_shards({unit: _cost(unit) for unit in unit_of.values()}, shard.count)
    kept: list[pytest.Item] = []
    left: list[pytest.Item] = []
    for item in items:
        mine = item not in unit_of or shards[unit_of[item]] == shard.index
        (kept if mine else left).append(item)
    return kept, left


def _unit(item: pytest.Item) -> str:
    """Return the name of the test's `xdist_group`, or its own ID when it is in none."""
    group = item.get_closest_marker("xdist_group")
    return item.nodeid if group is None else str(group.args[0])


def _cost(unit: str) -> float:
    """Return a unit's cost: its own, its test module's, or the default."""
    return COSTS.get(unit, COSTS.get(unit.partition("::")[0], DEFAULT_COST))
