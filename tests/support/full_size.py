"""Paint the gallery's pictures at full size into `.gallery-painted/`: tiles, stages and a stamp.

`paint_missing` brings a folder up to date: it paints each picture that has no sheet there, or whose
`inputs_hash` or committed file has changed since, and removes the folders of pictures that are gone.
A picture is painted beside its folder and the two are swapped, so one that fails or is cut short keeps
what it had, and no folder reads as painted until it is whole (`support.painted` writes the stamp last).
A paint further from the committed picture's block means than the pin allows is a failure.

Key types: `Sources`, the repository the pictures are read from.

It does not write a page, a picture, a thumbnail or block means, and `inputs_hash` does not look at the
machine or at what a script reads and its entry does not name.
"""

import ast
import hashlib
import logging
import shutil
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from golden.make_docs_images import downsized
from PIL import Image

from support import REPO_ROOT
from support.block_means import PAINT_BOUND, furthest_block
from support.painted import (
    FEWEST_STAGES,
    TILE_PX,
    painted_from,
    read_full_size,
    stage_path,
    tile_path,
    write_stamp,
)
from support.pictures import (
    GALLERY_DIR,
    MEANS_DIR,
    PICTURES_DIR,
    Family,
    Picture,
    means_path,
    picture_path,
)
from support.recorder import record

logger = logging.getLogger(__name__)

_TILE_QUALITY = 82
#: The modules whose change changes what is in a painted folder.
_PAINTER = ("full_size.py", "painted.py", "recorder.py")
#: The endings of the folders a picture is painted in and put aside in.
_BESIDE, _ASIDE = ".new", ".old"


@dataclass(frozen=True)
class Sources:
    """The repository the pictures are read from: its root, and where their scripts are."""

    root: Path = REPO_ROOT
    scripts: Path = PICTURES_DIR

    def committed(self, family: Family, picture: Picture) -> bytes:
        """Return the bytes of a picture's committed file."""
        gallery = self.root / GALLERY_DIR.relative_to(REPO_ROOT)
        return (gallery / picture_path(family, picture)).read_bytes()

    def means(self, family: Family, picture: Picture) -> bytes:
        """Return the bytes of a picture's kept block means."""
        means = self.root / MEANS_DIR.relative_to(REPO_ROOT)
        return (means / means_path(family, picture)).read_bytes()


def _reached(script: Path) -> list[Path]:
    """Return a script and every helper beside it that it imports, however far along."""
    found, waiting = {script}, [script]
    while waiting:
        for node in ast.walk(ast.parse(waiting.pop().read_bytes())):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module is not None and not node.level:
                names = [node.module]
            else:
                continue
            for name in names:
                helper = script.parent / f"{name.partition('.')[0]}.py"
                if helper.is_file() and helper not in found:
                    found.add(helper)
                    waiting.append(helper)
    return sorted(found)


