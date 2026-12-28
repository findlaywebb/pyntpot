"""The recorder keeps the sheet as a script's own calls left it, and changes no pixel of the picture.

Each script here is a tiny one written for the test, on a sheet just large enough to be taken for a whole one.
"""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from support.examples import run_script
from support.recorder import record

pytestmark = pytest.mark.picture

_HEAD = """\
from pathlib import Path

import numpy as np

from pyntpot.ink import Canvas, PaperStyle, Sheet, composite, paper_plate, save_image


def main(out_dir: Path) -> Path:
    sheet = Sheet(w=640, h=620, gran_px=4.0, seed=3)
    out_dir.mkdir(parents=True, exist_ok=True)
    style = PaperStyle()
    blank = np.zeros((sheet.h, sheet.w), np.float32)
"""
_TAIL = """\
    path = out_dir / "marks.png"
    save_image(image, path, seed=3)
    return path
"""

_TWO_WASHES = """\
    image = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style)
    for left, colour in ((60, (0.1, 0.3, 0.7)), (340, (0.7, 0.2, 0.1))):
        density = blank.copy()
        density[100:500, left : left + 240] = 0.8
        image = composite([(density, np.array(colour, np.float32))], image, style)
"""


def _script(tmp_path: Path, body: str) -> Path:
    """Write a script of one picture and return it."""
    path = tmp_path / "marks.py"
    path.write_text(_HEAD + body + _TAIL, encoding="utf-8")
    return path


def _pixels(path: Path) -> np.ndarray:
    """Return a picture file's pixels."""
    with Image.open(path) as opened:
        return np.asarray(opened.convert("RGB"), np.int16)


def test_each_painting_call_is_a_stage_and_the_picture_is_the_unrecorded_one(
    tmp_path: Path,
) -> None:
    """The paper and each wash are stages in order, and recording moves no pixel of the picture."""
    script = _script(tmp_path, _TWO_WASHES)
    recorded = record(script, tmp_path / "recorded")
    assert [stage.function for stage in recorded.stages] == [
        "paper_plate",
        "composite",
        "composite",
    ]
    plain = run_script(script, tmp_path / "plain")
    assert np.array_equal(_pixels(recorded.sheet), _pixels(plain))
    last = _pixels(recorded.stages[-1].file)
    assert last.shape[1] == 640
    assert np.abs(last - _pixels(plain)).mean() < 3


@pytest.mark.parametrize(
    ("ground", "laid"), [(1.0, 2), (2.0, 1)], ids=["same-sheet", "another-sheet"]
)
def test_a_stack_gives_a_stage_a_layer_only_where_they_come_to_its_sheet(
    tmp_path: Path, ground: float, laid: int
) -> None:
    """Two layers in one call are two stages on white, and one on an over-bright ground that clips between them."""
    body = f"""\
    first, second = blank.copy(), blank.copy()
    first[60:560, 60:400] = 0.3
    second[60:560, 240:580] = 0.7
    ground = np.full((sheet.h, sheet.w, 3), {ground}, np.float32)
    colour = np.array((0.2, 0.4, 0.6), np.float32)
    image = composite([(first, colour), (second, colour)], ground, style)
"""
    recorded = record(_script(tmp_path, body), tmp_path / "recorded")
    assert [stage.function for stage in recorded.stages] == ["composite"] * laid


def test_a_sheet_painted_in_place_a_patch_at_a_time_gives_stages(tmp_path: Path) -> None:
    """Patches laid into one sheet are seen through it, though no call returns a whole one."""
    body = """\
    image = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style).copy()
    colour = np.array((0.1, 0.2, 0.3), np.float32)
    for top in (20, 220, 420):
        patch = image[top : top + 180, 40:600]
        density = np.full(patch.shape[:2], 0.9, np.float32)
        image[top : top + 180, 40:600] = composite([(density, colour)], patch, style)
"""
    recorded = record(_script(tmp_path, body), tmp_path / "recorded")
    assert [stage.function for stage in recorded.stages] == ["paper_plate"] + ["composite"] * 3


def test_a_chart_gives_its_colour_its_ink_and_its_words(tmp_path: Path) -> None:
    """A bar and a word are stages in the order a chart lays them, and the last is the finished picture."""
    script = tmp_path / "bar.py"
    script.write_text(
        """\
from pathlib import Path

from pyntpot import charts
from pyntpot.ink import save_image


def main(out_dir: Path) -> Path:
    panel = charts.Panel((100, 100, 800, 600), charts.Linear(0, 2), charts.Linear(0, 10))
    parts = [charts.Bars(panel, [0], [8], wide=1), charts.Note(panel, "Ambleside", (1.5, 9))]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "bar.png"
    save_image(charts.paint_chart(charts.Chart((900, 700), parts), seed=3), path, seed=3)
    return path
""",
        encoding="utf-8",
    )
    recorded = record(script, tmp_path / "recorded")
    assert [stage.function for stage in recorded.stages] == [
        "paper_plate",
        "composite",
        "ChartLayers.ink",
        "ChartLayers.words",
    ]
    plain = run_script(script, tmp_path / "plain")
    assert np.array_equal(_pixels(recorded.sheet), _pixels(plain))
    assert np.abs(_pixels(recorded.stages[-1].file) - _pixels(plain)).mean() < 3
