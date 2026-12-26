"""Golden parity: the painter reproduces the test place's committed plates and card."""

import json
import shutil
from pathlib import Path

import pytest

from support import REPO_ROOT
from support.default_paint import DefaultPaint
from support.golden import (
    MAX_CHANNEL_DELTA,
    MAX_DIFFERING_FRACTION,
    OUTPUTS,
    differing_fraction,
    finish_card,
)
from support.paths import GOLDEN_DIR

pytestmark = pytest.mark.golden


@pytest.fixture(scope="module")
def painted(
    default_paint: DefaultPaint, tmp_path_factory: pytest.TempPathFactory
) -> dict[str, Path]:
    """Letter and compose a copy of the shared default paint, returning each output's path.

    The outputs are also copied into a `fresh` tree at the goldens' repository path, which
    CI's failure step diffs against the committed goldens (`diff_images.py`).
    """
    work = tmp_path_factory.mktemp("test-place")
    paths, _placed = finish_card(default_paint.painted_in(work), work)
    fresh = tmp_path_factory.mktemp("fresh") / GOLDEN_DIR.relative_to(REPO_ROOT)
    fresh.mkdir(parents=True)
    for name in OUTPUTS:
        shutil.copyfile(paths[name], fresh / name)
    return paths


def _compare(name: str, got: Path, want: Path, tolerant: bool) -> None:
    """Assert one output matches its golden, exactly or within the pixel bound."""
    if not tolerant:
        assert got.read_bytes() == want.read_bytes(), f"{name} differs byte for byte"
        return
    fraction = differing_fraction(got, want, MAX_CHANNEL_DELTA)
    assert fraction <= MAX_DIFFERING_FRACTION, f"{name}: {fraction:.4%} of pixels differ"


def test_the_manifest_hash_matches_the_golden(painted: dict[str, Path], golden_dir: Path) -> None:
    """The layers and style hash to the value the golden manifest holds."""
    want = json.loads((golden_dir / "plates.json").read_text())["hash"]
    got = json.loads(painted["plates.json"].read_text())["hash"]
    assert got == want


@pytest.mark.parametrize("name", OUTPUTS, ids=OUTPUTS)
def test_each_output_matches_the_golden(
    painted: dict[str, Path], golden_dir: Path, golden_tolerance: bool, name: str
) -> None:
    """Each plate and the composed card match the golden, exactly or within tolerance."""
    _compare(name, painted[name], golden_dir / name, golden_tolerance)
