"""The shortest program of the atlas paints a whole map."""

import logging

import numpy as np
from PIL import Image

from support.examples import run_example


def test_britain_and_ireland_are_painted(tmp_path, caplog):
    """The map is one file with the paper bare inland, colour along the borders of Ireland, Scotland and Wales, and nothing to warn of."""
    with caplog.at_level(logging.WARNING, "pyntpot"):
        path = run_example("map_of_countries", tmp_path)
    assert not caplog.messages
    assert list(tmp_path.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.size == (1200, 1520)
        pixels = np.asarray(image.convert("RGB"), np.int16)

    def seen(x, y):
        """The usual colour of a few pixels."""
        return np.median(pixels[y - 3 : y + 4, x - 3 : x + 4], axis=(0, 1))

    inland = seen(660, 440)
    assert inland.min() > 190
    ireland, scotland, wales = seen(462, 1040), seen(752, 505), seen(618, 1110)
    assert ireland[0] - ireland[1] > inland[0] - inland[1] + 20
    assert scotland[0] - scotland[2] > inland[0] - inland[2] + 40
    assert wales[2] > wales[0]
