"""Letters as a coverage mask: filled, varied whole, and where the pen would write them."""

from pathlib import Path

import numpy as np
import pytest
from fontTools.ttLib import TTFont

from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import wash
from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Setting
from pyntpot.letters.style import FaceStyle, HandStyle

W, H = 240, 200
SIZE = 150.0


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default hand, which writes centrelines, opened once."""
    return Hand(FaceStyle(), HandStyle())


def cover(hand: Hand, text: str, seed: int = 1, **kwargs: object) -> np.ndarray:
    """A text filled on a small plate, from the seed's own generator."""
    where: dict[str, object] = {"anchor": (60.0, 160.0)} | kwargs
    setting = Setting(text, SIZE, **where)  # ty: ignore[invalid-argument-type]
    return hand.cover(setting, hand.generator(seed), w=W, h=H)


def patches(mask: np.ndarray) -> list[np.ndarray]:
    """The joined patches of a mask, largest first, each as its pixels' rows and columns."""
    left = {(int(y), int(x)) for y, x in np.argwhere(mask)}
    found = []
    while left:
        edge = [left.pop()]
        patch = list(edge)
        while edge:
            y, x = edge.pop()
            beside = {(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)} & left
            left -= beside
            edge += beside
            patch += beside
        found.append(np.array(patch))
    return sorted(found, key=len, reverse=True)


def test_the_face_filled_is_the_one_the_style_names(hand: Hand, tmp_path: Path) -> None:
    """A face whose O is drawn as an l fills an l, not the vendored face's O."""
    with TTFont(hand.font.path) as face:
        for table in face["cmap"].tables:
            table.cmap[ord("O")] = table.cmap[ord("l")]
        face.save(tmp_path / "altered.ttf")
    altered = Hand(FaceStyle(label_face=str(tmp_path / "altered.ttf")), HandStyle())
    wide, narrow = (np.ptp(np.nonzero(cover(who, "O"))[1]) for who in (hand, altered))
    assert narrow < wide / 2


def test_a_letter_is_filled_and_its_counter_is_open(hand: Hand) -> None:
    """An O is one ring of paint with one hole in it, and it is a coverage in 0 to 1."""
    got = cover(hand, "O")
    assert (got.min(), got.max()) == (0.0, 1.0)
    assert len(patches(got > 0.5)) == 1
    outside, counter = patches(got <= 0.5)
    assert len(outside) > len(counter) > 1000


def test_the_letters_stand_the_right_way_up(hand: Hand) -> None:
    """An L stands on its baseline with its foot at the bottom right, below and beside its stem."""
    rows, columns = np.nonzero(cover(hand, "L") > 0.5)
    assert rows.max() == pytest.approx(160, abs=6)
    assert columns.min() == pytest.approx(66, abs=12)
    foot = columns[rows > rows.max() - 8]
    stem = columns[rows < rows.min() + 40]
    assert np.ptp(foot) > 2.5 * np.ptp(stem)
    assert foot.max() > stem.max() + 20


def test_either_trace_fills_the_same_letters(hand: Hand) -> None:
    """A hand that writes centrelines and one that writes outlines fill one and the same mask."""
    outline = Hand(FaceStyle(), HandStyle(), "outline")
    assert np.array_equal(cover(hand, "Ag"), cover(outline, "Ag"))


def test_a_letter_is_varied_whole(hand: Hand) -> None:
    """Over twenty hands an O's hole keeps its place in the ring, though the letter itself moves."""
    apart, places = [], []
    for seed in range(20):
        ring = np.argwhere(cover(hand, "O", seed) > 0.5)
        middle = (ring.min(axis=0) + ring.max(axis=0)) / 2
        counter = patches(cover(hand, "O", seed) <= 0.5)[1]
        apart.append((counter.min(axis=0) + counter.max(axis=0)) / 2 - middle)
        places.append(middle)
    assert np.ptp(np.array(apart), axis=0).max() < 0.02 * SIZE
    assert np.ptp(np.array(places), axis=0).max() > 2.0


def test_a_filled_title_and_its_pen_line_agree(hand: Hand) -> None:
    """From generators in one state the pen's strokes run inside the letters `cover` filled."""
    setting = Setting("Eskdale", 60.0, anchor=(12.0, 120.0))
    filled = hand.cover(setting, hand.generator(3), w=W, h=H)
    points = np.concatenate([mark.pts for mark in hand.write(setting, hand.generator(3))])
    x, y = points.astype(int).T
    assert (filled[y, x] > 0.5).mean() > 0.85


def test_letters_run_along_a_path(hand: Hand) -> None:
    """Along a line going down the page the letters are filled down it, each on its side."""
    setting = Setting("ill", 60.0, path=((120.0, 10.0), (120.0, 190.0)))
    rows, columns = np.nonzero(hand.cover(setting, hand.generator(1), w=W, h=H) > 0.5)
    assert rows.max() - rows.min() > 30
    assert columns.min() > 110
    assert columns.max() - columns.min() > 30


def test_a_letter_off_the_plate_is_cut(hand: Hand) -> None:
    """A letter that runs off an edge is cut there and does not come back at the other."""
    got = cover(hand, "O", anchor=(200.0, 160.0))
    assert got[:, -1].any()
    assert not got[:, :150].any()


def test_nothing_to_write_is_a_bare_mask(hand: Hand) -> None:
    """Spaces have no ink, so their cover is 0 everywhere."""
    assert not cover(hand, "  ").any()


def test_a_cover_can_be_washed(hand: Hand) -> None:
    """The mask is what `wash` takes: the letter comes out painted and its counter bare."""
    got = cover(hand, "O")
    dens = wash(got, Sheet(w=W, h=H, gran_px=5.0), body=0.6, pool=0.3)
    y, x = patches(got <= 0.5)[1].mean(axis=0).astype(int)
    assert dens[y, x] == 0.0
    assert dens[got > 0.99].mean() > 0.4
