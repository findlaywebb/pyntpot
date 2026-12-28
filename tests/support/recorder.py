"""Paint a gallery picture as its script does, and keep the sheet as it stood after each painting call.

`record` runs the script in a process of its own, because every public function of `pyntpot.ink` and
`pyntpot.letters` is wrapped there before the script is imported. A call that returns a whole sheet of
colour is a stage, named for the function. A stack laid by one `composite` is a stage a layer, where the
layers laid singly come to the same sheet. A chart lays its ink and its words itself, after its colour:
`ChartLayers.composited` is watched too, and each of those is a stage on the same condition, named
`ChartLayers.ink` or `ChartLayers.words`. A script that paints a patch at a time changes one sheet in
place: that sheet is found through the patch, and looked at again before the next call.

Key types: `Recorded`, the finished picture and its `Stage`s. At most `MOST_STAGES` are kept, those that
changed the sheet most, with the first and the last.

It changes no pixel of the picture and no script. It does not cut tiles or decide whether a picture has
enough stages to show, and it does not see a sheet with a side of `_WHOLE_PX` or less, or what a script
lays on one by its own arithmetic.
"""

import functools
import inspect
import json
import logging
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np
from PIL import Image

import pyntpot.ink
import pyntpot.letters

if TYPE_CHECKING:
    from pyntpot.charts import ChartLayers

from support import REPO_ROOT
from support.examples import run_script

#: The most stages a picture keeps.
MOST_STAGES = 14
#: The width of a stage, in pixels; a narrower sheet is not enlarged.
STAGE_PX = 1400
_STAGE_QUALITY = 80
#: A sheet has more than this many pixels each way; anything smaller is a patch or a field.
_WHOLE_PX = 600
#: The least a sheet moves, in mean levels of 255, to be another stage.
_MOVED = 0.004
#: The most layers one call may lay and still be taken apart.
_MOST_LAYERS = 16
#: The mean difference, where white is 1, up to which layers laid singly come to the same sheet.
_SAME_SHEET = 0.003
#: What a child leaves for its parent to read.
_LOG = "recorded.json"


class Stage(NamedTuple):
    """The sheet after one call: the function that laid it, and the file that shows it."""

    function: str
    file: Path


class Recorded(NamedTuple):
    """A recorded paint: the picture the script wrote, and its stages in order."""

    sheet: Path
    stages: list[Stage]


def record(script: Path, out: Path) -> Recorded:
    """Paint a script at its own size in a process of its own, keeping its stages.

    Args:
        script: The picture's script.
        out: An empty directory, or none yet, that the picture and the stages are written into.

    Returns:
        The picture and its stages, which may be fewer than are worth showing.

    Raises:
        RuntimeError: When the script does not paint; what it said is on the standard error.
    """
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "support.recorder", str(script.resolve()), str(out)]
    done = subprocess.run(command, cwd=REPO_ROOT / "tests", check=False)
    if done.returncode:
        raise RuntimeError(f"{script.name} ended with exit code {done.returncode}")
    held = json.loads((out / _LOG).read_text(encoding="utf-8"))
    stages = [Stage(function, out / file) for function, file in held["stages"]]
    return Recorded(Path(held["sheet"]), stages)


@dataclass
class _Frame:
    """A stage as it is held while the script runs: `moved` is how far it is from the one before."""

    function: str
    size: tuple[int, int]
    image: Image.Image
    moved: float


def _whole(value: object) -> bool:
    """Return whether a value is a whole sheet of colour."""
    if not isinstance(value, np.ndarray) or value.ndim != 3 or value.shape[2] != 3:
        return False
    return bool(min(value.shape[:2]) > _WHOLE_PX)


def _small(value: np.ndarray) -> Image.Image:
    """Return a copy of a sheet at a stage's width."""
    high, wide = value.shape[:2]
    image = Image.fromarray((np.clip(value, 0, 1) * 255 + 0.5).astype(np.uint8))
    across = min(STAGE_PX, wide)
    size = (across, round(high * across / wide))
    return image.resize(size, Image.Resampling.BOX, reducing_gap=2)


