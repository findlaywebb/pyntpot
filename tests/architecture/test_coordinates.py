"""Coordinate allowlist gate: every synthetic latitude/longitude pair lies in one fixture's box.

`BOXES` holds one box per fixture directory, each the track's box rounded outward to 0.01
degree. A latitude and a longitude close together must both lie in the same fixture's box.
The preview fixture is made up, and its box, on the Exmoor coast, is open only to the files
that make, paint and check it (`PREVIEW_FILES`, ADR 0103): a pair there in any other file fails. The fixture budget test lives here too: each fixture directory stays
within its size in bytes (ADR 0032).
"""

import re

import pytest

from ._text_scan import scanned_text_files
from support import REPO_ROOT
from support.paths import (
    AMBLESIDE_KEY,
    FIXTURES,
    OXFORD_KEY,
    PREVIEW_KEY,
    SKYE_KEY,
    Y_FENNI_KEY,
    YR_WYDDFA_KEY,
)

#: South, west, north, east degrees of each fixture's box, by directory name.
BOXES = {
    "yr-wyddfa": (53.06, -4.13, 53.11, -4.02),
    "oxford": (51.74, -1.26, 51.76, -1.24),
    "y-fenni": (51.81, -3.03, 51.83, -3.01),
    "ambleside": (54.43, -3.02, 54.45, -2.96),
    "skye": (57.06, -6.78, 57.69, -5.74),
    # The synthetic preview fixture (ADR 0072): wide enough for its fetch box, not only its track.
    "preview": (51.19, -3.88, 51.26, -3.80),
}

#: The only files, by path or directory prefix, that may hold a pair in the preview's box: its
#: own, and the specs, which are left as they were written when a recorded place had this box.
PREVIEW_FILES = (
    "specs/",
    "examples/theme_preview.py",
    "tests/fixtures/make_preview.py",
    "tests/fixtures/preview",
    "tests/fixtures/test_make_preview.py",
    "tests/fixtures/test_preview_card.py",
    "tests/golden/test_theme_preview.py",
)

#: Each fixture's cache key, which names its payload files.
KEYS = {
    "yr-wyddfa": YR_WYDDFA_KEY,
    "oxford": OXFORD_KEY,
    "y-fenni": Y_FENNI_KEY,
    "ambleside": AMBLESIDE_KEY,
    "skye": SKYE_KEY,
    "preview": PREVIEW_KEY,
}

#: Budgets in bytes on disk: 6 MB for a fixture directory, more for the entries below (ADR 0032).
BUDGET_BYTES = 6_000_000
BUDGETS = {
    # Land cover on the Lake District fells is dense: 6.57 MB trimmed, unsimplified.
    "ambleside": 7_000_000,
    "yr-wyddfa": 8_000_000,
    # Skye is simplified and dropped but still over 12 MB; the maintainer ruled not to stop it
    # for a slight overrun (2026-10-25).
    "skye": 13_000_000,
    # Synthetic: three small payloads and a track (ADR 0072).
    "preview": 600_000,
}


def _fixture_files(name: str) -> list[str]:
    """Return the repo-relative paths of a fixture's three payloads, if recorded, and its README."""
    base = f"tests/fixtures/{name}"
    payloads = (
        [f"{base}/{kind}-{KEYS[name]}.json" for kind in ("overpass", "landcover", "elevation")]
        if name in KEYS
        else []
    )
    return [*payloads, f"{base}/README.md"]


# Provider payloads span degrees because they carry full geometry of every way touching the
# box; each README documents its boxes, whose margins lie outside the box by design. This
# file holds the boxes themselves, so it is exempt too.
_EXEMPT = frozenset(
    {
        "tests/golden/ambleside/plates.json",
        "tests/architecture/test_coordinates.py",
        *(path for name in BOXES for path in _fixture_files(name)),
    }
)

_NUMBER = re.compile(r"(?<![\d.])-?\d{1,2}\.\d{2,}")
_WINDOW = 120


def _in_one_box(lat: float, lon: float, rel: str) -> bool:
    """Return whether one box open to the file `rel` holds both the latitude and the longitude."""
    return any(
        s <= lat <= n and w <= lon <= e
        for name, (s, w, n, e) in BOXES.items()
        if name != "preview" or rel.startswith(PREVIEW_FILES)
    )


def _out_of_box(text: str, rel: str = "") -> list[tuple[float, float]]:
    """Return every nearby (lat, lon) pair in the text of file `rel` that no single box open to it holds.

    A latitude is any decimal in 49..61 and a longitude any decimal in -8.5..2, with at
    least two decimal places. Magnitudes under 0.1 are arithmetic offsets, not longitudes. Each latitude is paired with every longitude within the
    window, in either order, so separate lists and arithmetic are both caught.
    """
    found = [(m.start(), float(m.group())) for m in _NUMBER.finditer(text)]
    lats = [(i, v) for i, v in found if 49.0 <= v <= 61.0]
    lons = [(i, v) for i, v in found if -8.5 <= v <= 2.0 and abs(v) >= 0.1]
    return [
        (lat, lon)
        for li, lat in lats
        for oi, lon in lons
        if abs(li - oi) <= _WINDOW and not _in_one_box(lat, lon, rel)
    ]


def test_coordinates_stay_inside_one_fixture_box() -> None:
    """Every British-looking coordinate pair in the scanned tree lies inside one fixture's box."""
    found = [
        f"{rel}: {pairs}"
        for path, text in scanned_text_files()
        if (rel := str(path.relative_to(REPO_ROOT))) not in _EXEMPT
        and (pairs := _out_of_box(text, rel))
    ]
    assert not found, f"coordinates outside any one fixture box: {found}"


def test_a_pair_split_across_two_boxes_is_caught() -> None:
    """A latitude from one fixture's box beside a longitude from another's is out of box."""
    assert _out_of_box("lat 54.44 lon -2.98") == []
    assert _out_of_box("lat 54.44 lon -6.28") == [(54.44, -6.28)]


def test_the_previews_box_is_open_to_its_own_files_only() -> None:
    """A pair in the preview's box passes in the preview's generator and fails anywhere else."""
    pair = "lat 51.22 lon -3.84"
    assert _out_of_box(pair, "tests/fixtures/preview_payloads.py") == []
    assert _out_of_box(pair, "tests/unit/maps/test_layers.py") == [(51.22, -3.84)]


@pytest.mark.parametrize("name", list(BOXES), ids=list(BOXES))
def test_a_fixture_directory_is_within_its_budget(name: str) -> None:
    """A fixture directory's files sum to within its budget in bytes."""
    files = [path for path in (FIXTURES / name).iterdir() if path.is_file()]
    size = sum(path.stat().st_size for path in files)
    budget = BUDGETS.get(name, BUDGET_BYTES)
    assert size <= budget, f"{name}: {size} bytes over the {budget} budget"
