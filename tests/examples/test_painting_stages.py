"""The painting stages script adds one layer to a small picture at a time, in one image."""

from itertools import pairwise

import numpy as np
from PIL import Image

from support.examples import load_example, run_example


def test_the_figure_is_one_image(tmp_path) -> None:
    """The script writes one RGB PNG as wide as it is asked for and nothing else."""
    path = run_example("painting_stages", tmp_path, size=360)
    assert list(tmp_path.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.mode == "RGB"
        assert image.width == 360


def test_each_stage_adds_a_layer_you_can_see() -> None:
    """There is a cell for each named stage, and each differs from the one before over at least 1% of its pixels."""
    script = load_example("painting_stages", "example_painting_stages")
    cells = script["_cells"](170, 98, 0.5)
    assert len(cells) == len(script["STAGES"])
    for stage, (before, after) in zip(script["STAGES"][1:], pairwise(cells), strict=True):
        assert (np.abs(after - before).max(axis=2) > 0.1).mean() > 0.01, stage
