"""The fixture key and the fixture, golden, smoke-plate and paper-plate paths, the only source of each.

Imports only `pathlib`, never the package, so `conftest.py` can read it in sessions
that must not load `pyntpot`, such as the architecture tests.
"""

from pathlib import Path

_TESTS = Path(__file__).resolve().parents[1]

#: The directory holding every fixture.
FIXTURES: Path = _TESTS / "fixtures"

#: The cache keys of the focus-place fixtures with the shipped providers' ids, which name
#: each fixture's payload files. Each fixture's directory is `FIXTURES / <name>`.
YR_WYDDFA_KEY: str = "353c7a77ae84f4c1"
OXFORD_KEY: str = "edf326cc49d5cc52"
Y_FENNI_KEY: str = "31d229011257f9fa"
AMBLESIDE_KEY: str = "f0a137ce97afcb43"
SKYE_KEY: str = "ada01f635902a1fd"

#: The cache key of the synthetic preview fixture, `tests/fixtures/preview`, made by
#: `tests/fixtures/make_preview.py`: its track with the shipped providers and default margins.
PREVIEW_KEY: str = "3fa415870ecbe1a8"

#: The test place, Ambleside (ADR 0103): the fixture the map tests read and the parity goldens
#: paint, its track and cached provider payloads, and its cache key.
FIXTURE_DIR: Path = FIXTURES / "ambleside"
KEY: str = AMBLESIDE_KEY

#: The committed golden outputs for the test place.
GOLDEN_DIR: Path = _TESTS / "golden" / "ambleside"

#: The smoke box's approved wash plate, the bytes `SMOKE_SHA["wash"]` in the painter's smoke test pins.
SMOKE_DIR: Path = _TESTS / "golden" / "smoke"

#: The classic paper plate's float32 array, the bytes `CLASSIC_PLATE_SHA` in the paper test pins.
CLASSIC_PLATE: Path = _TESTS / "golden" / "paper" / "classic.npy"
