"""The example themes in `examples/themes/` are YAML overrides that load and differ from the default and each other."""

import tomllib

import pytest

from pyntpot.maps import Style

from support import REPO_ROOT

THEMES_DIR = REPO_ROOT / "examples" / "themes"
THEME_NAMES = (
    "ambleside",
    "ambleside-cased",
    "ambleside-hero",
    "skye",
    "yr-wyddfa",
    "oxford",
    "y-fenni",
)
#: Each example theme's digests, measured from the TOML files on f34de97 and unchanged by 008 S1.
DIGESTS = {
    "ambleside-hero": ("d8828c4ba5ec5deb", "1e300b93eaba4ce5", "057a6d4af8304218"),
    "ambleside-cased": ("0e35b95b2040a848", "6878ddb0e85980ac", "057a6d4af8304218"),
    "ambleside": ("4daace378c1fd014", "2638b1097f7bac8d", "057a6d4af8304218"),
    "oxford": ("c8605bc65d6008a0", "794a835c65896141", "6723514ca3620b6c"),
    "skye": ("8f320a9c2f08acb7", "dfb1acedf43e4ef3", "4449a1ad174189aa"),
    "y-fenni": ("ee88e14d6cd23f70", "a5f39ceb2159f991", "3fe9252171534322"),
    "yr-wyddfa": ("4fbe15e244d1f78a", "42009863a90a036b", "057a6d4af8304218"),
}


class TestExampleThemes:
    """Each example theme is an override file that `Style.from_yaml` loads."""

    @pytest.mark.parametrize("name", THEME_NAMES, ids=THEME_NAMES)
    def test_the_theme_loads_and_is_not_the_default(self, name: str) -> None:
        """The file loads, and it changes the style from the default."""
        style = Style.from_yaml(THEMES_DIR / f"{name}.yaml")

        assert style.digest() != Style.default().digest()

    def test_the_themes_differ_from_each_other(self) -> None:
        """No two example themes load to the same style."""
        digests = {Style.from_yaml(THEMES_DIR / f"{name}.yaml").digest() for name in THEME_NAMES}

        assert len(digests) == len(THEME_NAMES)

    @pytest.mark.parametrize("name", sorted(DIGESTS), ids=sorted(DIGESTS))
    def test_each_theme_resolves_to_its_pinned_digests(self, name: str) -> None:
        """The theme resolves to its pinned `digest`, `base_digest` and `lettering_digest`."""
        style = Style.from_yaml(THEMES_DIR / f"{name}.yaml")

        assert (style.digest(), style.base_digest(), style.lettering_digest()) == DIGESTS[name]

    def test_the_directory_holds_exactly_these_themes(self) -> None:
        """No theme file sits in the directory without a test above naming it."""
        found = sorted(path.stem for path in THEMES_DIR.glob("*.yaml"))

        assert found == sorted(THEME_NAMES)


SHOWCASE_NAMES = ("ambleside", "skye", "yr-wyddfa", "oxford", "y-fenni")


class TestShowcaseThemes:
    """The five showcase themes share one route ink and keep to their curated landmarks."""

    @pytest.mark.parametrize("name", SHOWCASE_NAMES, ids=SHOWCASE_NAMES)
    def test_the_route_is_the_maroon_wet_pen(self, name: str) -> None:
        """The route is the MAJ1-e pen in maroon, in the normal blend, fully opaque."""
        style = Style.from_yaml(THEMES_DIR / f"{name}.yaml")
        ink = style.route_ink

        assert style.route.route_pen_brush == "MAJ1-e"
        assert ink.colour == "#7b2335"
        assert style.nib.label_route_ink == "#7b2335"
        assert (ink.blend, ink.opacity) == ("normal", 1.0)

    @pytest.mark.parametrize("name", SHOWCASE_NAMES, ids=SHOWCASE_NAMES)
    def test_the_label_cap_is_the_landmark_count(self, name: str) -> None:
        """`label_max` equals the number of landmarks `examples/places.toml` holds for the place."""
        with (REPO_ROOT / "examples" / "places.toml").open("rb") as handle:
            landmarks = tomllib.load(handle)[name].get("landmarks", [])
        style = Style.from_yaml(THEMES_DIR / f"{name}.yaml")

        assert style.lettering.label_max == len(landmarks)

    @pytest.mark.parametrize(
        "name", ("ambleside", "skye", "yr-wyddfa"), ids=("ambleside", "skye", "yr-wyddfa")
    )
    def test_the_relief_is_strong(self, name: str) -> None:
        """The landscape themes paint the relief at least 1.6 times the quiet default."""
        style = Style.from_yaml(THEMES_DIR / f"{name}.yaml")

        assert style.cover.relief_strength >= 1.6
