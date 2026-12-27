"""The heights of mountains and the lengths of rivers, to scale, after the comparative plates of the 1820s to the 1850s.

Mountains rise from a sea along the foot, the farthest palest, each drawn at its own height by the scale on the
left. Rivers hang from a sea along the top, each as long as the scale on the right says, their bends taken out. The highest
mountains stand under the shortest rivers, so the two slopes answer one another across the sky. The British hills, at
the same scale as Everest, are the two rows along the front.

The heights and lengths are in `data/history/heights.json`; `data-by-hand.toml` says where they are from. The shapes
of the mountains and the bends of the rivers are made up. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/heights_and_lengths.py out/`; it writes `out/heights-and-lengths.png`.
"""

import json
from pathlib import Path
from typing import Any

from data_by_hand_kit import Folds, Plate
from height_table import BRITISH, WORLD
from height_words import labels, letter, room_for
from history_kit import dry_plate, plate_mark
from mountain_kit import Peak, stand
from mountain_lines import draw_mountains
from mountain_paint import paint_mountains
from mountain_view import View
from painting_kit import paint_from_command
from river_paint import River, draw_rivers, paint_rivers

from pyntpot.ink import engraved_border

SIZE, HIGH = 3600, 2780
SEED = 1829
DATA = Path(__file__).parent / "data" / "history" / "heights.json"
BLACK = "#2a231d"
#: The frame, and between its sides the page the mountains stand on: left, top, right and foot.
FRAME = (120.0, 146.0, 3480.0, 2550.0)
PAGE = (223.0, 600.0, 3377.0, 2426.0)
#: Where the rivers' mouths are.
SHORE = 240.0
#: How many pixels a metre of height is, and a kilometre of river.
METRE, KILOMETRE = 0.2023, 0.272


type Table = dict[str, list[dict[str, Any]]]


def mountains(table: Table) -> list[Peak]:
    """Every mountain in the file, in its place."""
    rows = [*table["world mountains"], *table["british mountains"]]
    out = []
    for n, row in enumerate(rows):
        place = (WORLD | BRITISH)[row["name"]]
        tall = row["height_m"]
        out.append(
            Peak(
                name=row["name"],
                x=place.x,
                high=tall * METRE,
                broad=place.broad,
                kind=place.kind,
                rank=place.rank,
                snow=place.snow / tall,
                cut=place.cut,
                turned=place.turned,
                seed=SEED + n,
            )
        )
    return out


def rivers(table: Table) -> list[River]:
    """Every river in the file, the shortest at the left."""
    british = sorted(table["british rivers"], key=lambda row: row["length_km"])
    world = sorted(table["world rivers"], key=lambda row: row["length_km"])
    out = [
        River(row["name"], 268 + 56.5 * n, row["length_km"], row["length_km"] * KILOMETRE, n)
        for n, row in enumerate(british)
    ]
    out += [
        River(row["name"], 1338 + 108.0 * n, row["length_km"], row["length_km"] * KILOMETRE, 40 + n)
        for n, row in enumerate(world)
    ]
    return out


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    table = json.loads(DATA.read_text())
    peaks, streams = mountains(table), rivers(table)
    k = size / SIZE
    plate = dry_plate(SIZE, HIGH, scale=k, seed=SEED, tint="#f1e9d6")
    plate = plate_mark(plate, (46, 50, 3554, 2728), seed=SEED)
    seen = stand(peaks, PAGE, max(2.0, 0.8 / k))
    room = room_for(labels(peaks, PAGE[3], METRE), plate)
    view = View.of(plate, peaks, seen, PAGE, room)
    plate = paint_mountains(plate, view, room)
    plate = paint_rivers(plate, streams, FRAME, (SHORE, PAGE[3]))
    plate = draw_mountains(plate, view, peaks)
    plate = draw_rivers(plate, streams, FRAME, (SHORE, PAGE[3]), room)
    plate = _framed(plate)
    plate = letter(plate, peaks, streams, FRAME, (SHORE, PAGE[3], METRE, KILOMETRE))
    plate = plate.age(seed=SEED, folds=Folds(across=(0.5,), wear=0.55), toned=0.85)
    return plate.write(out_dir / "heights-and-lengths.png")


def _framed(plate: Plate) -> Plate:
    """The plate with its engraved border."""
    k = plate.sheet.scale
    left, top, right, foot = (k * side for side in FRAME)
    border = engraved_border(
        (left, top, right, foot), plate.sheet, heavy_px=9, fine_px=2, gap_px=6.5, seed=2
    )
    return plate.cover(border * 0.96, BLACK)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
