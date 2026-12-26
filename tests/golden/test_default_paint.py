"""The guard on the shared default paint: a write to its files or its values fails the run."""

import stat
from pathlib import Path

import pytest

from support.default_paint import DefaultPaint, SharedPaintChangedError, guarded


@pytest.fixture
def plates(tmp_path: Path) -> Path:
    """A directory with one file at its top and one in a directory below."""
    directory = tmp_path / "shared"
    (directory / "plates").mkdir(parents=True)
    (directory / "track.gpx").write_text("track")
    (directory / "plates" / "wash.webp").write_text("wash")
    return directory


class TestGuarded:
    """`guarded` passes a directory and values left alone, and names what changed."""

    def test_reading_is_allowed(self, plates: Path) -> None:
        """A block that only reads ends quietly, and leaves the files writable again."""
        with guarded(plates, {"wood": 1}):
            assert (plates / "plates" / "wash.webp").read_text() == "wash"
        (plates / "track.gpx").write_text("another")

    def test_the_files_are_read_only_inside(self, plates: Path) -> None:
        """No file has a write bit while it is shared, so an ordinary user's write is refused."""
        with guarded(plates):
            modes = [stat.S_IMODE(p.stat().st_mode) for p in plates.rglob("*") if p.is_file()]
        assert modes == [0o444, 0o444]

    def test_a_changed_file_is_named(self, plates: Path) -> None:
        """A file overwritten in spite of its mode, as root can, raises with its path."""
        wash = plates / "plates" / "wash.webp"
        with pytest.raises(SharedPaintChangedError, match=r"plates/wash\.webp$"), guarded(plates):
            wash.chmod(0o644)
            wash.write_text("wish")

    def test_a_file_added_or_removed_is_named(self, plates: Path) -> None:
        """A nib plate written beside the plates, and a plate deleted, are both changes."""
        with pytest.raises(SharedPaintChangedError, match=r"plates/nib\.webp, track\.gpx"):  # noqa: SIM117
            with guarded(plates):
                (plates / "plates" / "nib.webp").write_text("nib")
                (plates / "track.gpx").unlink()

    def test_a_changed_value_raises(self, plates: Path) -> None:
        """A mapping inside a shared value that a test adds to is a change."""
        cover = {"wood": 1}
        with pytest.raises(SharedPaintChangedError, match="basemap"), guarded(plates, cover):
            cover["meadow"] = 2


@pytest.mark.golden
class TestCopies:
    """What a test is handed is its own to write to."""

    def test_the_copied_plates_are_writable_and_apart(
        self, default_paint: DefaultPaint, tmp_path: Path
    ) -> None:
        """Overwriting a copied plate leaves the next copy as it was painted."""
        first = default_paint.painted_in(tmp_path / "first").plates
        painted = first.paths["wash"].read_bytes()
        first.paths["wash"].write_bytes(b"")
        second = default_paint.painted_in(tmp_path / "second").plates
        assert second.paths["wash"].read_bytes() == painted
        assert second.directory == tmp_path / "second"