def inputs_hash(script: Path, reads: Sequence[str], root: Path = REPO_ROOT) -> str:
    """Return the hash of all that a picture's sheet is painted from.

    Args:
        script: The picture's script; its helpers are beside it and its data in `data/` there.
        reads: The data files its entry names, by their paths under `data/`.
        root: The repository, for `src/pyntpot` and `uv.lock`.
    """
    package = root / "src" / "pyntpot"
    files = [(f"script/{path.name}", path) for path in _reached(script)]
    files += [(f"data/{name}", script.parent / "data" / name) for name in sorted(reads)]
    files += [
        (path.relative_to(root).as_posix(), path)
        for path in sorted(package.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    ]
    files += [("uv.lock", root / "uv.lock")]
    files += [(f"painter/{name}", Path(__file__).parent / name) for name in _PAINTER]
    total = hashlib.sha256()
    for label, path in files:
        total.update(f"{label}\0{hashlib.sha256(path.read_bytes()).hexdigest()}\n".encode())
    return total.hexdigest()


def cut_tiles(sheet: Image.Image, folder: Path) -> None:
    """Write a sheet into `folder` as its tiles."""
    (folder / "tiles").mkdir(parents=True, exist_ok=True)
    wide, high = sheet.size
    for row, top in enumerate(range(0, high, TILE_PX)):
        for column, left in enumerate(range(0, wide, TILE_PX)):
            box = (left, top, min(left + TILE_PX, wide), min(top + TILE_PX, high))
            path = folder / tile_path(column, row)
            sheet.crop(box).save(path, quality=_TILE_QUALITY, method=4)


def _paint(
    script: Path, width: int, committed: tuple[bytes, bytes], inputs: str, into: Path
) -> None:
    """Paint a script into an empty folder, stamp last; `committed` is the picture and its means."""
    picture, kept = committed
    with tempfile.TemporaryDirectory() as work:
        recorded = record(script, Path(work))
        with Image.open(recorded.sheet) as opened:
            sheet = opened.convert("RGB")
        away = furthest_block(downsized(sheet, width), kept)
        if away > PAINT_BOUND:
            raise ValueError(f"the paint is not the committed picture: a block is {away:.1f} away")
        cut_tiles(sheet, into)
        stages = recorded.stages if len(recorded.stages) >= FEWEST_STAGES else []
        (into / "stages").mkdir()
        for number, stage in enumerate(stages):
            shutil.copyfile(stage.file, into / stage_path(number))
        names = tuple(stage.function for stage in stages)
        write_stamp(into, inputs, picture, sheet.size, names)


def _swap(new: Path, folder: Path) -> None:
    """Put a freshly painted folder in a picture's place."""
    aside = folder.with_name(f".{folder.name}{_ASIDE}")
    if folder.exists():
        folder.rename(aside)
    new.rename(folder)
    shutil.rmtree(aside, ignore_errors=True)


def _bring_up(family: Family, picture: Picture, into: Path, sources: Sources) -> bool:
    """Paint a picture if its folder is missing or stale; return whether it was painted."""
    folder = into / picture.name
    committed = sources.committed(family, picture)
    script = sources.scripts / f"{picture.script}.py"
    inputs = inputs_hash(script, picture.reads, sources.root)
    if painted_from(folder) == inputs and read_full_size(folder, committed) is not None:
        return False
    beside = into / f".{picture.name}{_BESIDE}"
    try:
        beside.mkdir()
        kept = sources.means(family, picture)
        _paint(script, picture.width, (committed, kept), inputs, beside)
        _swap(beside, folder)
    finally:
        shutil.rmtree(beside, ignore_errors=True)
    logger.info("%s: painted", picture.name)
    return True


def _sweep(into: Path, pictures: set[str]) -> None:
    """Remove the folders of pictures that are no more, and what a stopped paint left."""
    for folder in [path for path in into.iterdir() if path.is_dir()]:
        left_over = folder.name.startswith(".") and folder.name.endswith((_BESIDE, _ASIDE))
        gone = folder.name not in pictures and (folder / "stamp.json").is_file()
        if left_over or gone:
            logger.info("%s: removed", folder.name)
            shutil.rmtree(folder)


def paint_missing(
    held: Sequence[Family],
    into: Path,
    scripts: Sequence[str] = (),
    *,
    at_once: int = 1,
    tell: Path | None = None,
    sources: Sources | None = None,
) -> list[str]:
    """Paint what is missing or stale of the gallery at full size.

    Args:
        held: The families: every one, since a folder of a picture that none has is removed.
        into: The painted folder, there or not.
        scripts: The pictures to look at, by script; all of them when empty.
        at_once: How many are painted at the same time.
        tell: A file that gets the line `painted=true` when the first picture has been painted.
        sources: Where the pictures are read from; this repository unless given.

    Returns:
        The names of the pictures that did not paint, each also logged as an `::error::` line.
    """
    sources = sources or Sources()
    into.mkdir(parents=True, exist_ok=True)
    every = [(family, picture) for family in held for picture in family.pictures]
    _sweep(into, {picture.name for _, picture in every})
    failed: list[str] = []
    told = False
    pool = ThreadPoolExecutor(max_workers=at_once)
    try:
        waiting = {
            pool.submit(_bring_up, family, picture, into, sources): picture.name
            for family, picture in every
            if not scripts or picture.script in scripts
        }
        for done in as_completed(waiting):
            try:
                painted = done.result()
            except (OSError, RuntimeError, SyntaxError, ValueError) as exc:
                logger.error("::error::%s did not paint: %s", waiting[done], exc)  # noqa: TRY400
                failed.append(waiting[done])
                continue
            if painted and tell is not None and not told:
                with tell.open("a", encoding="utf-8") as file:
                    file.write("painted=true\n")
                told = True
    finally:
        pool.shutdown(cancel_futures=True)
    return sorted(failed)
