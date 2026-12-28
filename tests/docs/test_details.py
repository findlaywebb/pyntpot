"""A detail is a box of the full-size sheet under its budget, and a room's name is lettered when it has to be."""

import os
from pathlib import Path

import numpy as np
import pytest
from golden.details import write_detail, write_name
from golden.make_pictures import main
from PIL import Image

from support.hang import Detail, details
from support.pictures import DETAIL_BYTES, LETTERING_BYTES, Family, families, lettering_path


def _family(title: str) -> Family:
    """Return a family of no pictures under a title."""
    return Family(name="marks", title=title, place=1, intro="Dots.")


@pytest.mark.parametrize(
    ("spot", "alone", "size"),
    [((0.5, 0.5), True, (1800, 760)), ((1.0, 1.0), False, (1080, 900))],
    ids=["middle-alone", "corner-in-company"],
)
def test_a_detail_is_its_box_of_the_sheet_pixel_for_pixel(
    tmp_path: Path, spot: tuple[float, float], alone: bool, size: tuple[int, int]
) -> None:
    """The file is as large as the box and shows what the sheet has there, not scaled."""
    down, across = np.mgrid[0:1600, 0:2400]
    sheet = Image.fromarray(
        np.stack([across // 10, down // 7, across % 64 * 4], 2).astype(np.uint8)
    )
    detail = Detail(spot, alone)
    assert write_detail(sheet, detail, tmp_path / "details/one.webp")
    with Image.open(tmp_path / "details/one.webp") as opened:
        got = np.asarray(opened.convert("RGB"), np.int16)
    want = np.asarray(sheet.crop(detail.box(sheet.size)), np.int16)
    assert got.shape == (size[1], size[0], 3)
    assert np.abs(got - want).mean() < 6


def test_a_detail_that_no_quality_brings_under_budget_is_written_and_said_to_be_over(
    tmp_path: Path,
) -> None:
    """A sheet of noise is too heavy at the lowest quality: the file is there, and the answer is no."""
    noise = np.random.default_rng(1).integers(0, 255, (900, 1900, 3), np.uint8)
    target = tmp_path / "noise.webp"
    assert not write_detail(Image.fromarray(noise), Detail((0.5, 0.5), True), target)
    assert target.stat().st_size > DETAIL_BYTES


def test_a_rooms_name_is_lettered_once_and_again_when_its_title_changes(tmp_path: Path) -> None:
    """A name is ink on nothing within its budget; the same title leaves the file alone and another does not."""
    family = _family("Natural history")
    assert write_name(family, tmp_path)
    path = tmp_path / "docs/pictures" / lettering_path(family)
    assert path.stat().st_size <= LETTERING_BYTES
    with Image.open(path) as opened:
        assert opened.mode == "RGBA"
        assert opened.getchannel("A").getextrema() == (0, 255)
        wide = opened.width
    os.utime(path, (0, 0))
    assert write_name(family, tmp_path)
    assert path.stat().st_mtime == 0
    assert write_name(_family("Ink"), tmp_path)
    with Image.open(path) as opened:
        assert opened.width < wide


def test_a_run_for_details_paints_no_picture(tmp_path: Path) -> None:
    """With a picture that has no spot, `--details` paints nothing and writes the rooms' names alone."""
    out = tmp_path / "out"
    family = families()[0]
    unspotted = next(each for each in family.pictures if each.script not in details(family))
    assert main(["--details", "--out", str(out), unspotted.script]) == 0
    written = {path.relative_to(out).parts[:3] for path in out.rglob("*") if path.is_file()}
    assert written == {("docs", "pictures", "lettering")}
