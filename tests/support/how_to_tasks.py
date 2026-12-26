"""Shared support for the how-to script tests: fixtures copied into a tmp cache, offline providers and small cards.

Key names: `offline_features` and `offline_elevation`, the shipped providers with no budget, so a
request would raise before it was sent; `small_style`, the default look on a card 450 pixels wide;
`copy_fixture`, a fixture's cache copied where a test may paint into it; `run_script`, a script's
`main` called on a cache; `painted_card` and `plate_arrays`, what a style paints over a cache;
`painted_ambleside`, the Ambleside cache painted once; `lettered_names`, the labels it letters.

It does not assert, and it sends no request.
"""

import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from pyntpot.maps import (
    Annotations,
    Cache,
    OpenTopoData,
    OverpassFeatures,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)

from support.examples import load_example
from support.paths import AMBLESIDE_KEY, FIXTURES

AMBLESIDE = FIXTURES / "ambleside"
PREVIEW = FIXTURES / "preview"
Y_FENNI = FIXTURES / "y-fenni"
YR_WYDDFA = FIXTURES / "yr-wyddfa"
#: How the providers name the caller; never sent, since no request is made.
CONTACT = "pyntpot-tests@example.invalid"


def offline_features() -> OverpassFeatures:
    """The shipped feature provider with no budget, at an address nothing listens on."""
    return OverpassFeatures(CONTACT, ("http://127.0.0.1:9/api/interpreter",), budget=0)


def offline_elevation() -> OpenTopoData:
    """The shipped elevation provider with no budget, at an address nothing listens on."""
    return OpenTopoData(CONTACT, "http://127.0.0.1:9", budget=0)


def small_style(style: Style | None = None) -> Style:
    """A style on a card 450 pixels wide, painted at that size; the default look when none is given."""
    style = style or Style.default()
    return style.model_copy(update={"card": replace(style.card, display_px=450, supersample=1)})


def copy_fixture(tmp_path: Path, fixture: Path) -> Path:
    """A copy of a fixture's cache that a test may paint into."""
    target = tmp_path / fixture.name
    shutil.copytree(fixture, target)
    return target


def run_script(stem: str, out: Path, cache_dir: Path | None = None, **options: Any) -> Any:
    """Call a script's `main` on a cache with the budgetless providers and the small card.

    The cache is `cache_dir`, or the `cache` option when a script takes a `Cache` itself, in
    which case the track is named too.
    """
    options.setdefault("style", small_style())
    if cache_dir is not None:
        options["cache_dir"] = cache_dir
        options.setdefault("track", cache_dir / "track.gpx")
    return load_example(stem, f"example_{stem}")["main"](
        out, features=offline_features(), elevation=offline_elevation(), **options
    )


def pixels(path: Path) -> np.ndarray:
    """A PNG's pixels as an RGB array of integers wide enough to subtract."""
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), np.int16)


def differs(first: np.ndarray, second: np.ndarray, by: int = 3) -> bool:
    """Whether two pixel arrays of one size differ by `by` levels or more anywhere."""
    return bool(np.abs(first.astype(int) - second.astype(int)).max() >= by)


def painted_ambleside(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Style]:
    """Copy the Ambleside payloads into a new cache and paint the small default card's plates there once."""
    cache_dir = tmp_path_factory.mktemp("ambleside") / "cache"
    shutil.copytree(AMBLESIDE, cache_dir)
    style, cache = small_style(), Cache(cache_dir)
    basemap = fetch(
        Track.from_gpx(cache_dir / "track.gpx"),
        cache,
        offline_features(),
        offline_elevation(),
        style,
    )
    assert basemap.key == AMBLESIDE_KEY
    paint(basemap, style, cache.plates_dir(basemap.key))
    return cache_dir, style


def lettered_names(
    painted: tuple[Path, Style], annotations: Annotations | None
) -> list[tuple[str, str]]:
    """The name and kind of each label the Ambleside map letters for `annotations`."""
    cache_dir, style = painted
    cache = Cache(cache_dir)
    basemap = fetch(
        Track.from_gpx(cache_dir / "track.gpx"),
        cache,
        offline_features(),
        offline_elevation(),
        style,
    )
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    return [
        (label.name, label.kind) for label in letter(plates, basemap, annotations, style).labels
    ]


def painted_card(cache_dir: Path, style: Style) -> np.ndarray:
    """The card painted and lettered over a cache with `style`, as an integer pixel array."""
    cache = Cache(cache_dir)
    basemap = fetch(
        Track.from_gpx(cache_dir / "track.gpx"),
        cache,
        offline_features(),
        offline_elevation(),
        style,
    )
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    card = compose(plates, letter(plates, basemap, None, style), basemap, style)
    return np.asarray(card, np.int16)


def plate_arrays(cache_dir: Path, style: Style) -> dict[str, Any]:
    """The paper, wash, pen and nib plates of a painted fixture as arrays, and where each name sits."""
    cache = Cache(cache_dir)
    basemap = fetch(
        Track.from_gpx(cache_dir / "track.gpx"),
        cache,
        offline_features(),
        offline_elevation(),
        style,
    )
    plates = paint(basemap, style, cache.plates_dir(basemap.key))
    lettering = letter(plates, basemap, None, style)
    assert lettering.plate_path is not None

    def read(path: Path) -> np.ndarray:
        """A plate as an integer array."""
        with Image.open(path) as image:
            return np.asarray(image.convert("RGBA"), np.int16)

    return {
        "paper": read(plates.paths["paper"]),
        "wash": read(plates.paths["wash"]),
        "pen": read(plates.paths["pen"]),
        "nib": read(lettering.plate_path),
        "places": [(label.name, label.px, label.py) for label in lettering.labels],
    }
