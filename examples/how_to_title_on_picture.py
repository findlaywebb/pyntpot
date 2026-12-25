"""Letter a title on your own picture: a picture file read as an array, a name written and laid over it.

`title_picture` takes a picture as an array, sets a title in the hand along the foot of it,
centred, and returns the lettered picture. The hand writes the title as marks, and `letter_over`
strokes them with the nib and lays them over the picture by their alpha. The picture itself is
not repainted: only the lettering is new. `main` reads a picture file and writes `out/titled.png`.

Run it with a picture, an output directory and a title::

    uv run python examples/how_to_title_on_picture.py picture.png out/ "Rydal Water"

Add `--ink '#fff6e0'` for a picture that is dark where the title goes. It does not choose where
the title goes, or check that the ground under it is quiet: the title sits at `BASELINE` of the
height down the picture, however busy it is there.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from PIL import Image

from pyntpot.ink import save_image
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, letter_over

logger = logging.getLogger(__name__)

SEED = 7
#: How far down the picture the title's baseline sits, and how tall a letter is, as shares of the height.
BASELINE, SIZE = 0.9, 0.12
#: The grain the nib's ink takes, in the picture's pixels: the size of the paper's tooth.
GRAN_PX = 3.0


def title_picture(picture: np.ndarray, title: str, *, ink: str = "label") -> np.ndarray:
    """Return the picture, `(h, w, 3)` in 0 to 1, with `title` written along its foot, centred.

    Args:
        picture: The picture, not written into.
        title: What to write.
        ink: The ink the letters are written in: `"label"`, the nib's own dark ink, or a
            `#rrggbb`. Choose a light one for a dark foot.
    """
    height, width = picture.shape[:2]
    hand = Hand(FaceStyle(), HandStyle())
    setting = Setting(
        title,
        SIZE * height,
        anchor=(width / 2, BASELINE * height),
        align="middle",
        ink=ink,
    )
    marks = hand.write(setting, hand.generator(SEED))
    return letter_over(picture, marks, gran_px=GRAN_PX)


def main(out_dir: Path, picture: Path, title: str, ink: str = "label") -> Path:
    """Write `title` over the picture in the file `picture`, and return the lettered file's path.

    Args:
        out_dir: Where `titled.png` is written; created when missing.
        picture: An image file Pillow reads.
        title: The title to letter.
        ink: The ink, `"label"` or a `#rrggbb`.

    Returns:
        The path of the saved picture, `out_dir / "titled.png"`.
    """
    with Image.open(picture) as image:
        pixels = np.asarray(image.convert("RGB"), np.float32) / 255
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "titled.png"
    save_image(title_picture(pixels, title, ink=ink), path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Letter a title on a picture.")
    parser.add_argument("picture", type=Path, help="the picture to letter")
    parser.add_argument("out_dir", type=Path, help="where titled.png is written")
    parser.add_argument("title", help="the title to write")
    parser.add_argument(
        "--ink", default="label", help="a #rrggbb; the nib's own dark ink if absent"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.picture, args.title, args.ink)
