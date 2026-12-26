"""`pyntpot theme` lists the packaged themes, checks one without painting and starts a new file.

Every test runs `pyntpot.maps.cli.main`; none fetches or paints.
"""

from pathlib import Path

import pytest

from pyntpot.maps import Style
from pyntpot.maps.cli import main

_DIRECTIVE = (
    "# yaml-language-server: "
    "$schema=https://findlaywebb.github.io/pyntpot/reference/theme.schema.json\n"
)


class TestThemeList:
    """`pyntpot theme list` writes the packaged themes' names."""

    def test_the_names_go_to_standard_output(self, capsys: pytest.CaptureFixture[str]) -> None:
        """The five packaged names are written to standard output, one a line, sorted."""
        assert main(["theme", "list"]) == 0
        assert capsys.readouterr().out == "bold\ndefault\npen-and-ink\nsepia\nwinter\n"

    def test_a_second_run_writes_each_name_once(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Running the command twice in one process writes each name once per run."""
        main(["theme", "list"])
        capsys.readouterr()
        main(["theme", "list"])
        assert capsys.readouterr().out.count("sepia\n") == 1


class TestThemeCheck:
    """`pyntpot theme check` loads a theme and reports its problems."""

    @pytest.mark.parametrize("name", ["default", "sepia"], ids=["default", "sepia"])
    def test_a_packaged_theme_passes(self, name: str, caplog: pytest.LogCaptureFixture) -> None:
        """A packaged theme's name returns 0 and logs no problem."""
        assert main(["theme", "check", name]) == 0
        assert "pyntpot theme check: " not in caplog.text

    def test_a_file_that_loads_passes(self, tmp_path: Path) -> None:
        """A theme file extending `sepia` with one override returns 0."""
        theme = tmp_path / "ambleside.yaml"
        theme.write_text("extends: sepia\ncard:\n  display_px: 600\n", encoding="utf-8")
        assert main(["theme", "check", str(theme)]) == 0

    def test_a_misspelt_key_returns_2_with_the_problem(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A theme file with a misspelt key returns 2 and logs the file, line, key and suggestion."""
        theme = tmp_path / "ambleside.yaml"
        theme.write_text("extends: sepia\nwash:\n  blom: false\n", encoding="utf-8")
        assert main(["theme", "check", str(theme)]) == 2
        assert (
            f"pyntpot theme check: {theme}:3: wash.blom: unknown key; did you mean blooms?"
            in caplog.text
        )

    def test_every_problem_is_logged(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A theme file with two problems logs two lines."""
        theme = tmp_path / "ambleside.yaml"
        theme.write_text(
            "wash:\n  blom: false\nroute_ink:\n  colour: ultramarin\n", encoding="utf-8"
        )
        assert main(["theme", "check", str(theme)]) == 2
        assert caplog.text.count("pyntpot theme check: ") == 2

    def test_an_unknown_name_returns_2_with_the_names(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A name that is no packaged theme returns 2 and logs the names there are."""
        assert main(["theme", "check", "exmoor"]) == 2
        assert "pyntpot theme check: " in caplog.text
        assert "available: bold, default, pen-and-ink, sepia, winter" in caplog.text


class TestThemeNew:
    """`pyntpot theme new` writes a theme file that extends a theme and overrides nothing."""

    def test_a_new_theme_extends_the_named_theme(self, tmp_path: Path) -> None:
        """The file is the schema directive and `extends: sepia`, and loads equal to sepia."""
        theme = tmp_path / "themes" / "ambleside.yaml"
        assert main(["theme", "new", str(theme), "--extends", "sepia"]) == 0
        assert theme.read_text(encoding="utf-8") == _DIRECTIVE + "extends: sepia\n"
        assert Style.from_theme(theme) == Style.named("sepia")
        assert main(["theme", "check", str(theme)]) == 0

    def test_a_new_theme_extends_default_when_none_is_named(self, tmp_path: Path) -> None:
        """Without `--extends` the file says `extends: default`."""
        theme = tmp_path / "ambleside.yaml"
        assert main(["theme", "new", str(theme)]) == 0
        assert theme.read_text(encoding="utf-8") == _DIRECTIVE + "extends: default\n"
        assert Style.from_theme(theme) == Style()

    def test_a_file_is_extended_by_its_path_from_the_new_file(self, tmp_path: Path) -> None:
        """A `.yaml` theme in another directory is written relative to the new file, and loads."""
        base = tmp_path / "shared" / "exmoor.yaml"
        base.parent.mkdir()
        base.write_text("extends: winter\ncard:\n  display_px: 600\n", encoding="utf-8")
        theme = tmp_path / "mine" / "ambleside.yaml"
        assert main(["theme", "new", str(theme), "--extends", str(base)]) == 0
        assert theme.read_text(encoding="utf-8") == (
            _DIRECTIVE + 'extends: "../shared/exmoor.yaml"\n'
        )
        assert Style.from_theme(theme) == Style.from_theme(base)

    def test_an_existing_file_is_left_alone(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A second `theme new` of the same file returns 1 and does not change the file."""
        theme = tmp_path / "ambleside.yaml"
        theme.write_text("extends: winter\n", encoding="utf-8")
        assert main(["theme", "new", str(theme), "--extends", "sepia"]) == 1
        assert theme.read_text(encoding="utf-8") == "extends: winter\n"
        assert f"pyntpot theme new: error: {theme} exists; it is not overwritten" in caplog.text

    def test_an_unknown_theme_to_extend_writes_nothing(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """`--extends` naming no theme returns 2, logs the names there are and writes no file."""
        theme = tmp_path / "ambleside.yaml"
        assert main(["theme", "new", str(theme), "--extends", "exmoor"]) == 2
        assert "pyntpot theme new: " in caplog.text
        assert "available: bold, default, pen-and-ink, sepia, winter" in caplog.text
        assert not theme.exists()

    def test_a_file_that_is_not_yaml_is_refused(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A file name not ending `.yaml` returns 2 and writes nothing, as it could not be loaded."""
        theme = tmp_path / "ambleside.yml"
        assert main(["theme", "new", str(theme)]) == 2
        assert f"pyntpot theme new: error: {theme} does not end in .yaml" in caplog.text
        assert not theme.exists()


class TestThemeCommandIsRequired:
    """`pyntpot theme` alone is a usage error."""

    def test_theme_alone_exits_2(self) -> None:
        """`pyntpot theme` with no command under it exits 2."""
        with pytest.raises(SystemExit) as raised:
            main(["theme"])
        assert raised.value.code == 2
