"""The 110 colours of Werner's Nomenclature, mixed again and laid out by family, after Patrick Syme, 1821.

Syme gave each colour a number, a name and a painted swatch, and said where to look for it: on an animal, in a
vegetable, in a mineral. Here each swatch is a wash of at most three paints, matched to what Syme's own looks
like in a scan of one copy, and each family hangs as a column as long as it is. In the paper left over one colour, the
fifty-first, is shown as he meant all of them to be used.

The names, the examples and the measured colours are in `data/nature/werner.json`; `natural-history.toml` says where
they are from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/werner_colours.py out/`; it writes `out/werner-colours.png`.
"""

import dataclasses
import json
from pathlib import Path

import numpy as np
from egg_kit import Shell
from egg_table import EGGS
from nature_kit import Patch, Plate, mixed, paint, soft_noise, write
from painting_kit import paint_from_command
from werner_mixtures import Mixture, Swatch, mixtures, swatches
from werner_specimens import Prism, beryl, rose_leaf, thrush_egg

from pyntpot.ink import Colour, PaperStyle, Pen, WashOptions, rgb, ruled, save_image, wash
from pyntpot.letters import ENGRAVED, PENCILLED, Setting, paragraph

#: The picture's width and height in pixels.
SIZE, HIGH = 3640, 3000
SEED = 1821
DATA = Path(__file__).parent / "data" / "nature"
#: The ten families, each with the number of its last colour.
FAMILIES = (
    ("WHITES.", 8),
    ("GREYS.", 16),
    ("BLACKS.", 23),
    ("BLUES.", 34),
    ("PURPLES.", 45),
    ("GREENS.", 61),
    ("YELLOWS.", 75),
    ("ORANGE.", 81),
    ("REDS.", 99),
    ("BROWNS.", 110),
)
#: Where the first swatch is, how far the next column and the next row are, and how large a swatch is.
LEFT, TOP, ACROSS, DOWN = 214.0, 404.0, 322.0, 136.0
WIDE, DEEP = 186.0, 78.0
#: The colour shown at large, and how many pixels an inch of the egg is.
SHOWN, INCH = 51, 310.0
TITLE = "WERNER'S NOMENCLATURE OF COLOURS."
NOTE = (
    "The hundred and ten colours of Patrick Syme's second edition, Edinburgh, 1821, each mixed again from three paints or fewer "
    "to match his painter's swatch in one surviving copy."
)
PAPER_HEX = "#efe5d1"
PAPER = PaperStyle(
    paper_hex=Colour(PAPER_HEX),
    paper_tooth=0.08,
    paper_foxing=0.10,
    paper_worn=0.10,
    paper_vignette=0.03,
)
WASH = WashOptions(wobble=2.4, dry=1.3, rim_px=4.0, gran=0.24, uneven=0.30, tooth=0.40)
#: The strength a wash is laid at, which a mixture's own strengths are parts of.
BODY = 0.74
LEAD = "#4a4a4c"


def _touch(x: float, y: float, w: float, h: float, rng: np.random.Generator) -> np.ndarray:
    """The outline a flat brush leaves in three strokes from the left: square where it starts, uneven where it lifts."""
    rows = np.linspace(0, 1, 13)
    start = x + rng.normal(0, 1.8, 13) + 5 * (2 * rows - 1) ** 4
    lift = np.repeat(rng.normal(0, 5.5, 3), 5)[:13]
    end = x + w + lift + rng.normal(0, 2.0, 13) - 7 * (2 * rows - 1) ** 4
    along = np.linspace(0.04, 0.96, 24)
    tilt = rng.normal(0, 2.4)
    top = y + tilt * along + np.cumsum(rng.normal(0, 0.55, 24)) + rng.normal(0, 1.6)
    foot = y + h + tilt * along + np.cumsum(rng.normal(0, 0.55, 24)) + rng.normal(0, 1.6)
    return np.concatenate(
        [
            np.stack([x + w * along, top], 1),
            np.stack([end, y + h * rows], 1),
            np.stack([x + w * along, foot], 1)[::-1],
            np.stack([start, y + h * rows], 1)[::-1],
        ]
    )


def swatch(patch: Patch, ring: np.ndarray, mix: Mixture, rng: np.random.Generator) -> None:
    """One wash of a mixture, drawn to one end by the way the board was tipped."""
    x, _ = patch.grid()
    low, high = ring[:, 0].min(), ring[:, 0].max()
    tipped = rng.uniform(-0.12, 0.16) * (2 * (x - low) / (high - low) - 1)
    body = BODY * (1 + tipped + 0.10 * soft_noise(patch, 60, int(rng.integers(1 << 30))))
    laid = wash(
        patch.filled([ring]), patch.sheet, body=body.astype(np.float32), pool=0.32, options=WASH
    )
    patch.glaze(mixed(laid / BODY, mix))


def place(no: int) -> tuple[float, float]:
    """Where a colour's swatch is: its family's column, and its place down it."""
    first = 1
    for column, (_, last) in enumerate(FAMILIES):
        if no <= last:
            return LEFT + ACROSS * column, TOP + DOWN * (no - first)
        first = last + 1
    raise ValueError(f"there are 110 colours, and no {no}")