class _Recorder:
    """The frames of one script's paint, and the sheet it is painting in place."""

    def __init__(self, compose: Callable[..., np.ndarray]) -> None:
        self.frames: list[_Frame] = []
        self._compose = compose
        self._sheet: np.ndarray | None = None
        self._thin: np.ndarray | None = None
        self._by = ""

    def note(self, function: str, value: object) -> None:
        """Keep a whole sheet if it differs from the last kept one of its size."""
        if not isinstance(value, np.ndarray) or not _whole(value):
            return
        size = (value.shape[1], value.shape[0])
        image, moved = _small(value), 255.0
        last = next((each for each in reversed(self.frames) if each.size == size), None)
        if last is not None:
            now = np.asarray(image, np.int16)
            moved = float(np.abs(now - np.asarray(last.image, np.int16)).mean())
        if moved > _MOVED:
            self.frames.append(_Frame(function, size, image, moved))

    def look_again(self) -> None:
        """Keep the sheet painted in place, if it has changed enough since it was last looked at."""
        if self._sheet is None or not self._by:
            return
        thin = self._sheet[::12, ::12].copy()
        # The bar rises as frames are kept, so a picture of a thousand patches is not a thousand stages.
        bar = 0.12 * (1 + len(self.frames) / 25)
        if self._thin is None or float(np.abs(thin - self._thin).mean()) * 255 > bar:
            self._thin = thin
            self.note(self._by, self._sheet)

    def composed(self, layers: list[Any], base: np.ndarray, style: object, out: np.ndarray) -> None:
        """Keep what a `composite` left: a sheet, a layer at a time where that is the same, or a patch's sheet."""
        if not _whole(out):
            owner = base.base
            if isinstance(owner, np.ndarray) and _whole(owner):
                if self._sheet is not owner:
                    self._sheet, self._thin = owner, None
                self._by = "composite"
            return
        if 1 < len(layers) <= _MOST_LAYERS:
            kept, held = list(self.frames), base
            for layer in layers:
                held = self._compose([layer], held, style)
                self.note("composite", held)
            if float(np.abs(held - out).mean()) < _SAME_SHEET:
                return
            self.frames[:] = kept
        self.note("composite", out)

    def charted(
        self, composited: Callable[["ChartLayers"], np.ndarray]
    ) -> Callable[["ChartLayers"], np.ndarray]:
        """Return `ChartLayers.composited` watched: its ink and its words are stages too."""

        @functools.wraps(composited)
        def call(layers: "ChartLayers") -> np.ndarray:
            out = composited(layers)
            if not _whole(out):
                return out
            # The colours are glazed again by the unwatched call: they are stages already.
            held = self._compose(layers.colour, layers.paper, layers.style)
            kept = list(self.frames)
            for function, group in (
                ("ChartLayers.ink", layers.ink),
                ("ChartLayers.words", layers.words),
            ):
                for density, colour in group:
                    held += (colour - held) * density[..., None]
                    self.note(function, held)
            if float(np.abs(np.clip(held, 0, 1) - out).mean()) >= _SAME_SHEET:
                self.frames[:] = kept
                self.note("ChartLayers.composited", out)
            return out

        return call

    def wrapped(self, name: str, function: Callable[..., Any]) -> Callable[..., Any]:
        """Return a function that does what `function` does and is watched."""

        @functools.wraps(function)
        def call(*args: Any, **kwargs: Any) -> Any:
            self.look_again()
            out = function(*args, **kwargs)
            if name == "composite":
                rest = ("layers", "base", "style")[len(args) :]
                self.composed(*args, *(kwargs[each] for each in rest), out=out)
            else:
                self.note(name, out)
            return out

        return call

    def watch(self, module: ModuleType) -> None:
        """Wrap every public function of a package."""
        for name in module.__all__:
            function = getattr(module, name)
            if inspect.isfunction(function):
                setattr(module, name, self.wrapped(name, function))

    def kept(self, size: tuple[int, int]) -> list[_Frame]:
        """Return the frames of the picture's own size, at most `MOST_STAGES` of them.

        The one that changed the sheet least goes first, and its change counts for the one after it.
        """
        frames = [each for each in self.frames if each.size == size]
        while len(frames) > MOST_STAGES:
            weakest = min(
                range(1, len(frames) - 1),
                key=lambda n: frames[n].moved + frames[n + 1].moved * 0.01,
            )
            gone = frames.pop(weakest)
            frames[weakest].moved += gone.moved
        return frames


def _paint(script: Path, out: Path) -> None:
    """Run a script under watch and leave its stages and `_LOG` in `out`."""
    recorder = _Recorder(pyntpot.ink.composite)
    for module in (pyntpot.ink, pyntpot.letters):
        recorder.watch(module)
    # Only now: a chart takes its functions from those two as it is imported, and has to get the watched ones.
    from pyntpot.charts import ChartLayers  # noqa: PLC0415

    chart: Any = ChartLayers  # a method put in its place has no type that ty will take
    chart.composited = recorder.charted(ChartLayers.composited)
    sheet = run_script(script, out / "sheet")
    with Image.open(sheet) as opened:
        size = opened.size
    (out / "stages").mkdir(exist_ok=True)
    stages = []
    for number, frame in enumerate(recorder.kept(size)):
        file = f"stages/{number:02d}.webp"
        frame.image.save(out / file, quality=_STAGE_QUALITY, method=5)
        stages.append((frame.function, file))
    held = {"sheet": str(sheet.resolve()), "stages": stages}
    (out / _LOG).write_text(json.dumps(held), encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    _paint(Path(sys.argv[1]), Path(sys.argv[2]))
