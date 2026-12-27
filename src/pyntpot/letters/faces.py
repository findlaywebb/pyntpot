"""The faces the package carries, by name.

Key functions: `face_names`, every name; `face_path`, the font file a name or a path stands for;
`is_joined`, whether a face's letters are written joined.

A face is asked for by a carried name, by the path of a font file, or by nothing, which is the
print hand. The engraver's faces are cut like the letters on a nineteenth-century plate, the
copperplate is a writing master's script, and the two cursives are quick handwriting: one with a
pointed pen, one plain enough to read small.

It opens no font (`letters.font` does) and it does not know what is written in one.

Invariants: every carried file is under `fonts/`, with its licence in a `LICENSE-FONT` file at the
repository root; a font whose licence reserves its name is carried as its makers published it.
"""

from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from pyntpot.ink.naming import did_you_mean

#: Where the carried fonts are.
FONTS = Path(str(resources.files("pyntpot.letters") / "fonts"))


@dataclass(frozen=True)
class _Carried:
    """One carried face: its file, and whether its letters join."""

    file: str
    joined: bool = False


_CARRIED: dict[str, _Carried] = {
    "print-hand": _Carried("PatrickHand-Regular.ttf"),
    "engraver-roman": _Carried("OldStandard-Regular.ttf"),
    "engraver-italic": _Carried("OldStandard-Italic.ttf"),
    "copperplate": _Carried("PinyonScript-Regular.ttf", joined=True),
    "quick-cursive": _Carried("HerrVonMuellerhoff-Regular.ttf", joined=True),
    "notebook-cursive": _Carried("HomemadeApple-Regular.ttf", joined=True),
}

#: The face an empty reference stands for.
_DEFAULT = "print-hand"


def face_names() -> tuple[str, ...]:
    """The name of every face the package carries, the default first.

    `Setting.face` and `FaceStyle.label_face` take one of these, or the path of a font file.
    """
    return tuple(_CARRIED)


def face_path(face: str) -> Path:
    """The font file a face stands for.

    Args:
        face: A carried name, the path of a font file, or an empty string for the print hand.

    Returns:
        The file's path. A path is handed back as it is, and is not looked for unless it could
        be a name misspelt.

    Raises:
        ValueError: When `face` has no suffix and is neither a carried name nor a file.
    """
    carried = _CARRIED.get(face or _DEFAULT)
    if carried is not None:
        return FONTS / carried.file
    path = Path(face)
    if not path.suffix and not path.is_file():
        raise ValueError(
            f"{face!r} is not a face the package carries{did_you_mean(face, _CARRIED)}"
        )
    return path


def is_joined(face: str) -> bool:
    """Whether a face's letters are written joined; a font file of the caller's is taken not to be."""
    carried = _CARRIED.get(face or _DEFAULT)
    return carried is not None and carried.joined
