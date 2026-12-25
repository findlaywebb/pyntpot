"""The social preview: a full-width crop of the Ambleside map with the wordmark lettered on it.

GitHub shows a repository's social preview at 1280 by 640 pixels, and wants it under 1 MB.
This script paints that sheet. It paints the Ambleside map at the sheet's width
(`place_card.py`, in its showcase theme, with the curated landmarks), crops the sheet's
height from it, lays a soft, ragged patch of the cream paper over the crop where the map is
quietest, and letters "pyntpot" there with the hand, along a plain line of its own, laid
over the sheet by `letter_over`. The map is painted by `place_card.py`'s own `main`, so the
preview is never a copy that can drift from it.

It takes the keywords a fixture script takes, `track`, `cache_dir`, `features` and
`elevation`, and the `theme` and `place` that `place_card.py` takes, and writes
`social-preview.png` into the directory it is given. The docs image pipeline encodes that as
the JPEG the repository settings take. Every seed is fixed. It paints the Ambleside map
only, and fetches nothing the cache already holds.

Public names it uses: from `pyntpot.ink`, `Sheet`, `Canvas`, `PaperStyle`, `paper_plate`
and `save_image`; from `pyntpot.letters`, `FaceStyle`, `HandStyle`, `Hand`, `Setting`,
`Mark`, `NibStyle`, `NibGroups` and `letter_over`. It introduces none.

Run it with a track, a cache directory, an output directory and a contact::

    uv run python examples/social_preview.py route.gpx cache/ out/ you@example.org --place ambleside --theme examples/themes/ambleside-hero.yaml
"""

import argparse
import logging
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from place_card import main as paint_place

from pyntpot.ink import Canvas, PaperStyle, Sheet, paper_plate, save_image
from pyntpot.letters import (
    FaceStyle,
    Hand,
    HandStyle,
    Mark,
    NibGroups,
    NibStyle,
    Setting,
    letter_over,
)
from pyntpot.maps import OpenTopoData, OverpassFeatures

logger = logging.getLogger(__name__)

#: The sheet's default width, in pixels, at which GitHub shows it; its height is half its
#: width. Every size below is in pixels at this width, and scales with the sheet.
DESIGN_W = 1280
#: The size of the paper's granulation noise.
GRAN_PX = 5.0
#: The seed of the paper, the patch, the hand and the dither the file is written with.
SEED = 11
#: How many rows down the painted map the crop starts, as a fraction of the rows it leaves out.
CROP_AT = 0.1
#: The wordmark's type size and the width the hand sets it across, in multiples of the size.
NAME_PX, NAME_WIDTH = 188.0, 2.75
#: Where the wordmark's centre sits on the sheet, as fractions of the width and height.
NAME_AT = (0.76, 0.26)
#: The patch of paper behind the wordmark: its half width and half height, how far its
#: edge is blurred, and how opaque it is at its middle.
PATCH_HALF, PATCH_BLUR = (340.0, 120.0), 6.0
PATCH_OPACITY = 0.74
#: The width of the pen the wordmark is lettered with.
PEN_PX = 1.5


def _patch_mask(w: int, h: int) -> np.ndarray:
    """Return the patch's opacity over the sheet: a ragged ellipse of paper, soft at its edge."""
    unit = w / DESIGN_W
    half_w, half_h = PATCH_HALF[0] * unit, PATCH_HALF[1] * unit
    rng = np.random.default_rng(SEED)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = NAME_AT[0] * w, NAME_AT[1] * h
    angle = np.arctan2((yy - cy) / half_h, (xx - cx) / half_w)
    wobble = np.zeros_like(angle)
    for k in range(2, 9):
        wobble += rng.normal(0, 0.05 / k**0.6) * np.cos(k * angle + rng.uniform(0, 6.28))
    radius = np.hypot((xx - cx) / half_w, (yy - cy) / half_h)
    inside = np.clip((1.0 + wobble - radius) / 0.22, 0, 1)
    blur = ImageFilter.GaussianBlur(PATCH_BLUR * unit)
    soft = Image.fromarray((inside * 255).astype(np.uint8)).filter(blur)
    return np.asarray(soft, np.float32)[..., None] / 255 * PATCH_OPACITY


