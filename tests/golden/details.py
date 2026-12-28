"""What the gallery hangs besides its pictures: details at actual size, and the rooms' names in ink.

`write_detail` cuts a picture's detail from its full-size sheet, pixel for pixel, and encodes it at the
first of `QUALITIES` that brings it under its budget. `write_name` letters a family's title with
pyntpot's engraving hand, as ink alone on nothing, and leaves a name that already says the title alone:
the file holds the title it was lettered from.

Both write a file that is over its budget and say so. Neither paints a picture's script or decides what is
hung (`support.hang`), and neither removes a file that is no longer wanted.
"""

import dataclasses
import io
import logging
import zlib
from pathlib import Path

import numpy as np
from golden.make_docs_images import encode
from PIL import Image

from pyntpot.ink import Sheet
from pyntpot.letters import ENGRAVED, Setting, inscribe

from support import REPO_ROOT
from support.hang import Detail
from support.pictures import (
    DETAIL_BYTES,
    GALLERY_DIR,
    LETTERING_BYTES,
    Family,
    lettering_path,
)

logger = logging.getLogger(__name__)

#: The WebP qualities a detail is tried at, the best first.
QUALITIES = (80, 74, 68, 60)

#: The sheet a name is lettered on, wide and high, the size of its letters and where it starts.
_NAME_SHEET = (2400, 220)
_NAME_SIZE = 128
_NAME_AT = (30, 150)
#: The paper left at each side of a name, and the least ink that counts as part of it.
_MARGIN, _INKED = 8, 0.08


def _within(data: bytes, most: int, target: Path) -> bool:
    """Return whether a file is within its budget, saying so when it is not."""
    if len(data) <= most:
        return True
    logger.error("%s: %s bytes, over the %s it may be", target.name, len(data), most)
    return False


def write_detail(sheet: Image.Image, detail: Detail, target: Path) -> bool:
    """Cut a detail from a full-size sheet and write it.

    Args:
        sheet: The picture at the size its script paints it.
        detail: Its spot, and whether it has its wall to itself.
        target: The file.

    Returns:
        Whether it is within `DETAIL_BYTES`, at the lowest quality if at no higher one.
    """
    piece = sheet.crop(detail.box(sheet.size))
    best, *lower = QUALITIES
    quality, data = best, encode(piece, "webp-lossy", best)
    for each in lower:
        if len(data) <= DETAIL_BYTES:
            break
        quality, data = each, encode(piece, "webp-lossy", each)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    logger.info("%s: %s bytes at quality %s", target.name, len(data), quality)
    return _within(data, DETAIL_BYTES, target)


def _lettered(title: str, seed: int) -> bytes:
    """Return a title lettered in ink as a WebP with no ground, as high as its sheet and as wide as it is."""
    wide, high = _NAME_SHEET
    sheet = Sheet(w=wide, h=high, gran_px=4.0, seed=seed)
    ink = dataclasses.replace(ENGRAVED, ink="#000000", strength=1.0, weight=0.004)
    setting = Setting(title, _NAME_SIZE, anchor=_NAME_AT, face="engraver-roman")
    written = inscribe(np.ones((high, wide, 3), np.float32), [setting], sheet, ink, seed=seed + 3)
    cover = 1 - written.mean(axis=2)
    across = np.flatnonzero((cover > _INKED).any(axis=0))
    cover = cover[:, max(across[0] - _MARGIN, 0) : across[-1] + _MARGIN]
    pixels = np.zeros((*cover.shape, 4), np.uint8)
    pixels[..., 3] = (np.clip(cover * 1.05, 0, 1) * 255).astype(np.uint8)
    held = io.BytesIO()
    Image.fromarray(pixels).save(held, "WEBP", quality=80, method=6, xmp=title.encode())
    return held.getvalue()


def write_name(family: Family, root: Path = REPO_ROOT) -> bool:
    """Letter a room's name under `root`, unless the file there already says its title.

    Returns:
        Whether the name is within `LETTERING_BYTES`.
    """
    target = root / GALLERY_DIR.relative_to(REPO_ROOT) / lettering_path(family)
    if target.is_file():
        with Image.open(target) as opened:
            if opened.info.get("xmp") == family.title.encode():
                return _within(target.read_bytes(), LETTERING_BYTES, target)
    data = _lettered(family.title, zlib.crc32(family.name.encode()))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    logger.info("%s: %s bytes", target.name, len(data))
    return _within(data, LETTERING_BYTES, target)
