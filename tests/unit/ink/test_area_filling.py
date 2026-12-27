"""Tests for the strokes a hand fills an area with."""

import numpy as np
import pytest

from pyntpot.ink import edge_distance, fill_paths
from pyntpot.ink.field_distances import line_distances

from support.wet_plates import block, spot


def _bare(area: np.ndarray, paths: list[np.ndarray], width: float) -> float:
    """The share of an area's middle that no stroke of a width passes over."""
    near = np.full(area.shape, np.inf)
    for path in paths:
        near = np.minimum(near, np.abs(line_distances(path, w=area.shape[1], h=area.shape[0]).off))
    deep = edge_distance(area) > width
    return float((near > width / 2)[deep].mean())


@pytest.mark.parametrize("angle", [0.0, 0.6, -1.2])
def test_the_strokes_follow_the_direction(angle):
    """Every stroke runs along the angle given, there and back."""
    ways = []
    for path in fill_paths(block(), width_px=30, angle=angle, seed=1):
        run = path[-1] - path[0]
        ways.append(run @ [np.cos(angle), np.sin(angle)] / np.hypot(*run))
    assert np.abs(ways).min() > 0.98
    assert min(ways) < 0 < max(ways)


def test_the_strokes_keep_to_the_area():
    """A path stays inside, and runs to within a brush's width of the edge."""
    area = spot(110)
    paths = fill_paths(area, width_px=24, angle=0.3)
    far = edge_distance(area)
    points = np.concatenate(paths)
    held = far[points[:, 1].astype(int), points[:, 0].astype(int)]
    assert held.min() > -2
    assert np.ptp(points[:, 0]) > 220 - 2 * 24


@pytest.mark.parametrize("width", [16, 40])
def test_a_stroke_wavers_by_a_share_of_the_brush(width):
    """No stroke is ruled: each strays from straight by some hundredths of the brush's width."""
    paths = fill_paths(block(), width_px=width, seed=2)
    strays = [np.ptp(path[:, 1]) / width for path in paths]
    assert 0.03 < np.median(strays) < 0.14


def test_less_overlap_leaves_more_paper():
    """A brush's width along each path covers the area but for slivers, more as rows part."""
    bare = [
        np.mean(
            [
                _bare(block(), fill_paths(block(), width_px=26, overlap=o, seed=s), 26)
                for s in range(4)
            ]
        )
        for o in (0.0, 0.1, 0.35)
    ]
    assert bare == sorted(bare, reverse=True)
    assert 0 < bare[1] < 0.1
    assert bare[2] < 0.01


def test_a_hole_is_painted_round():
    """A stroke lifts at a gap wider than half the brush and starts again beyond it."""
    area = block()
    area[:, 120:180] = 0
    paths = fill_paths(area, width_px=24)
    assert all(path[:, 0].max() < 122 or path[:, 0].min() > 178 for path in paths)


def test_a_small_place_is_touched_once():
    """A place smaller than the brush gets one short stroke, and no place gets none."""
    (path,) = fill_paths(spot(5), width_px=40)
    assert np.hypot(*(path.mean(0) - 150)) < 8
    assert fill_paths(spot(5) * 0, width_px=40) == []


def _far(area: np.ndarray, paths: list[np.ndarray]) -> float:
    """How far the pixel of an area that lies furthest from every path is from it."""
    h, w = area.shape
    near = [np.abs(line_distances(path, w=w, h=h).off) for path in paths]
    return float(np.minimum.reduce(near)[area > 0].max())


@pytest.mark.parametrize("seed", range(6))
def test_a_disc_smaller_than_the_brush_is_dabbed_alone_or_beside_another(seed):
    """It never gets no stroke, nor one of no length, and the dab is inside it."""
    small = spot(4, at=(220, 150))
    for area in (small, np.maximum(small, spot(60, at=(100, 150)))):
        paths = fill_paths(area, width_px=24, seed=seed)
        assert min(np.hypot(*np.ptp(path, axis=0)) for path in paths) > 1
        dabs = [path for path in paths if np.abs(path.mean(0) - [220, 150]).max() < 4]
        assert len(dabs) == 1
        assert _far(small, dabs) < 6


def test_a_dot_beside_a_block_is_touched_itself():
    """A piece within a brush's width of a stroke, but not under one, has a stroke of its own."""
    for y in range(60, 84):
        area = np.zeros((200, 300))
        area[40:160, 20:120] = area[y : y + 3, 124:127] = 1
        middles = [path.mean(axis=0) for path in fill_paths(area, width_px=24)]
        assert min(np.hypot(*(middle - [125.5, y + 1.5])) for middle in middles) < 3


def test_a_bar_between_two_rows_is_stroked():
    """One narrower than the rows are apart, on the side of a block, is painted at whatever height it stands."""
    for top in range(60, 95):
        area = np.zeros((200, 300))
        area[40:160, 20:120] = area[top : top + 14, 120:260] = 1
        paths = fill_paths(area, width_px=24)
        assert _far(area, paths) < 24
        assert all(area[tuple(path.astype(int).T[::-1])].all() for path in paths[-1:])


def test_a_plain_area_gets_its_rows_and_no_more():
    """A stroke is added only where one is missed: a block and a disc have as many as they have rows."""
    assert len(fill_paths(block(), width_px=24)) == 12
    assert len(fill_paths(spot(110), width_px=24, angle=0.6)) == 12


def test_a_slanting_and_branching_place_is_gone_over_until_nothing_is_missed():
    """A brush wide for a comb of thin teeth reaches the end of every one."""
    area = np.zeros((300, 300))
    area[20:280, 20:60] = 1
    for top in range(20, 270, 40):
        for x in range(60, 280):
            area[top + (x - 60) // 12 : top + (x - 60) // 12 + 5, x] = 1
    assert _far(area, fill_paths(area, width_px=30)) < 30


def test_a_proofs_strokes_are_the_prints():
    """At a third of the scale there are the same strokes, a third as large."""
    print_, proof = (
        fill_paths(np.ones((n, n)), width_px=60, scale=n / 600, seed=2) for n in (600, 200)
    )
    assert len(print_) == len(proof)
    for large, small in zip(print_, proof, strict=True):
        assert np.abs(large[0] / 3 - small[0]).max() < 3


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"width_px": 0}, "width_px and scale are over 0"),
        ({"scale": -1}, "width_px and scale are over 0"),
        ({"overlap": 1.0}, "overlap is 0 to under 1"),
        ({"angle": float("nan")}, "angle is finite"),
    ],
    ids=["width", "scale", "overlap", "angle"],
)
def test_what_means_nothing_is_refused(change: dict[str, float], match: str):
    """A width, an overlap or an angle that means nothing is refused by name."""
    asked = {"width_px": 20.0, "scale": 1.0, "overlap": 0.2, "angle": 0.0, **change}
    width, scale, overlap, angle = (asked[key] for key in ("width_px", "scale", "overlap", "angle"))
    with pytest.raises(ValueError, match=match):
        fill_paths(block(), width_px=width, scale=scale, overlap=overlap, angle=angle)


def test_a_line_is_not_an_area():
    """A cover of one dimension is refused."""
    with pytest.raises(ValueError, match="an area has 2"):
        fill_paths(np.ones(9), width_px=3)