def _wordmark(w: int, h: int) -> list[Mark]:
    """Write "pyntpot" with the hand along a gently rising line and return its marks."""
    hand = Hand(FaceStyle(), HandStyle())
    name_px = NAME_PX * w / DESIGN_W
    span = NAME_WIDTH * name_px
    x = np.linspace(NAME_AT[0] * w - 0.5 * span, NAME_AT[0] * w + 0.5 * span, 40)
    y = NAME_AT[1] * h + 0.3 * name_px - 0.05 * h * (x - x[0]) / span
    line = np.column_stack([x, y])
    return hand.write(Setting("pyntpot", name_px, path=line), hand.generator(SEED))


def _sheet(route_map: Image.Image, w: int) -> np.ndarray:
    """Return the sheet, `w` wide: the map's crop, the paper patch and the lettered wordmark, as floats."""
    h, unit = w // 2, w / DESIGN_W
    fitted = route_map.convert("RGB").resize(
        (w, round(route_map.height * w / route_map.width)), Image.Resampling.LANCZOS
    )
    top = round((fitted.height - h) * CROP_AT)
    crop = np.asarray(fitted.crop((0, top, w, top + h)), np.float32) / 255
    grain = Sheet(w=w, h=h, gran_px=GRAN_PX * unit, seed=SEED)
    paper = paper_plate(grain, Canvas.pixels(w=w, h=h), PaperStyle())
    mask = _patch_mask(w, h)
    nib = NibGroups(nib=NibStyle(label_pen_width_px=PEN_PX * unit))
    return letter_over(
        crop * (1 - mask) + paper * mask, _wordmark(w, h), nib, gran_px=GRAN_PX * unit
    )


def main(  # noqa: PLR0913 (the script contract fixes these keywords)
    out_dir: Path,
    *,
    track: Path,
    cache_dir: Path,
    features: OverpassFeatures,
    elevation: OpenTopoData,
    theme: str | Path | None = None,
    place: str | None = None,
    size: int = DESIGN_W,
) -> Path:
    """Paint the preview: a crop of the Ambleside map with the wordmark on it, and return its path.

    Args:
        out_dir: Where `social-preview.png` is written; created when missing.
        track: The GPX file of the Ambleside route.
        cache_dir: The fetch cache: provider payloads, and the plates painted from them.
        features: The map feature and land cover provider.
        elevation: The elevation provider.
        theme: A theme name or a .yaml file read from the working directory, for the
            map, as `place_card.py` takes it.
        place: The place's fixture name, for the map's curated landmarks, as `place_card.py` takes it.
        size: The sheet's width in pixels; its height is half that, and the patch and the
            wordmark keep their proportions.

    Returns:
        The path of the saved preview, `out_dir / "social-preview.png"`.
    """
    with tempfile.TemporaryDirectory() as tmp:
        map_path = paint_place(
            Path(tmp),
            track=track,
            cache_dir=cache_dir,
            features=features,
            elevation=elevation,
            theme=theme,
            place=place,
            size=size,
        )
        with Image.open(map_path) as route_map:
            sheet = _sheet(route_map, size)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "social-preview.png"
    save_image(sheet, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint the social preview.")
    parser.add_argument("track", type=Path, help="the GPX file of the Ambleside route")
    parser.add_argument("cache_dir", type=Path, help="the fetch cache directory")
    parser.add_argument("out_dir", type=Path, help="where social-preview.png is written")
    parser.add_argument(
        "contact", help="how the public servers' operators can reach you, such as an email"
    )
    parser.add_argument(
        "--theme", help="a theme name or a .yaml file; the default style when absent"
    )
    parser.add_argument("--place", help="the name of the place's fixture")
    parser.add_argument("--size", type=int, default=DESIGN_W, help="the sheet's width in pixels")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(
        args.out_dir,
        track=args.track,
        cache_dir=args.cache_dir,
        features=OverpassFeatures(args.contact),
        elevation=OpenTopoData(args.contact),
        theme=args.theme,
        place=args.place,
        size=args.size,
    )
