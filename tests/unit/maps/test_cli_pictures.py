"""`pyntpot sheet`, `letter` and `drawing` paint through the real entry point and refuse in one line.

Every test runs `pyntpot.maps.cli.main`; none needs a cache, a track or the network.
"""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink import paint_by_recipe, paint_drawing, read_recipe, read_svg, save_image
from pyntpot.letters import FaceStyle, paint_brush_sheet, paint_pigment_sheet, paint_word
from pyntpot.letters.font import DEFAULT_FONT
from pyntpot.maps.cli import main

from support.examples import EXAMPLES_DIR
from support.svg import drawing

FELL = EXAMPLES_DIR / "drawings" / "fell.svg"


def _same(written: Path, image: np.ndarray, tmp_path: Path, seed: int = 0) -> bool:
    """Whether the command's file holds the picture the library paints."""
    expected = tmp_path / "expected.png"
    save_image(image, expected, seed=seed)
    return written.read_bytes() == expected.read_bytes()


class TestSheet:
    """`pyntpot sheet` writes a reference sheet."""

    @pytest.mark.parametrize(
        ("name", "paint"),
        [("pigments", paint_pigment_sheet), ("brushes", paint_brush_sheet)],
        ids=["pigments", "brushes"],
    )
    def test_a_sheet_is_the_librarys(self, tmp_path, caplog, name, paint):
        """The file is the library's sheet, in a directory made for it, and its path is logged."""
        out = tmp_path / "new" / "sheet.png"
        with caplog.at_level("INFO"):
            assert main(["sheet", name, "-o", str(out)]) == 0
        assert _same(out, paint(), tmp_path)
        assert f"wrote {out}" in caplog.text


class TestLetter:
    """`pyntpot letter` writes a word."""

    def test_a_word_alone(self, tmp_path):
        """With no options the word is `paint_word`'s own."""
        out = tmp_path / "word.png"
        assert main(["letter", "Rydal Water", "-o", str(out)]) == 0
        assert _same(out, paint_word("Rydal Water"), tmp_path)

    def test_every_option_reaches_the_word(self, tmp_path):
        """The type size, the ink, the font and the seed are the ones given."""
        out = tmp_path / "word.png"
        argv = ["letter", "Rydal", "-o", str(out), "--type-size", "40", "--ink", "#6A2C91"]
        assert main([*argv, "--font", str(DEFAULT_FONT), "--seed", "3"]) == 0
        face = FaceStyle(label_face=str(DEFAULT_FONT))
        word = paint_word("Rydal", size=40.0, ink="#6a2c91", face=face, seed=3)
        assert _same(out, word, tmp_path, seed=3)

    @pytest.mark.parametrize(
        ("argv", "status", "message"),
        [
            (["Rydal", "--ink", "red"], 2, "'red' is not a # and six hexadecimal digits"),
            (["Rydal", "--type-size", "0"], 2, "a type size is a finite number above zero, got 0"),
            ([" "], 2, "the face draws nothing for ' '"),
            (["Rydal", "--font", "no.ttf"], 1, "no.ttf: No such file or directory"),
            (["Rydal", "--font", str(FELL)], 1, f"{FELL} is not a font: "),
            (
                ["Rydal", "--font", "coperplate"],
                2,
                "'coperplate' is not a face the package carries",
            ),
        ],
        ids=["ink", "size", "blank", "missing-font", "not-a-font", "no-such-face"],
    )
    def test_a_refusal_is_one_line(self, tmp_path, caplog, argv, status, message):
        """What cannot be written is one line and a status, and no file."""
        out = tmp_path / "word.png"
        assert main(["letter", *argv, "-o", str(out)]) == status
        assert f"pyntpot letter: error: {message}" in caplog.text
        assert caplog.text.count("\n") == 1
        assert not out.exists()


