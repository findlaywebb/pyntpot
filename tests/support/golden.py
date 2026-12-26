"""Paint the test place's fixture, and measure how far two images differ.

The one place golden tooling reaches the painter: `paint_test_place` fetches and paints, and
`finish_card` letters and composes. `make_golden.py` runs both through `paint_fixture`, and
`test_parity.py` runs `finish_card` over the golden run's shared paint
(`support.default_paint`), so they paint the same way. It is also the one measurement every golden comparison shares: `decode`
reads an image as the gate does (RGB, or RGBA when it has alpha), `channel_delta`
is each pixel's largest absolute channel difference, and `differing_fraction` is
the share of pixels past a channel bound. The golden diff tooling
(`golden/diff_measure.py`) measures with the same two functions, so its numbers
are the gate's.

The bounds the parity gate holds (ADR 0030) live here, `MAX_CHANNEL_DELTA` and
`MAX_DIFFERING_FRACTION`, for the gates and the tooling to share. It does not
compare against goldens or decide pass and fail; callers apply the bounds.
"""

import io
import shutil
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

from pyntpot import Basemap, Plates, Style, Track, compose, fetch, letter, paint
from pyntpot.maps.cache import Cache

from support.paths import FIXTURE_DIR
from support.providers import FixtureElevation, FixtureFeatures

#: A pixel differs when its largest channel difference exceeds this (ADR 0030).
MAX_CHANNEL_DELTA = 2

#: The tolerance gate passes an image when at most this share of its pixels differ (ADR 0030).
MAX_DIFFERING_FRACTION = 0.005

#: The painted plates, in painting order; the last is lettered by the compose step.
PLATES: tuple[str, ...] = ("paper.webp", "wash.webp", "pen.webp", "labels-centreline.webp")

#: Every compared image output: the plates and the composed card.
OUTPUTS: tuple[str, ...] = (*PLATES, "map.png")


class PaintedPlace(NamedTuple):
    """The test place fetched and painted in the default style, before any name is lettered."""

    basemap: Basemap
    plates: Plates
    style: Style
    track: Track


def paint_fixture(work: Path) -> tuple[dict[str, Path], list[str]]:
    """Paint the fixture into `work` and finish its card there, as `finish_card` returns it.

    Raises:
        RuntimeError: When a plate was not freshly written in `work`.
    """
    return finish_card(paint_test_place(work), work)


def paint_test_place(work: Path) -> PaintedPlace:
    """Copy the fixture into `work`, then fetch and paint it there in the default style.

    The fetch runs over the copied payloads with the fixture providers, so no
    provider is called. The plates go to the cache's plates directory in `work`.

    Raises:
        RuntimeError: When a plate was not freshly written in `work`.
    """
    shutil.copytree(FIXTURE_DIR, work, dirs_exist_ok=True)
    sentinel = work / "copied.marker"
    sentinel.write_text("")
    copied_ns = sentinel.stat().st_mtime_ns

    style = Style.default()
    track = Track.from_gpx(work / "track.gpx")
    cache = Cache(work)
    features, elevation = FixtureFeatures(), FixtureElevation()

    basemap = fetch(track, cache, features, elevation, style)
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    _require_fresh([plates.directory / name for name in PLATES[:3]], copied_ns)
    return PaintedPlace(basemap, plates, style, track)


def finish_card(painted: PaintedPlace, work: Path) -> tuple[dict[str, Path], list[str]]:
    """Letter the painted plates and compose them, and save the card as `map.png` in `work`.

    The card is lettered with no annotations, its nib plate written beside the plates, and
    composed without an attribution.

    Returns:
        Each name in `OUTPUTS`, plus `plates.json` (the manifest), mapped to its path;
        and the names of the labels placed on the card, in placement order.
    """
    basemap, plates, style, _track = painted
    lettering = letter(plates, basemap, None, style)
    card = compose(plates, lettering, basemap, style, attribution=False)
    card.save(work / "map.png")

    paths = {name: plates.directory / name for name in PLATES}
    paths["map.png"] = work / "map.png"
    paths["plates.json"] = plates.directory / "plates.json"
    return paths, [label.name for label in lettering.labels]


def _require_fresh(paths: list[Path], since_ns: int) -> None:
    """Raise unless every path was written after `since_ns`, not copied from the fixture."""
    stale = [path.name for path in paths if path.stat().st_mtime_ns <= since_ns]
    if stale:
        raise RuntimeError(f"not repainted: {stale}")


def decode(data: bytes) -> np.ndarray:
    """Decode an encoded image to an `(height, width, bands)` array, keeping alpha when it has any."""
    with Image.open(io.BytesIO(data)) as img:
        return np.asarray(img.convert("RGBA" if "A" in img.getbands() else "RGB"))


def channel_delta(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    """Return each pixel's largest absolute channel difference, as an `(height, width)` uint8 array.

    The two arrays must share one shape, as `decode` returns them.
    """
    wide = np.abs(before.astype(np.int16) - after.astype(np.int16))
    return wide.max(axis=-1).astype(np.uint8)


def differing_fraction(got: Path, want: Path, channel_bound: int) -> float:
    """Return the fraction of pixels whose largest channel difference exceeds `channel_bound`.

    Two images of different shapes or band counts differ everywhere: the result is 1.0.
    """
    a, b = decode(got.read_bytes()), decode(want.read_bytes())
    if a.shape != b.shape:
        return 1.0
    return float((channel_delta(a, b) > channel_bound).mean())
