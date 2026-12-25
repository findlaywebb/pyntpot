"""Use the plates on disk in another tool: each plate as a PNG layer, and the stack that makes the map.

A painted map leaves its plates in `cache/plates/<key>/`: `paper.webp`, `wash.webp`, `pen.webp`
and, when the map has names, a nib plate `labels-centreline.webp` or `labels-outline.webp`, with
the manifest `plates.json`. `export_layers` converts each to a PNG that any image editor opens,
and writes `card.png`, the paper multiplied by the wash, which is the map before its route and
names go on. It reads only Pillow and `json`: nothing of pyntpot is needed to read a plate.

Run it with a plates directory and an output directory::

    uv run python examples/how_to_plates_elsewhere.py cache/plates/f0a137ce97afcb43 out/

It does not paint, and it does not draw the route: the route's colour and width are the style's,
applied when the map is composed, so the pen plate is only its alpha. The plates directory is
the one `paint` wrote; run `pyntpot map` first.
"""

import argparse
import json
import logging
from pathlib import Path

from PIL import Image, ImageChops

log = logging.getLogger(__name__)


def export_layers(plates_dir: Path, out_dir: Path) -> list[Path]:
    """Write each plate of `plates_dir` as a PNG in `out_dir`, with the card they make, and return the paths.

    Args:
        plates_dir: A plates directory, `plates.json` and the plates it names.
        out_dir: Where the PNGs are written; created when missing.

    Returns:
        The paths written: `paper.png`, `wash.png`, `pen.png` when the map has a route pen,
        `labels.png` when it has names, and `card.png`.
    """
    manifest = json.loads((plates_dir / "plates.json").read_text())
    log.info("%d by %d pixels, %.1f m a pixel", *manifest["display"], manifest["mpp_display"])
    out_dir.mkdir(parents=True, exist_ok=True)
    plates = {name: plates_dir / file for name, file in manifest["files"].items()}
    nib = sorted(plates_dir.glob("labels-*.webp"))
    if nib:
        plates["labels"] = nib[0]
    written = []
    for name, source in plates.items():
        path = out_dir / f"{name}.png"
        with Image.open(source) as plate:
            plate.save(path)
        written.append(path)
    with Image.open(plates["paper"]) as paper, Image.open(plates["wash"]) as wash:
        card = out_dir / "card.png"
        wash_rgb = wash.convert("RGB")
        if wash_rgb.size != paper.size:
            wash_rgb = wash_rgb.resize(paper.size, Image.Resampling.LANCZOS)
        ImageChops.multiply(paper.convert("RGB"), wash_rgb).save(card)
    written.append(card)
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export a map's plates as PNG layers.")
    parser.add_argument("plates_dir", type=Path, help="a plates directory, cache/plates/<key>")
    parser.add_argument("out_dir", type=Path, help="where the PNG layers are written")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    export_layers(args.plates_dir, args.out_dir)
