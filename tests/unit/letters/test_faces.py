"""The faces the package carries: their names, their files and what they can write."""

from pathlib import Path

import pytest

from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, face_names, measure_setting
from pyntpot.letters.faces import FONTS, face_path, is_joined

#: What every period face has to write: prose, figures, a map's signs and the names of Wales.
WANTED = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,;:!?'\"()-/&"
    "\u2018\u2019\u201c\u201d\u2013\u2014\u2212\u00b0\u2032\u2033\u00bc\u00bd\u00be\u00a3"
    "\u00e9\u00e8\u00e7\u00f6\u00fc\u00e6\u0153\u0174\u0175\u0176\u0177"
)
#: The faces of a plate or a notebook.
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