def charted(plate: Plate, wanted: list[Swatch], mixes: list[Mixture]) -> list[Setting]:
    """Every swatch in its pencilled box, with the words that go to it."""
    rng = np.random.default_rng(SEED)
    boxes: list[np.ndarray] = []
    words: list[Setting] = []
    for one, mix in zip(wanted, mixes, strict=True):
        x, y = place(one.no)
        patch = plate.patch(x - 30, y - 30, x + WIDE + 30, y + DEEP + 30)
        # No two fill their box alike: some run over it, and some stop short.
        wide, deep = WIDE * rng.uniform(0.88, 1.08), DEEP * rng.uniform(0.84, 1.12)
        off = rng.normal(0, 3.5, 2)
        ring = _touch(x + off[0], y + off[1] + (DEEP - deep) / 2, wide, deep, rng)
        swatch(patch, ring, mix, rng)
        over = rng.uniform(2, 13, 8)
        low, right, foot = y - 5, x + WIDE + 5, y + DEEP + 5
        boxes += [
            np.array([[x - 5 - over[0], low], [right + over[1], low]]),
            np.array([[x - 5 - over[2], foot], [right + over[3], foot]]),
            np.array([[x - 5, low - over[4]], [x - 5, foot + over[5]]]),
            np.array([[right, low - over[6]], [right, foot + over[7]]]),
        ]
        number = Setting(
            str(one.no), 26, anchor=(x - 18, y + 26), align="end", face="engraver-roman"
        )
        name = Setting(one.name, 27, anchor=(x - 5, y + DEEP + 33), face="engraver-italic")
        words += [number, name]
    x, y = place(SHOWN)
    turn = np.linspace(0.4, 2 * np.pi + 0.9, 90)
    swell = 1 + 0.05 * np.sin(2 * turn + 1) + 0.035 * (turn - 3)
    loop = np.stack(
        [
            x + WIDE / 2 - 14 + (WIDE / 2 + 46) * swell * np.cos(turn),
            y + 54 + 72 * swell * np.sin(turn),
        ],
        1,
    )
    whole = plate.whole()
    ringed = whole.inked([loop], Pen.pencil(3.0), seed=SEED + 9)
    whole.glaze([paint(ringed * 0.8, LEAD)])
    pencil = whole.inked(ruled(boxes, seed=SEED), Pen.pencil(1.7), seed=SEED)
    whole.glaze([paint(pencil * 0.42, LEAD)])
    return words


def shown(plate: Plate, mix: Mixture) -> list[Setting]:
    """The fifty-first at large: a broad wash of it, and the three things that are that colour."""
    rng = np.random.default_rng(SEED + 1)
    x, y, w, h = 214.0, 1640.0, 430.0, 250.0
    patch = plate.patch(x - 40, y - 40, x + w + 40, y + h + 40)
    swatch(patch, _touch(x, y, w, h, rng), mix, rng)
    t = np.linspace(0, 1, 60)[:, None]
    ends = np.array([(270.0, 2800.0), (610.0, 2700.0), (890.0, 2310.0)])
    stalk = ends[0] * (1 - t) ** 2 + 2 * ends[1] * t * (1 - t) + ends[2] * t**2
    rose_leaf(plate, stalk, mix, SEED + 2)
    sizes = json.loads((DATA / "eggs.json").read_text(encoding="utf-8"))
    length, breadth = next(
        (row["length_in"], row["breadth_in"]) for row in sizes if row["bird"] == "Song-thrush"
    )
    thrush = next(egg for egg in EGGS if egg.bird == "Song-thrush")
    shell = Shell(
        x=1500,
        y=2095,
        length=length * INCH,
        breadth=breadth * INCH,
        blunt=thrush.blunt,
        oblong=0,
        turn_deg=-24,
    )
    thrush_egg(plate, shell, thrush.marks[0], mix, SEED + 3)
    beryl(plate, Prism(1420, 2480, 62, 74, 300, 14), mix, SEED + 4)
    row = json.loads((DATA / "werner.json").read_text(encoding="utf-8"))[SHOWN - 1]
    said = (
        (f"No. {SHOWN}, {row['name']}", 60, 214, 1600),
        (row["animal"], 42, 1340, 2336),
        (row["vegetable"], 42, 610, 2892),
        (row["mineral"], 42, 1606, 2700),
    )
    return [
        Setting(text.replace(" ", "  "), size, anchor=(left, base), face="notebook-cursive")
        for text, size, left, base in said
    ]


def lettered() -> list[Setting]:
    """The title, what the plate is, and each family's name at the head of its column."""
    face = "engraver-roman"
    heads, first = [], 1
    for name, last in FAMILIES:
        x, _ = place(first)
        heads.append(Setting(name, 30, anchor=(x - 5, TOP - 40), tracking=0.14, face=face))
        first = last + 1
    title = Setting(TITLE, 66, anchor=(LEFT - 5, 190), tracking=0.10, face=face)
    note = Setting(NOTE, 30, anchor=(LEFT - 5, 252), face="engraver-italic")
    return [title, *paragraph(note, 3200), *heads]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Mix the colours, lay them out, and paint the three things beside them."""
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    wanted = swatches(DATA / "werner.json")
    mixes = [mix for mix, _ in mixtures(wanted, PAPER, np.asarray(rgb(PAPER_HEX)))]
    words = charted(plate, wanted, mixes)
    said = shown(plate, mixes[SHOWN - 1])
    write(plate, [*lettered(), *words], ENGRAVED, seed=SEED)
    write(plate, said, dataclasses.replace(PENCILLED, strength=0.95), seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "werner-colours.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