class TestDrawing:
    """`pyntpot drawing` paints an SVG file."""

    def test_the_drawing_is_painted_with_the_brushes_named(self, tmp_path):
        """Two `--brush` options, the default size and the seed give the how-to's own picture."""
        out = tmp_path / "fell.png"
        argv = ["drawing", str(FELL), "-o", str(out), "--seed", "5"]
        assert main([*argv, "--brush", "track=TRK4-d", "--brush", "beck=RIV1-a"]) == 0
        shapes = read_svg(FELL, w=720, h=480, margin=40)
        brushes = {"track": "TRK4-d", "beck": "RIV1-a"}
        painted = paint_drawing(shapes, w=720, h=480, brushes=brushes, seed=5)
        assert _same(out, painted, tmp_path, seed=5)

    def test_a_recipe_paints_it(self, tmp_path):
        """`--recipe` gives the library's own picture of the drawing by that file."""
        out, paint = tmp_path / "fell.png", tmp_path / "fell.toml"
        paint.write_text('[part.".fell"]\npigment = "sap_green"\n[part."*"]\nwidth = 0.5\n')
        argv = ["drawing", str(FELL), "-o", str(out), "--width", "180", "--height", "120"]
        assert main([*argv, "--recipe", str(paint), "--seed", "3"]) == 0
        shapes = read_svg(FELL, w=180, h=120, margin=10)
        painted = paint_by_recipe(shapes, read_recipe(paint), w=180, h=120, seed=3)
        assert _same(out, painted, tmp_path, seed=3)

    @pytest.mark.parametrize(
        ("text", "options", "status", "message"),
        [
            ("widht = 2", [], 1, "own.toml: there is no 'widht'"),
            (None, [], 1, "own.toml: No such file or directory"),
            ("", ["--brush", "beck=RIV1-a"], 2, "--recipe takes no --brush"),
        ],
        ids=["wrong key", "missing", "with a brush"],
    )
    def test_a_refused_recipe_is_one_line(self, tmp_path, caplog, text, options, status, message):
        """A recipe that cannot be read is status 1; one beside `--brush` is status 2."""
        paint, out = tmp_path / "own.toml", tmp_path / "own.png"
        if text is not None:
            paint.write_text(text)
        argv = ["drawing", str(FELL), "-o", str(out), "--recipe", str(paint), *options]
        assert main(argv) == status
        assert "pyntpot drawing: error: " in caplog.text
        assert message in caplog.text
        assert caplog.text.count("\n") == 1
        assert not out.exists()

    def test_the_size_is_the_one_given(self, tmp_path):
        """`--width` and `--height` are the picture's, however small."""
        out = tmp_path / "fell.png"
        assert main(["drawing", str(FELL), "-o", str(out), "--width", "90", "--height", "60"]) == 0
        with Image.open(out) as image:
            assert image.size == (90, 60)

    @pytest.mark.parametrize(
        ("body", "options", "status", "message"),
        [
            ("<text>Rydal</text>", [], 1, "line 1: <text> inside <svg> is not supported"),
            ("", ["--brush", "beck=RIV9-a"], 2, "no such brush 'RIV9-a'; did you mean RIV8-a?"),
        ],
        ids=["text", "brush"],
    )
    def test_a_refusal_is_one_line(self, tmp_path, caplog, body, options, status, message):
        """A file the reader refuses is status 1, naming the line, and a wrong brush id 2."""
        source, out = tmp_path / "own.svg", tmp_path / "own.png"
        source.write_text(drawing(body))
        assert main(["drawing", str(source), "-o", str(out), *options]) == status
        assert "pyntpot drawing: error: " in caplog.text
        assert message in caplog.text
        assert caplog.text.count("\n") == 1
        assert not out.exists()

    def test_a_missing_file_returns_1(self, tmp_path, caplog):
        """A path that names no file is one line with the reason."""
        missing = tmp_path / "tarn.svg"
        assert main(["drawing", str(missing), "-o", str(tmp_path / "out.png")]) == 1
        assert f"pyntpot drawing: error: {missing}: No such file or directory" in caplog.text


class TestShared:
    """What the three commands have in common."""

    def test_a_suffix_no_format_has_returns_2(self, tmp_path, caplog):
        """An output that names no image format is refused with the path."""
        out = tmp_path / "word.wmf2"
        assert main(["letter", "Rydal", "--type-size", "20", "-o", str(out)]) == 2
        assert f"{out} does not end in an image format's suffix" in caplog.text

    def test_an_output_that_cannot_be_written_returns_1(self, tmp_path, caplog):
        """An output that is a directory is one line, not a traceback."""
        out = tmp_path / "word.png"
        out.mkdir()
        assert main(["letter", "Rydal", "--type-size", "20", "-o", str(out)]) == 1
        assert f"pyntpot letter: error: {out}: Is a directory" in caplog.text

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["letter", "Rydal", "--seed", "-1"], "argument --seed: '-1' is not a whole number"),
            (["drawing", "a.svg", "--width", "0"], "argument --width: 0 is not at least 1 pixel"),
            (["drawing", "a.svg", "--brush", "beck"], "argument --brush: 'beck' is not CLASS=ID"),
            (["drawing", "a.svg", "--brush", "=RIV1-a"], "argument --brush: '=RIV1-a' is not"),
        ],
        ids=["seed", "width", "brush-alone", "class-missing"],
    )
    def test_a_malformed_option_exits_2(self, tmp_path, capsys, argv, message):
        """A value the parser cannot read exits 2 in `argparse`'s own form."""
        with pytest.raises(SystemExit) as raised:
            main([*argv, "-o", str(tmp_path / "out.png")])
        assert raised.value.code == 2
        assert message in capsys.readouterr().err
