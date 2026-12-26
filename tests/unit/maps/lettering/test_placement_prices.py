"""A theme's placement prices decide the seat, and the shipped ones are the defaults."""

from pathlib import Path

import pytest

from pyntpot.maps import PlacementStyle, Style, ThemeError
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop
from pyntpot.maps.lettering.placement_lines import RoadLines, on_road
from pyntpot.maps.lettering.placement_marks import mark_gap

from support.lettering import flat_dark, map_card
from support.measure import flat_measure


def _seated(prices: PlacementStyle, roads: list[list[tuple[float, float]]]) -> LabelDraft:
    """Bridge House seated on a card with the roads given, at the prices given."""
    name = LabelDraft(name="Bridge House", kind="monument", px=200.0, py=150.0, size=14.0)
    (placed,) = place(
        [name],
        [],
        Backdrop(map_card(), [(0.0, 290.0), (400.0, 290.0)], flat_dark(), roads, prices=prices),
        [],
        flat_measure,
        measure_tracked=lambda text, size, tracking: flat_measure(text, size),
    )
    return placed


def _theme(tmp_path: Path, placement: str) -> Path:
    """A theme file setting `lettering.placement` to the line given."""
    theme = tmp_path / "theme.yaml"
    theme.write_text(f"extends: default\nlettering:\n  placement:\n    {placement}\n")
    return theme


def test_a_road_worth_nothing_is_no_reason_to_move() -> None:
    """The same name on the same card steps off a road at the shipped price and not at nought."""
    free = _seated(PlacementStyle(), [])
    assert free.box is not None
    x0, _y0, x1, _y1 = free.box
    road = [[((x0 + x1) / 2, 0.0), ((x0 + x1) / 2, 300.0)]]
    priced = _seated(PlacementStyle(), road)
    assert priced.box is not None
    assert on_road(priced.box, RoadLines.of(road)) == 0.0
    assert _seated(PlacementStyle(road_cost=0.0), road).box == free.box


def test_the_rails_a_theme_gives_are_the_gaps_tried() -> None:
    """A leader is as long as the rail that won, so other rails give another leader."""
    rails = (21.0, 22.0, 23.0, 24.0)
    placed = _seated(PlacementStyle(leader_rails_px=rails), [])
    assert placed.box is not None
    x0, y0, x1, y1 = placed.box
    gaps = (x0 - 200.0, 200.0 - x1, y0 - 150.0, 150.0 - y1)
    assert any(gap == pytest.approx(rail) for gap in gaps for rail in rails)
    assert mark_gap(placed.box, placed, 21.0, 1.5) == 21.0


def test_a_theme_sets_one_price_and_keeps_the_rest(tmp_path: Path) -> None:
    """`lettering.placement` takes one key and leaves every other price as shipped."""
    style = Style.from_yaml(_theme(tmp_path, "wrap_cost: 40.0"))
    assert style.lettering.placement == PlacementStyle(wrap_cost=40.0)
    assert Style.default().lettering.placement == PlacementStyle()


@pytest.mark.parametrize(
    ("line", "message"),
    [
        pytest.param("road_cost: -1.0", "-1.0 is not 0 or more", id="a price below nought"),
        pytest.param("water_under_share: 0.0", "0.0 is not more than 0", id="a divisor of nought"),
        pytest.param("leader_rails_px: [16.0]", "a list of 4 values, not 1", id="too few rails"),
        pytest.param("wrap_price: 3.0", "unknown key", id="no such price"),
    ],
)
def test_a_price_the_placer_cannot_use_is_refused(tmp_path: Path, line: str, message: str) -> None:
    """A theme with a price out of range, or one that is not there, does not load."""
    with pytest.raises(ThemeError, match=message):
        Style.from_yaml(_theme(tmp_path, line))
