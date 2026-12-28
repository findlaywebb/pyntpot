"""Every font the package carries ships with its licence, and under a name its licence allows.

`letters.faces` says which fonts are carried; the licence texts are at the repository root, where
`pyproject.toml` takes them into the wheel and the sdist.
"""

import hashlib
import tomllib
from fnmatch import fnmatch

import pytest
from fontTools.ttLib import TTFont

from pyntpot.letters.faces import FONTS, face_names, face_path

from support import REPO_ROOT as ROOT

#: Each font's licence file.
LICENCES = {
    "PatrickHand-Regular.ttf": "LICENSE-FONT",
    "OldStandard-Regular.ttf": "LICENSE-FONT-OLD-STANDARD",
    "OldStandard-Italic.ttf": "LICENSE-FONT-OLD-STANDARD",
    "PinyonScript-Regular.ttf": "LICENSE-FONT-PINYON-SCRIPT",
    "HerrVonMuellerhoff-Regular.ttf": "LICENSE-FONT-HERR-VON-MUELLERHOFF",
    "HomemadeApple-Regular.ttf": "LICENSE-FONT-HOMEMADE-APPLE",
}


class TestLicences:
    """What the fonts may be shipped under."""

    def test_every_font_has_its_licence_beside_the_project_s(self) -> None:
        """Each carried file has a licence text that the built package takes with it."""
        assert {path.name for path in FONTS.glob("*.ttf")} == set(LICENCES)
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        for licence in LICENCES.values():
            assert (ROOT / licence).stat().st_size > 4000
            assert any(fnmatch(licence, pattern) for pattern in project["license-files"])

    def test_a_reserved_name_is_on_an_unchanged_font(self) -> None:
        """The font whose licence reserves its name is the file its makers published."""
        text = (ROOT / "LICENSE-FONT-HERR-VON-MUELLERHOFF").read_text()
        assert 'Reserved Font Name "Herr Von Muellerhoff"' in text
        found = hashlib.sha256((FONTS / "HerrVonMuellerhoff-Regular.ttf").read_bytes()).hexdigest()
        assert found == "ba8ac10807a79462b7c8265b2eebb8419e5017fdc1a5828b1a071d9e8478772e"

    @pytest.mark.parametrize("name", ["engraver-roman", "engraver-italic", "copperplate"])
    def test_a_subset_font_reserves_no_name(self, name: str) -> None:
        """A font we cut down says nothing of a reserved name, in its file or its licence."""
        path = face_path(name)
        with TTFont(path) as font:
            words = " ".join(str(record) for record in font["name"].names)
        assert "eserved Font Name" not in words
        licence = (ROOT / LICENCES[path.name]).read_text()
        assert "with Reserved Font Name" not in licence.split("SIL OPEN FONT LICENSE")[0]

    def test_the_site_s_fonts_are_the_library_s_with_their_licences(self) -> None:
        """Each font under `docs/assets` is the carried file, byte for byte, and its licence is beside it."""
        assets = ROOT / "docs" / "assets"
        shown = sorted(assets.glob("*.ttf"))
        assert shown
        for font in shown:
            assert font.read_bytes() == (FONTS / font.name).read_bytes(), font.name
            beside = assets / f"LICENSE-{font.stem.partition('-')[0]}.txt"
            assert beside.read_bytes() == (ROOT / LICENCES[font.name]).read_bytes(), font.name

    def test_the_fonts_stay_small(self) -> None:
        """The five period fonts add under 400 KB."""
        assert sum(face_path(name).stat().st_size for name in face_names()[1:]) < 400_000
