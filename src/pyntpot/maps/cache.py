"""The cache: provider payloads and painted plates on disk, keyed by what made them.

Key types: `Cache`, a directory the caller names, holding the feature, land cover and
elevation payloads for a track's bounding box under one key, and the plates painted from
them. Two more keys say when a painted thing is still current: `Cache.base_key`, the
hash the base plates' manifest carries (the basemap's canonical text and the style's base
digest), and `Cache.lettering_key`, the key of the nib plate (the marks the nib
strokes, the base hash and the style's lettering digest). `Cache.load_plates` reads a
plates directory back. `FetchError` is raised when a provider cannot answer; it is
defined here because `ensure` is where the providers are called, and
`maps.pipeline.fetch` raises it too.

The key is the first 16 hex characters of the `sha256` of the canonical JSON of the
bounding box (rounded to six decimal places), the margin and both provider ids, and the
land cover margin when it is not `LANDCOVER_MARGIN_M` (left out at its default, so the
default key is unchanged). It never comes from a caller's own id, so two tracks over
the same ground with the same providers share their payloads, and changing a provider
or either margin fetches afresh. `FetchMargins`, held by the `Cache`, holds the two margins; each is at least 0 and at most `MAX_MARGIN_M`,
and the land cover margin is at least the feature margin, else `ValueError` when it
is made.
The directory is always an explicit argument; nothing is resolved against the working
directory. Payload file names are `overpass-<key>.json`, `landcover-<key>.json` and
`elevation-<key>.json`, the names the basemap is built from. The first two hold a
`FeaturePayload` as its `to_json` writes it, whichever provider it came from, and the
third an `ElevationGrid` as its `to_json` writes it.

The nib plate's key is derived from the marks themselves, every float rounded to
three decimals, with no list of fields: a field added to a mark, or a pin, leader or span
line moved, changes the key without this module being told. It is not a golden; only
`base_key` is frozen, because the manifest carries it.

`Cache` does not read back, validate or expire payloads, does not lock the directory against
a second process, and fetches only through the providers it is handed. `load_plates` reads
a manifest and checks its plates are on disk; it does not compare hashes.

Invariants: `ensure` fetches features, then land cover, then elevation, and writes each
payload to its path as soon as its call returns, before the next call, so a failure
part-way leaves every earlier payload on disk; it calls a provider only for a payload
whose file is missing, unless forced; a `ProviderError` from a provider leaves `ensure`
as `FetchError`, the provider's error as its cause.
"""

import hashlib
import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, fields
from pathlib import Path

from pyntpot.letters.setting import Mark
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.plates import Manifest, Plates
from pyntpot.maps.providers.base import Elevation, Features, ProviderError
from pyntpot.maps.style import Style
from pyntpot.maps.track import Track

log = logging.getLogger(__name__)

#: Ground kept around the track's extent for the features and the elevation grid.
MARGIN_M = 1500.0

#: Ground kept around the track's extent for the land cover. Wider than `MARGIN_M`,
#: because the painted ground is grown by a ribbon radius before it is drawn.
LANDCOVER_MARGIN_M = 2600.0

#: The widest margin, in metres, either fetch margin may take.
MAX_MARGIN_M = 20_000.0

#: Samples per side of the elevation grid.
ELEVATION_SAMPLES = 80

#: Hex characters of the digest kept as the key.
KEY_LENGTH = 16

#: Decimal places the bounding box is rounded to before hashing.
BOX_PLACES = 6

#: Decimal places a mark's coordinates are rounded to before the lettering key hashes them.
MARK_PLACES = 3

#: The subdirectory holding painted plates, one directory per key.
PLATES_SUBDIR = "plates"


class FetchError(RuntimeError):
    """Raised when a track's payloads cannot be fetched or its basemap built.

    `Cache.ensure`, and `fetch` through it, raise it when a provider could not answer,
    with the provider's error as the cause; `fetch` also raises it when the cached
    features were missing once the fetch had run.
    """


@dataclass(frozen=True)
class FetchMargins:
    """How far beyond a track's extent the payloads are fetched.

    The card clips every layer to its own box, so ground fetched beyond the card is
    never painted; a recording sizes these so the card box lies inside the fetched box.

    Attributes:
        features_m: Metres kept around the track's extent for the features and the
            elevation grid.
        landcover_m: Metres kept around the track's extent for the land cover; at
            least `features_m`.

    Raises:
        ValueError: When made with a margin outside 0 to `MAX_MARGIN_M`, or a land
            cover margin under the feature margin; the message names the value.
    """

    features_m: float = MARGIN_M
    landcover_m: float = LANDCOVER_MARGIN_M

    def __post_init__(self) -> None:
        """Check both margins, and keep each as a float so that equal margins make one key."""
        for value in (self.features_m, self.landcover_m):
            if not 0.0 <= value <= MAX_MARGIN_M:
                raise ValueError(f"margin {value} m is outside 0 to {MAX_MARGIN_M:g} m")
        if self.landcover_m < self.features_m:
            raise ValueError(
                f"land cover margin {self.landcover_m} m is under the margin {self.features_m} m"
            )
        object.__setattr__(self, "features_m", float(self.features_m))
        object.__setattr__(self, "landcover_m", float(self.landcover_m))


#: The margins a fetch uses unless told otherwise.
DEFAULT_MARGINS = FetchMargins()


