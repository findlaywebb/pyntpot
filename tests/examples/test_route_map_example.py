"""The route map script paints the Ambleside fixture from a full cache, with providers that cannot reach a network."""

from pathlib import Path

import pytest
from PIL import Image

from pyntpot.maps import Cache, OpenTopoData, OverpassFeatures, Track

from support.default_paint import DefaultPaint
from support.examples import run_example
from support.paths import KEY

#: How the providers name the caller; never sent, since no request is made.
CONTACT = "pyntpot-tests@example.invalid"


@pytest.mark.golden
def test_the_route_map_is_made_from_the_cache_alone(
    default_paint: DefaultPaint, tmp_path: Path
) -> None:
    """From a cache holding the payloads and the plates, the script writes the map without a provider call.

    The docs image test of `tutorials/route-map.webp` runs the script where nothing is painted yet.
    """
    cache = default_paint.cache_in(tmp_path / "cache")
    features = OverpassFeatures(CONTACT, ("http://127.0.0.1:9/api/interpreter",), budget=0)
    elevation = OpenTopoData(CONTACT, "http://127.0.0.1:9", budget=0)
    track = cache / "track.gpx"
    assert Cache(cache).key(Track.from_gpx(track), features, elevation) == KEY
    for payload in (f"overpass-{KEY}.json", f"landcover-{KEY}.json", f"elevation-{KEY}.json"):
        assert (cache / payload).is_file(), f"the fixture lacks {payload}"

    written = run_example(
        "route_map",
        tmp_path / "out",
        track=track,
        cache_dir=cache,
        features=features,
        elevation=elevation,
    )

    assert written == tmp_path / "out" / "map.png"
    with Image.open(written) as card:
        assert card.mode == "RGB"
    for prefix in ("overpass", "landcover", "elevation"):
        assert len(list(cache.glob(f"{prefix}-*.json"))) == 1, (
            f"the cache gained a {prefix} payload"
        )
