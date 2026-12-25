"""The map's stages around the lettering: fetch a basemap, paint its plates, compose the map.

Key names: `fetch`, which fills a `Cache` for a `Track` through the providers it
is handed and builds the track's `Basemap` from the cached payloads; `paint`,
which paints a basemap's plates into a directory, or hands back the plates
already there when their manifest carries the current hash; `compose`, which
lays the painted plates, the route and the nib plate into one map;
`FetchError` (from `maps.cache`), raised when a provider cannot answer or the cached features are gone
once the fetch has run.
The stage between `paint` and `compose` is `maps.lettering.pipeline.letter`.

`fetch` takes the style, because the card, the ribbon and the watercourse widths
are fitted to it. `paint` uses the basemap's card and layers as given: a basemap
fetched with one style and painted with another paints the first style's card and
land cover order, in the second style's pigments. `paint` places the basemap's track on the card
for the plates it returns, both as recorded and with each stretch the route runs
more than once pulled onto one line (`Plates.strands`), the line the route is drawn
along.

`compose` draws the route along `Plates.strands` in the style's route ink and
pastes the nib plate over it when the lettering has one; with no nib plate
the map is handed over bare. Unless its `attribution` flag is off it then
writes the basemap's credits at the bottom right (`maps.attribution`).

It does not letter a map, and it reaches no network except through
the providers it is handed. It reads no configuration from the environment and
resolves no path against the working directory: the cache and the plates
directory are always arguments.

Invariants: `fetch` calls a provider only for a payload missing from the cache;
a `ProviderError` from either provider reaches `fetch`'s caller as `FetchError`;
`paint` writes nothing when the plates in its directory carry the hash of the
basemap and the style's base groups, and every plate they name is on disk; the
returned `Plates.route_px` and `Plates.strands` each have one point per point
of `Basemap.track`.
"""

import dataclasses
import logging
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from PIL import Image

from pyntpot.maps.attribution import attribution_text, draw_attribution
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.cache import Cache, FetchError
from pyntpot.maps.compose_steps import painted_map, paste_labels, route
from pyntpot.maps.layers import CACHED_ELEVATION, BasemapInputs, build_basemap
from pyntpot.maps.lettering.pipeline import Lettering
from pyntpot.maps.painter.plates import paint_plates
from pyntpot.maps.plates import Plates
from pyntpot.maps.providers.base import Elevation, Features
from pyntpot.maps.strands import merge_strands, strand_merge_px
from pyntpot.maps.style import Style
from pyntpot.maps.track import Track

log = logging.getLogger(__name__)


def fetch(
    track: Track,
    cache: Cache,
    features: Features,
    elevation: Elevation,
    style: Style,
    points_of_interest: Sequence[Mapping[str, Any]] = (),
) -> Basemap:
    """Fetch whatever the cache lacks for a track and build its basemap.

    Args:
        track: The track to map.
        cache: Where the provider payloads are cached; its margins say how far beyond
            the track's extent they are fetched. The card clips every layer to its own
            box, so ground fetched beyond the card is never painted.
        features: The feature and land cover provider.
        elevation: The elevation provider.
        style: The style; its painter fields fit the card, the ribbon and the
            watercourse widths, and its basemap group says what is drawn.
        points_of_interest: The caller's own points to mark, each with a `name`,
            `lat` and `lng`; one without both coordinates, or off the card, is
            dropped. Not `Annotations.places`, the settlements always lettered.

    Returns:
        The basemap, carrying the track's times, both providers' credits, the
        elevation provider's credit text as its elevation source line and the
        cache key it was built under.

    Raises:
        FetchError: When a provider cannot answer, a budget refusal included,
            raised from the provider's error; or when the features payload is
            missing after the fetch, as when the cache directory was changed
            underneath it.
    """
    key = cache.ensure(track, features, elevation)
    inputs = BasemapInputs(key, track, cache, [dict(point) for point in points_of_interest])
    basemap = build_basemap(inputs, style)
    if basemap is None:
        raise FetchError(f"no cached features for key {key}: {cache.features_path(key)} is missing")
    return dataclasses.replace(
        basemap,
        track_time=track.time,
        credits=(features.credit, elevation.credit),
        sources=tuple(
            elevation.credit.text if line == CACHED_ELEVATION else line for line in basemap.sources
        ),
    )


def paint(basemap: Basemap, style: Style, out_dir: Path) -> Plates:
    """Paint a basemap's plates into a directory, unless the plates there are current.

    The basemap's card and layers, the land cover order among them, are painted as
    given; only the style's pigments, brushes and paper come from `style`.

    Args:
        basemap: The basemap to paint.
        style: The style: its painter fields paint, its base digest goes into
            the hash, and its route ink and route pen width set how near two
            passes of the route have to come to be drawn as one.
        out_dir: Where the plates and their manifest are written; created when
            missing.

    Returns:
        The plates, freshly painted or already current, with the track placed
        on the card as `route_px` and with its retraced stretches merged into
        `strands`.
    """
    plates = _current(out_dir, Cache.base_key(basemap, style))
    if plates is None:
        plates = paint_plates(basemap, style, out_dir)
    else:
        log.info("plates in %s are current, nothing repainted", out_dir)
    card = basemap.card
    route_px = tuple(card.xy(x, y) for x, y in basemap.track)
    strands = tuple(merge_strands(list(route_px), strand_merge_px(style)))
    return dataclasses.replace(plates, route_px=route_px, strands=strands)


def compose(
    plates: Plates,
    lettering: Lettering,
    basemap: Basemap,
    style: Style,
    *,
    attribution: bool = True,
) -> Image.Image:
    """Compose painted, lettered plates into one map.

    The wash is multiplied over the paper, the route is drawn along
    `plates.strands` in the style's route ink (tinting the pen plate when the
    ink is a pen), the nib plate is pasted over both when there is one, and
    the attribution is written last.

    Args:
        plates: The painted plates, with their strands set.
        lettering: The lettering; its nib plate, when set, is pasted over the
            route.
        basemap: The basemap the plates were painted from, whose credits are
            owed on the map.
        style: The style whose route ink draws the route.
        attribution: Whether to write the basemap's credits at the bottom
            right; `False` leaves the map as the plates and lettering made it.

    Returns:
        The map, at the size of the paper plate.
    """
    card = painted_map(plates)
    k = card.width / max(plates.card.display[0], 1)
    route(card, plates, list(plates.strands), style.route_ink, k)
    if lettering.plate_path is None:
        log.info("no nib plate for %s, the map has no lettering", plates.directory)
    else:
        paste_labels(card, lettering.plate_path)
    if attribution:
        draw_attribution(card, attribution_text(basemap.credits), style, k)
    return card


def _current(out_dir: Path, want: str) -> Plates | None:
    """Return the plates in `out_dir` when they carry hash `want` and are all on disk."""
    plates = Cache.load_plates(out_dir)
    return plates if plates is not None and plates.hash == want else None