@dataclass(frozen=True)
class Cache:
    """Provider payloads and painted plates under one explicit directory.

    Attributes:
        directory: Where the payloads live; created by `ensure` when missing.
        margins: How far beyond a track's extent each payload is fetched. The cache is
            configured for the ground it fetches, so `key` and `ensure` read it here.
    """

    directory: Path
    margins: FetchMargins = DEFAULT_MARGINS

    def key(
        self,
        track: Track,
        features: Features,
        elevation: Elevation,
    ) -> str:
        """Return the key for a track's box, the cache's margins and both providers.

        Args:
            track: The route whose extent is fetched.
            features: The feature and land cover provider.
            elevation: The elevation provider.

        Returns:
            The first 16 hex characters of the `sha256` of the canonical JSON.
        """
        box = track.bounding_box(self.margins.features_m)
        inputs: dict[str, object] = {
            "box": [round(value, BOX_PLACES) for value in box],
            "margin_m": self.margins.features_m,
            "features": features.id,
            "elevation": elevation.id,
        }
        if self.margins.landcover_m != LANDCOVER_MARGIN_M:
            inputs["landcover_margin_m"] = self.margins.landcover_m
        canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()[:KEY_LENGTH]

    def features_path(self, key: str) -> Path:
        """Return where the feature payload for a key is cached."""
        return self.directory / f"overpass-{key}.json"

    def landcover_path(self, key: str) -> Path:
        """Return where the land cover payload for a key is cached."""
        return self.directory / f"landcover-{key}.json"

    def elevation_path(self, key: str) -> Path:
        """Return where the elevation grid for a key is cached."""
        return self.directory / f"elevation-{key}.json"

    def plates_dir(self, key: str) -> Path:
        """Return where the painted plates for a key are cached; nothing is created."""
        return self.directory / PLATES_SUBDIR / key

    @staticmethod
    def load_plates(directory: Path) -> Plates | None:
        """Return the plates painted into a directory, or `None` when there are none.

        A manifest that cannot be read, or that names a plate no longer on disk,
        reads as no plates.

        Args:
            directory: A plates directory, as `plates_dir` names one.

        Returns:
            The plates, whatever hash they carry, or `None`.
        """
        path = directory / "plates.json"
        if not path.exists():
            return None
        try:
            manifest = Manifest.from_json(path.read_text())
        except (OSError, ValueError, KeyError, TypeError):
            return None
        plates = Plates(directory, manifest)
        if not all(plate.exists() for plate in plates.paths.values()):
            return None
        return plates

    @staticmethod
    def base_key(basemap: Basemap, style: Style) -> str:
        """Return the hash the base plates' manifest carries.

        Args:
            basemap: The basemap whose canonical text, the card frame and the
                layers, is hashed.
            style: The style whose base digest is appended.

        Returns:
            Sixteen hex characters of the canonical text's `sha256`, a hyphen and
            the style's base digest.
        """
        text = basemap.canonical().encode()
        return hashlib.sha256(text).hexdigest()[:KEY_LENGTH] + "-" + style.base_digest()

    @staticmethod
    def lettering_key(marks: Sequence[Mark], base_hash: str, style: Style) -> str:
        """Return the key a nib plate is cached under.

        Args:
            marks: The marks the nib strokes, furniture included.
            base_hash: The hash of the base plates the nib plate is drawn against.
            style: The style whose lettering digest is hashed in.

        Returns:
            The first 16 hex characters of the `sha256` of the canonical JSON of the
            base hash, the lettering digest and every mark's fields.
        """
        canonical = json.dumps(
            {
                "base": base_hash,
                "lettering": style.lettering_digest(),
                "marks": [
                    {field.name: _rounded(getattr(mark, field.name)) for field in fields(mark)}
                    for mark in marks
                ],
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode()).hexdigest()[:KEY_LENGTH]

    def ensure(
        self,
        track: Track,
        features: Features,
        elevation: Elevation,
        *,
        force: bool = False,
    ) -> str:
        """Fetch whatever payload is missing for a track and return its key.

        Fetches in a fixed order: features over `margins.features_m`, then land cover over
        `margins.landcover_m`, then an `ELEVATION_SAMPLES` square elevation grid over
        `margins.features_m`. Each payload is written to its path as soon as its call returns,
        before the next call is made.

        Args:
            track: The route whose extent is fetched.
            features: The feature and land cover provider.
            elevation: The elevation provider.
            force: Fetch every payload again even when its file exists.

        Returns:
            The key the payloads are cached under.

            FetchError: When a provider cannot answer, a budget refusal included,
                raised from the provider's error. The payloads written before the
                failure stay on disk.
        """
        key = self.key(track, features, elevation)
        margins = self.margins
        box = track.bounding_box(margins.features_m)
        self.directory.mkdir(parents=True, exist_ok=True)
        try:
            path = self.features_path(key)
            if force or not path.exists():
                _write(path, features.features(box).to_json())
            path = self.landcover_path(key)
            if force or not path.exists():
                _write(path, features.landcover(track.bounding_box(margins.landcover_m)).to_json())
            path = self.elevation_path(key)
            if force or not path.exists():
                _write(path, elevation.grid(box, ELEVATION_SAMPLES).to_json())
        except ProviderError as exc:
            raise FetchError(f"a provider could not answer: {exc}") from exc
        return key


def _write(path: Path, text: str) -> None:
    """Write one payload and log its size."""
    path.write_text(text, encoding="utf-8")
    log.info("cached %s, %d bytes", path.name, path.stat().st_size)


def _rounded(value: object) -> object:
    """Return a value with every float in it rounded to `MARK_PLACES` places."""
    if isinstance(value, float):
        return round(value, MARK_PLACES)
    if isinstance(value, (list, tuple)):
        return [_rounded(item) for item in value]
    return value
