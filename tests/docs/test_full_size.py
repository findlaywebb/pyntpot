"""The painted folder: its tiles are the sheet, it is painted again when what made it moves, and no more.

The pictures are tiny ones written into a temporary repository, and are not in the gallery.
"""

import shutil
from pathlib import Path

import numpy as np
import pytest
from golden.make_pictures import add_picture
from PIL import Image

from support.full_size import Sources, cut_tiles, inputs_hash, paint_missing
from support.painted import TILE_PX, FullSize, read_full_size
from support.pictures import Family, families, picture_path

_SCRIPT = """\
from pathlib import Path

import numpy as np
from mark_kit import dot

from pyntpot.ink import Canvas, PaperStyle, Sheet, composite, paper_plate, save_image


def main(out_dir: Path) -> Path:
    sheet = Sheet(w=640, h=620, gran_px=4.0, seed=3)
    image = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), PaperStyle())
    for x in (200, 440):
        layer = (dot(sheet, x), np.array((0.1, 0.3, 0.7), np.float32))
        image = composite([layer], image, PaperStyle())
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "mark.png"
    save_image(image, path, seed=3)
    return path
"""
_KIT = """\
import numpy as np


def dot(sheet, x):
    down, across = np.mgrid[0 : sheet.h, 0 : sheet.w]
    return (np.hypot(across - x, down - 300) < 90).astype(np.float32) * 0.6
"""
_ENTRY = """
[[picture]]
script = "{script}"
title = "{title}"
alt = "Two blue dots"
how = "Two washes."
data = "Drawn from nothing."
reads = ["dots.txt"]
width = 600
"""


def _write(folder: Path, name: str, text: str) -> Path:
    """Write a file of the temporary repository and return it."""
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def sources(tmp_path: Path) -> Sources:
    """Return a tiny repository: two pictures with a kit and a data file, committed."""
    made = Sources(root=tmp_path / "repo", scripts=tmp_path / "repo/examples/pictures")
    _write(made.root, "uv.lock", "locked\n")
    _write(made.root, "src/pyntpot/engine.py", "STRENGTH = 1\n")
    _write(made.scripts, "mark_kit.py", _KIT)
    _write(made.scripts, "data/dots.txt", "2\n")
    entries = ""
    for script in ("one_mark", "other_mark"):
        _write(made.scripts, f"{script}.py", _SCRIPT)
        entries += _ENTRY.format(script=script, title=script)
    _write(made.scripts, "marks.toml", f'title = "Marks"\nplace = 1\nintro = "Dots."\n{entries}')
    family = _family(made)
    for picture in family.pictures:
        assert add_picture(family, picture, made.root, made.scripts)
    return made


def _family(sources: Sources) -> Family:
    """Return the tiny repository's one family."""
    (family,) = families(sources.scripts)
    return family


def _read(sources: Sources, into: Path, number: int) -> FullSize | None:
    """Return what is painted of one of the two pictures, as a page would ask."""
    family = _family(sources)
    picture = family.pictures[number]
    committed = (sources.root / "docs/pictures" / picture_path(family, picture)).read_bytes()
    return read_full_size(into / picture.name, committed)


def test_tiles_laid_together_are_the_sheet(tmp_path: Path) -> None:
    """Each tile is where its name says, the last of a row and of a column are what is left."""
    down, across = np.mgrid[0:700, 0:1100]
    pixels = np.stack([across * 255 // 1100, down * 255 // 700, (across + down) % 256], axis=2)
    sheet = Image.fromarray(pixels.astype(np.uint8))
    cut_tiles(sheet, tmp_path)
    painted = FullSize(sheet.size, ())
    laid = Image.new("RGB", sheet.size)
    for path in painted.tiles:
        column, row = map(int, Path(path).stem.split("-"))
        with Image.open(tmp_path / path) as tile:
            laid.paste(tile, (column * TILE_PX, row * TILE_PX))
    assert len(painted.tiles) == len(list((tmp_path / "tiles").iterdir())) == 6
    assert np.abs(np.asarray(laid, np.int16) - pixels).mean() < 4


@pytest.mark.parametrize(
    "changed",
    [
        "examples/pictures/one_mark.py",
        "examples/pictures/mark_kit.py",
        "examples/pictures/data/dots.txt",
        "src/pyntpot/engine.py",
        "uv.lock",
    ],
    ids=["script", "kit", "data", "package", "lock"],
)
def test_the_inputs_hash_moves_with_what_the_sheet_is_painted_from(
    sources: Sources, changed: str
) -> None:
    """A change to the script, a kit it reaches, a data file it reads, the package or the lock moves it."""
    script = sources.scripts / "one_mark.py"
    before = inputs_hash(script, ["dots.txt"], sources.root)
    with (sources.root / changed).open("a", encoding="utf-8") as file:
        file.write("#\n")
    assert inputs_hash(script, ["dots.txt"], sources.root) != before


def test_a_failure_leaves_the_others_painted_and_a_title_paints_nothing(
    sources: Sources, tmp_path: Path
) -> None:
    """One picture raises and the other is painted and told; a folder of no picture goes; a new title is no work."""
    into, told = tmp_path / "painted", tmp_path / "told"
    gone = _write(into, "gone-mark/stamp.json", "{}").parent
    _write(into, ".other-mark.new/tiles/0-0.webp", "half")
    _write(sources.scripts, "one_mark.py", "def main(out_dir):\n    raise ValueError('no')\n")
    held = families(sources.scripts)
    assert paint_missing(held, into, tell=told, sources=sources) == ["one-mark"]
    assert sorted(path.name for path in into.iterdir()) == ["other-mark"]
    assert not gone.exists()
    assert told.read_text() == "painted=true\n"
    painted = _read(sources, into, 1)
    assert painted is not None
    assert (painted.size, painted.stages) == ((640, 620), ())

    shutil.copy(sources.scripts / "other_mark.py", sources.scripts / "one_mark.py")
    assert paint_missing(held, into, sources=sources) == []
    toml = sources.scripts / "marks.toml"
    toml.write_text(toml.read_text().replace('title = "one_mark"', 'title = "A new title"'))
    stamps = {path: path.stat().st_mtime_ns for path in into.rglob("stamp.json")}
    told.write_text("")
    assert paint_missing(families(sources.scripts), into, tell=told, sources=sources) == []
    assert {path: path.stat().st_mtime_ns for path in into.rglob("stamp.json")} == stamps
    assert told.read_text() == ""


@pytest.mark.parametrize(
    "script",
    ["def main(out_dir):\n    raise ValueError('no')\n", _SCRIPT.replace("(200, 440)", "(200,)")],
    ids=["raises", "not-the-committed-picture"],
)
def test_a_stale_picture_that_fails_keeps_its_old_tiles(
    sources: Sources, tmp_path: Path, script: str
) -> None:
    """A paint that raises, or is not the committed picture, leaves the folder as it was, stamp and all."""
    into = tmp_path / "painted"
    held = families(sources.scripts)
    assert paint_missing(held, into, ["one_mark"], sources=sources) == []
    before = {path: path.read_bytes() for path in into.rglob("*") if path.is_file()}
    _write(sources.scripts, "one_mark.py", script)
    assert paint_missing(held, into, ["one_mark"], sources=sources) == ["one-mark"]
    assert {path: path.read_bytes() for path in into.rglob("*") if path.is_file()} == before
    assert _read(sources, into, 0) is not None
