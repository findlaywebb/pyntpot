"""The faces the package carries: their names, their files, what they can write and their licences."""

import hashlib
import tomllib
from fnmatch import fnmatch
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, face_names, measure_setting
from pyntpot.letters.faces import FONTS, face_path, is_joined

ROOT = Path(__file__).parents[3]
#: What every period face has to write: prose, figures, a map's signs and the names of Wales.
WANTED = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,;:!?'\"()-/&"
    "\u2018\u2019\u201c\u201d\u2013\u2014\u2212\u00b0\u2032\u2033\u00bc\u00bd\u00be\u00a3"
    "\u00e9\u00e8\u00e7\u00f6\u00fc\u00e6\u0153\u0174\u0175\u0176\u0177"
)
#: Each font's licence file.
LICENCES = {
    "PatrickHand-Regular.ttf": "LICENSE-FONT",
    "OldStandard-Regular.ttf": "LICENSE-FONT-OLD-STANDARD",
    "OldStandard-Italic.ttf": "LICENSE-FONT-OLD-STANDARD",
    "PinyonScript-Regular.ttf": "LICENSE-FONT-PINYON-SCRIPT",
    "HerrVonMuellerhoff-Regular.ttf": "LICENSE-FONT-HERR-VON-MUELLERHOFF",
    "HomemadeApple-Regular.ttf": "LICENSE-FONT-HOMEMADE-APPLE",
}
PERIOD = tuple(name for name in face_names() if name != "print-hand")


class TestNames:
    """What a face is asked for by."""

    def test_six_faces_are_carried(self) -> None:
        """The six names are listed, the default first."""
        assert face_names() == (
            "print-hand",
            "engraver-roman",
            "engraver-italic",
            "copperplate",
            "quick-cursive",
            "notebook-cursive",
        )

    @pytest.mark.parametrize("name", face_names())
    def test_each_name_has_its_file(self, name: str) -> None:
        """Every name stands for a font file that is there."""
        assert face_path(name).is_file()

    def test_nothing_is_the_print_hand(self) -> None:
        """An empty reference opens the face it always has."""
        assert face_path("") == face_path("print-hand") == FONTS / "PatrickHand-Regular.ttf"

    def test_a_path_is_handed_back(self) -> None:
        """A font file of the caller's is taken as it is given, there or not."""
        assert face_path("fonts/Mine.ttf") == Path("fonts/Mine.ttf")

    def test_a_missing_file_is_still_a_missing_file(self) -> None:
        """A path to no file fails when it is opened, as it did before faces had names."""
        with pytest.raises(FileNotFoundError):
            Hand(FaceStyle(label_face="fonts/Mine.ttf"), HandStyle())

    def test_a_misspelt_name_suggests_the_right_one(self) -> None:
        """A name that is nearly one of ours is refused with the one it is nearest."""
        with pytest.raises(
            ValueError, match=r"'coperplate' is not a face.*did you mean copperplate"
        ):
            face_path("coperplate")

    def test_only_the_scripts_are_joined(self) -> None:
        """The copperplate and the two cursives are written joined, and a file of the caller's is not."""
        assert [name for name in face_names() if is_joined(name)] == [
            "copperplate",
            "quick-cursive",
            "notebook-cursive",
        ]
        assert not is_joined("fonts/Mine.ttf")

    def test_a_hand_writes_in_a_carried_face(self) -> None:
        """A style's face may be one of the names."""
        hand = Hand(FaceStyle(label_face="engraver-roman"), HandStyle())
        assert hand.font.path == FONTS / "OldStandard-Regular.ttf"


class TestCoverage:
    """What the period faces can write."""

    @pytest.mark.parametrize("name", PERIOD)
    def test_every_character_asked_for_is_written(self, name: str) -> None:
        """Letters, figures, signs and Welsh accents are all set with some ink and no refusal."""
        for ch in WANTED:
            width, height = measure_setting(Setting(ch, 100, anchor=(0, 0), face=name))
            assert width > 0, ch
            assert height > 0, ch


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

    def test_the_fonts_stay_small(self) -> None:
        """The five period fonts add under 400 KB."""
        assert sum(face_path(name).stat().st_size for name in PERIOD) < 400_000
