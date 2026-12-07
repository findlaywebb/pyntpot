"""Every public default the reference site renders is a value or a name the reference documents.

`support.reference_defaults` is the griffe extension `mkdocs.yml` loads. Read statically,
the way the site reads `src`: with the extension loaded, no parameter default under
`pyntpot` holds a lambda or a `pyntpot` name that no package exports, and each rewritten
default is the `repr` of the value the installed package holds. The self-tests plant each
kind of default in a tiny package and show `opaque_defaults` reporting it; nothing here
builds the site.
"""

import griffe
import pytest

from pyntpot.ink import Casing
from pyntpot.letters import Mark
from pyntpot.maps import BasemapStyle, Cache, FetchMargins, Label, OverpassFeatures
from support import REPO_ROOT
from support.reference_defaults import ReferenceDefaults, opaque_defaults

from ._public_surface import build

MKDOCS = REPO_ROOT / "mkdocs.yml"
EXTENSION = "tests/support/reference_defaults.py"
CONTACT = "https://example.org/pyntpot-tests"


def _load(*extensions: str | griffe.Extension) -> griffe.Module:
    """Load the real package statically with griffe's dataclasses extension and any others."""
    loaded = griffe.load(
        "pyntpot",
        search_paths=[REPO_ROOT / "src"],
        docstring_parser="google",
        extensions=griffe.load_extensions("dataclasses", *extensions),
    )
    assert isinstance(loaded, griffe.Module)
    return loaded


@pytest.fixture(scope="module")
def rendered() -> griffe.Module:
    """The real package as the site loads it, the extension applied."""
    return _load(ReferenceDefaults())


def _default(module: griffe.Module, path: str, parameter: str) -> str:
    """Return one parameter's default as the site would print it."""
    function = module[path]
    assert isinstance(function, griffe.Function)
    return str(function.parameters[parameter].default)


class TestOpaqueDefaults:
    """`opaque_defaults` reports the defaults a reader could not follow, and only those."""

    def test_a_constant_no_package_exports_is_reported(self, tmp_path) -> None:
        """A default naming a module constant that is not exported is reported."""
        core = """\
            LIMIT = 3

            def f(n: int = LIMIT) -> int:
                return n
            """
        found = opaque_defaults(build(tmp_path, {"ink/core.py": core}))
        assert found == ["pyntpot.ink.core.f(n=LIMIT)"]

    def test_an_exported_constant_is_not_reported(self, tmp_path) -> None:
        """A default naming a constant its layer exports is left as the name."""
        files = {
            "ink/core.py": "LIMIT = 3\n\ndef f(n: int = LIMIT) -> int:\n    return n\n",
            "ink/__init__.py": 'from pyntpot.ink.core import LIMIT\n\n__all__ = ["LIMIT"]\n',
        }
        assert opaque_defaults(build(tmp_path, files)) == []

    def test_a_dataclass_factory_lambda_is_reported(self, tmp_path) -> None:
        """A dataclass field whose default is a lambda factory is reported on its `__init__`."""
        core = """\
            from dataclasses import dataclass, field

            @dataclass
            class C:
                xs: list[int] = field(default_factory=lambda: [1])
            """
        found = opaque_defaults(build(tmp_path, {"ink/core.py": core}))
        assert found == ["pyntpot.ink.core.C.__init__(xs=(lambda: [1])())"]

    def test_literals_and_outside_names_are_not_reported(self, tmp_path) -> None:
        """A literal, a standard-library name and a call of an exported class are left alone."""
        files = {
            "ink/core.py": (
                "import time\n\nclass C:\n    pass\n\n"
                "def f(a: int = 1, b: object = time.sleep, c: C = C()) -> None:\n    pass\n"
            ),
            "ink/__init__.py": 'from pyntpot.ink.core import C\n\n__all__ = ["C"]\n',
        }
        assert opaque_defaults(build(tmp_path, files)) == []


class TestTheRealPackage:
    """The real package, loaded the way the site loads it."""

    def test_the_source_writes_defaults_the_reference_cannot_explain(self) -> None:
        """Without the extension three such defaults are reported, so the check sees them."""
        found = opaque_defaults(_load())
        for expected in (
            "pyntpot.maps.providers.overpass.OverpassFeatures.__init__(endpoints=DEFAULT_ENDPOINTS)",
            "pyntpot.maps.cache.FetchMargins.__init__(features_m=MARGIN_M)",
            "pyntpot.maps.lettering.label.Label.__init__(tier=TIER_LANDMARK)",
        ):
            assert expected in found

    def test_no_default_is_left_opaque(self, rendered: griffe.Module) -> None:
        """With the extension loaded, no default holds a lambda or an unexported `pyntpot` name."""
        assert opaque_defaults(rendered) == []

    @pytest.mark.parametrize(
        ("path", "parameter", "value"),
        [
            (
                "maps.providers.overpass.OverpassFeatures.__init__",
                "endpoints",
                OverpassFeatures(CONTACT).endpoints,
            ),
            ("maps.cache.FetchMargins.__init__", "features_m", FetchMargins().features_m),
            ("maps.cache.FetchMargins.__init__", "landcover_m", FetchMargins().landcover_m),
            ("maps.cache.Cache.__init__", "margins", Cache(REPO_ROOT).margins),
            ("maps.lettering.label.Label.__init__", "tier", Label(name="Lynmouth").tier),
            ("maps.lettering.label.Label.__init__", "size", Label(name="Lynmouth").size),
            (
                "maps.style_groups.BasemapStyle.__init__",
                "minor_road_classes",
                BasemapStyle().minor_road_classes,
            ),
            ("letters.setting.Mark.__init__", "size", Mark(pts=[]).size),
            ("ink.effect_types.Casing.__init__", "colour", Casing().colour),
        ],
        ids=[
            "overpass-endpoints",
            "features-margin",
            "landcover-margin",
            "cache-margins",
            "label-tier",
            "label-size",
            "minor-road-classes",
            "mark-size",
            "casing-colour",
        ],
    )
    def test_a_rewritten_default_is_the_value_the_package_holds(
        self, rendered: griffe.Module, path: str, parameter: str, value: object
    ) -> None:
        """A default the source writes as an unexported name is printed as the `repr` of the real default."""
        assert _default(rendered, path, parameter) == repr(value)


class TestTheSiteConfiguration:
    """`mkdocs.yml` loads the extension and shows each class's constructor."""

    def test_the_extension_follows_the_dataclasses_extension(self) -> None:
        """The handler lists griffe's `dataclasses` and then the extension, so each dataclass has its `__init__` first."""
        lines = [line.strip() for line in MKDOCS.read_text().splitlines()]
        start = lines.index("extensions:")
        assert lines[start + 1 : start + 3] == ["- dataclasses", f"- {EXTENSION}"]
        assert (REPO_ROOT / EXTENSION).is_file()

    def test_a_class_heading_carries_its_constructor(self) -> None:
        """The handler merges `__init__` into the class, so a dataclass's defaults are on the page."""
        assert "merge_init_into_class: true" in MKDOCS.read_text()
