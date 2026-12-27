"""A spread of a field notebook: the wild daffodil, with Dorothy Wordsworth's words, and the swift, with Gilbert White's.

How far each study was taken is what the page is about. One daffodil is finished in colour, the next is in pencil line, and the third was
given up after a few strokes; one swift is shaded, two are outlines and the rest are specks. The colours that were mixed for them are tried
beside them. A leaf of dog rose is pressed on the right, and has left its print across the fold; and a cup has been stood on the page.

The drawings are `data/nature/notebook.svg` and one leaf of `dog-rose.svg`, our own; the words are cut from `data/nature/texts.json`.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/field_notebook.py out/`; it writes `out/field-notebook.png`.
"""

import dataclasses
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from form_kit import as_one_wash, crescent, has_edge, weakened, with_lines
from nature_kit import Patch, Plate, paint, soft_noise, write
from painting_kit import paint_from_command

from pyntpot.ink import (
    Colour,
    Handling,
    Looseness,
    PaperStyle,
    Pen,
    PigmentLayer,
    Recipe,
    Selector,
    Shape,
    Sheet,
    WashOptions,
    blurred,
    drawing_layers,
    misfit,
    placed,
    ramp,
    read_svg,
    save_image,
    select,
    tint,
    wash,
)
from pyntpot.letters import PENCILLED, PENNED, Setting, paragraph

SIZE, HIGH = 3400, 2340
SEED = 1802
DATA = Path(__file__).parent / "data" / "nature"
#: How many pixels a millimetre of the notebook's drawing is, and of the rose's, and how large those sheets are.
UNIT, LEAF_UNIT = 10, 12
SHEET, LEAF_SHEET = (300, 200), (216, 296)
#: The pages: their left and right edges, their top and foot, and the fold between them.
PAGES = (84.0, 3316.0)
TOP, FOOT = 74.0, 2262.0
FOLD = 1704.0
PAPER = PaperStyle(
    paper_hex=Colour("#ece2cb"),
    paper_edge="aged",
    paper_vignette=0.0,
    paper_pulp=0.10,
    paper_foxing=0.03,
    paper_worn=0.0,
)
INK = "#4b3320"
GRAPHITE = "#4a4a4c"
#: A warm yellow that has no name in the box: what the old colourmen sold as gamboge.
GAMBOGE = "#e9b322"
WET = WashOptions(wobble=1.4, dry=0.5, rim_px=3.4, gran=0.34, uneven=0.45, tooth=0.35)
#: What was mixed for each thing, each with the name it is tried under. The paint on the studies is these and no other.
MIXES: dict[str, tuple[str, dict[str, float]]] = {
    "petal": ("gamboge, thin", {GAMBOGE: 0.30}),
    "trumpet": ("gamboge + raw sienna", {GAMBOGE: 0.80, "raw_sienna": 0.22}),
    "leaf": ("sap green + ultramarine", {"sap_green": 0.55, "ultramarine": 0.26}),
    "sheath": ("yellow ochre", {"yellow_ochre": 0.42}),
    "bird": ("indigo + burnt sienna", {"indigo": 0.52, "burnt_sienna": 0.40}),
}
PARTS = {
    "petal": ".segment",
    "trumpet": ".wall, .mouth, .anther",
    "leaf": ".blade, .stalk, .ovary, .tube",
    "sheath": ".sheath",
    "bird": ".bird",
}
#: The words, by their first and last, so that they are the file's own; and how each is signed.
DAFFODILS = ("I never saw daffodils so beautiful.", "ever glancing, ever changing.")
SWIFTS = ("How strange is it that the swift,", "invariably!")
SIGNED = {
    "grasmere_daffodils": ("Dorothy Wordsworth,", "Grasmere journal, 15 April 1802"),
    "selborne_swifts": ("Gilbert White, Selborne,", "to Thomas Pennant, Letter X"),
}


def _tinted(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """A quick wash from a full brush: it misses the pencil, and leaves dry paper where the light falls."""
    laid = misfit(cover, miss_px=3.6, scale=sheet.scale, seed=seed)
    light = np.clip(crescent(cover, (1, 1), sheet) * 1.3 - 0.45, 0, 1)
    return wash(laid * (1 - 0.85 * light), sheet, body=strength, pool=strength * 0.40, options=WET)


def _shaded(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """The second wash, over the first when it had dried: only on the side away from the light, with a hard edge."""
    if not has_edge(cover):
        return np.zeros_like(cover)
    dark = ramp(crescent(cover, (-1, -1), sheet), 0.34, 0.46)
    return wash(
        misfit(dark, miss_px=2.0, scale=sheet.scale, seed=seed),
        sheet,
        body=strength,
        pool=strength * 0.3,
        options=WET,
    )


def _pencilled(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """Soft pencil rubbed to and fro on the shadow side."""
    tone = np.clip(1.15 * crescent(cover, (-1, -1), sheet) + 0.10 * cover, 0, 1) * strength
    return tint(tone.astype(np.float32), sheet, kind="crayon", grain_px=1.4, angle=0.95, seed=seed)


def _colours(fill: str) -> Recipe:
    """A pass of colour: the first wash or the second."""
    second = fill == "second"
    parts: dict[Selector, Handling] = {
        "*": Handling(
            fill=as_one_wash(_shaded if second else _tinted),
            stroke="none",
            body=0.62 if second else 1.0,
        )
    }
    for kind, picks in PARTS.items():
        parts[picks] = Handling(pigment=MIXES[kind][1])
    parts[".mouth"] = Handling(pigment={GAMBOGE: 0.8, "burnt_sienna": 0.34})
    parts[".far"] = Handling(body=0.8)
    return Recipe(parts=parts)


def _drawn(strength: float, *, shade: bool = False) -> Recipe:
    """Pencil: lines gone over twice where the eye was not sure, and if it is shaded, soft tone on the side away from the light."""
    hand = Looseness(
        sway_px=3.0, sway_cell_px=120, tremor_px=0.5, pull_px=210, ends_px=14, again=0.42
    )
    fine = Looseness(sway_px=1.6, sway_cell_px=60, ends_px=16)
    return Recipe(
        parts={
            "*": Handling(
                fill=as_one_wash(_pencilled) if shade else "wash",
                body=0.72 if shade else 0,
                pigment=GRAPHITE,
                ink=GRAPHITE,
                brush=Pen.pencil(2.3),
                width=strength,
                loose_line=hand,
            ),
            ".vein, .rib, .quill": Handling(brush=Pen.pencil(1.5), loose_line=fine),
            ".anther": Handling(loose_line=fine, width=0.7),
        }
    )


def _plumage() -> Recipe:
    """The feathers of the dark bird and its pale chin, stroke by stroke, picked out in a little body colour once it was dry."""
    return Recipe(
        parts={
            "*": Handling(fill="wash", body=0, stroke="none"),
            ".quill": Handling(
                stroke="ink",
                ink="#b39c84",
                brush=Pen.pointed(2.3),
                loose_line=Looseness(sway_px=2.0, sway_cell_px=70, ends_px=22),
            ),
        }
    )


def _lay(
    plate: Plate,
    shapes: Sequence[Shape],
    passes: Sequence[tuple[Recipe, bool, float]],
    seed: int,
    *,
    leaves_off: tuple[float, float] | None = None,
    covers: float | None = None,
) -> None:
    """Paint a figure in its passes, each a recipe, whether it needs the open lines, and how strong it is.

    `leaves_off` is where down the page the hand slackened and where it stopped, for a study that was not carried through. `covers` is how much
    a layer of body colour hides.
    """
    ring = (
        np.concatenate([np.asarray(line, float) for shape in shapes for line in shape.lines])
        / plate.sheet.scale
    )
    (left, top), (right, foot) = ring.min(0), ring.max(0)
    patch = plate.patch(left - 12, top - 12, right + 12, foot + 12)
    mine = placed(shapes, to=(-float(patch.columns.start), -float(patch.rows.start)))
    clouds = np.clip(1 + 0.18 * soft_noise(patch, 130, seed), 0.6, 1.4)
    if leaves_off is not None:
        clouds = clouds * ramp(
            patch.grid()[1] + 24 * soft_noise(patch, 60, seed), *leaves_off[::-1]
        )
    for recipe, lines, strength in passes:
        things = with_lines(mine, OPEN if lines else ())
        patch.glaze(
            [
                weakened(layer, strength * clouds, covers)
                for layer in drawing_layers(things, recipe, patch.sheet, seed=seed)
            ]
        )


OPEN = ("vein", "rib", "quill", "edge", "side", "mid")


def _book(plate: Plate) -> None:
    """The book lies open: its cloth cover, the edges of the leaves below, the two pages, the fold and its thread."""
    patch = plate.whole()
    x, y = patch.grid()
    wander = 1.6 * soft_noise(patch, 160, SEED)
    inside = (
        np.minimum(np.minimum(x - PAGES[0], PAGES[1] - x), np.minimum(y - TOP, FOOT - y)) + wander
    )
    round_off = np.hypot(np.clip(40 - (x - PAGES[0]), 0, 40), np.clip(40 - (FOOT - y), 0, 40))
    round_off = np.maximum(
        round_off, np.hypot(np.clip(40 - (PAGES[1] - x), 0, 40), np.clip(40 - (FOOT - y), 0, 40))
    )
    page = ramp(np.minimum(inside, 40 - round_off + 1), -0.7, 0.7)
    weave = (
        0.93 + 0.05 * np.sin(x * 1.05) * np.sin(y * 1.05) + 0.07 * soft_noise(patch, 300, SEED + 1)
    )
    patch.glaze([paint((1 - page) * np.clip(weave, 0, 1), "#38463d", 0.97)])
    _leaf_edges(patch, page, inside)
    off = x - FOLD - 3 * soft_noise(patch, 400, SEED + 3)
    dip = (
        0.40 * np.exp(-np.abs(off) / 26)
        + 0.15 * np.exp(-np.abs(off) / 120)
        + 0.07 * np.exp(-(((off - 210) / 150) ** 2))
    )
    patch.glaze(
        [paint(dip * page, "#6d5a45"), paint(np.exp(-((off / 2.2) ** 2)) * 0.85 * page, "#2c231b")]
    )
    patch.glaze(
        [
            paint(
                np.exp(-np.clip(inside, 0, None) / 60)
                * page
                * np.clip(0.13 + 0.10 * soft_noise(patch, 240, SEED + 4), 0, 1),
                "raw_sienna",
            )
        ]
    )
    threads = [
        np.array([[FOLD + 1, a], [FOLD - 1, (a + b) / 2], [FOLD + 1.5, b]])
        for a, b in ((330, 560), (1010, 1290), (1760, 1985))
    ]
    near = plate.patch(FOLD - 30, 300, FOLD + 30, 2020)
    near.glaze([paint(near.inked(threads, Pen.ruling(4.2), seed=1) * 0.95, "#e9dfc6", 0.92)])


#: How many leaves show below the open two at the sides: fewer than at the foot.
AT_THE_SIDES = 2


def _leaf_edges(patch: Patch, page: np.ndarray, inside: np.ndarray) -> None:
    """The leaves below the open two, seen as a few pen lines at the foot and the sides, and the shade they cast on the cloth."""
    rng = np.random.default_rng(SEED + 2)
    x, y = patch.grid()
    deep = np.where(y > FOOT, 17.0, np.where(y < TOP, 3.0, 9.0)) + 2.5 * soft_noise(
        patch, 420, SEED
    )
    under = ramp(-inside - deep, 0.7, -0.7) * (1 - page)
    fall = ramp(-inside - deep, 20, 0) * (1 - page) * (1 - under)
    lit = np.where((x > FOLD) | (y > FOOT), 0.62, 0.20)
    patch.glaze([paint(fall * lit, "#1b211c"), paint(under * 0.95, "#d8cbae", 0.95)])
    lines = []
    for n in range(4):
        out = 3.0 + 3.6 * n + rng.normal(0, 0.5)
        for a, b in ((PAGES[0] + 34, FOLD - 6), (FOLD + 7, PAGES[1] - 34)):
            across = np.linspace(a + rng.uniform(0, 60), b - rng.uniform(0, 40), 40)
            wave = np.cumsum(rng.normal(0, 0.16, 40))
            lines.append(np.stack([across, FOOT + out + wave], -1))
        if n < AT_THE_SIDES:
            down = np.linspace(TOP + rng.uniform(4, 50), FOOT - 30, 40)
            for edge, way in ((PAGES[0], -1), (PAGES[1], 1)):
                wave = np.cumsum(rng.normal(0, 0.16, 40))
                lines.append(np.stack([edge + way * out + wave, down], -1))
    drawn = patch.inked(lines, Pen.pointed(1.5), seed=SEED)
    patch.glaze([paint(drawn * under * 0.62, "#6b5638")])


def _ring(plate: Plate) -> None:
    """Where a cup was stood: a thin brown line that ran out on one side, a paler one inside it, and three drops."""
    x0, y0, radius = 2330.0, 1935.0, 212.0
    patch = plate.patch(x0 - 330, y0 - 300, x0 + 330, y0 + 300)
    x, y = patch.grid()
    round_, far = np.arctan2(y - y0, x - x0), np.hypot((x - x0) * 1.02, y - y0)
    far = far + 2.6 * soft_noise(patch, 70, SEED + 20) + 0.9 * soft_noise(patch, 14, SEED + 21)
    wet = np.clip(
        0.62 + 0.42 * np.cos(round_ - 2.3) + 0.30 * soft_noise(patch, 90, SEED + 22), 0.02, 1
    )
    line = np.exp(-(((far - radius) / np.where(far > radius, 2.0, 7.5)) ** 2))
    inner = 0.45 * np.exp(-(((far - radius + 17) / np.where(far > radius - 17, 7.0, 3.0)) ** 2))
    tone = np.maximum(line, inner) * wet * 0.52 + ramp(far, radius, radius - 5) * 0.028
    patch.glaze([paint(tone, "#7a4a22")])
    for dx, dy, wide in ((262, -118, 13), (290, -84, 6), (247, -150, 4)):
        spot = np.hypot(x - x0 - dx, y - y0 - dy) + 1.2 * soft_noise(patch, 12, SEED + dx)
        patch.glaze(
            [
                paint(
                    ramp(spot, wide, wide - 1.5) * (0.13 + 0.34 * ramp(spot, wide - 5, wide - 1)),
                    "#7a4a22",
                )
            ]
        )


def _pressed(plate: Plate, leaf: Sequence[Shape]) -> None:
    """A leaf of dog rose, pressed and gone brown, held by two slips of gummed paper; and the print it left across the fold."""
    scale = plate.sheet.scale
    lines = np.concatenate([np.asarray(line, float) for shape in leaf for line in shape.lines])
    middle = (lines.min(0) + lines.max(0)) / 2
    about = (float(middle[0]), float(middle[1]))
    here = placed(leaf, about=about, to=(LEAF_AT[0] * scale, LEAF_AT[1] * scale), turn_deg=-64)
    there = placed(
        leaf,
        about=about,
        to=((2 * FOLD - LEAF_AT[0]) * scale, LEAF_AT[1] * scale),
        scale=(-1, 1),
        turn_deg=64,
    )
    dry = {"#8b8a4e": 0.52, "burnt_sienna": 0.13}
    _lay(
        plate,
        there,
        [(_flat({"#8a7446": 0.17}, Looseness(sway_px=4, sway_cell_px=50)), False, 0.55)],
        SEED + 31,
    )
    _lay(
        plate,
        placed(here, to=(5 * scale, 7 * scale)),
        [(_flat({"#5a4a38": 0.30}, None), False, 0.8)],
        SEED + 32,
    )
    veins = Recipe(
        parts={
            "*": Handling(
                fill="wash",
                body=0,
                ink="#5a4526",
                brush=Pen.pointed(1.3),
                loose_line=Looseness(sway_px=1.0, ends_px=6),
            ),
            ".side": Handling(width=0.8),
        }
    )
    _lay(
        plate,
        here,
        [
            (_flat(dry, Looseness(sway_px=1.2, sway_cell_px=40)), False, 1.0),
            (_crisp(), True, 0.8),
            (veins, True, 0.75),
        ],
        SEED + 33,
    )
    for x, y, turn, long in (
        (LEAF_AT[0] - 262, LEAF_AT[1] + 105, 0.78, 72),
        (LEAF_AT[0] + 14, LEAF_AT[1] - 40, 0.55, 74),
    ):
        _slip(plate, (x, y), turn, long)


LEAF_AT = (2930.0, 1765.0)


def _flat(mix: Mapping[str, float], loose: Looseness | None) -> Recipe:
    """One flat wash of the whole leaf."""
    return Recipe(
        parts={
            "*": Handling(
                fill="wash",
                stroke="none",
                pigment=dict(mix),
                pool=0.3,
                grain=0.35,
                body=1.0,
                loose_colour=loose,
            )
        }
    )


def _crisp() -> Recipe:
    """The dried leaf's darker places, stroke by stroke along its veins."""
    return Recipe(
        parts={
            "*": Handling(fill="wash", body=0, stroke="none"),
            ".blade": Handling(
                fill="hatch",
                pigment="#5d5328",
                body=(0.52, 0.12),
                toward_deg=50,
                spacing_px=(3.0, 9.0),
                length_px=30,
                follow=".side",
                brush=Pen.pointed(1.2),
            ),
        }
    )


def _slip(plate: Plate, at: tuple[float, float], turn: float, long: float) -> None:
    """A slip of gummed paper, cut by eye and a little cockled."""
    rng = np.random.default_rng(int(at[0]))
    ring = np.array([[-long, -15], [long, -13], [long - 3, 16], [-long + 4, 14]]) + rng.normal(
        0, 1.8, (4, 2)
    )
    cos, sin = np.cos(turn), np.sin(turn)
    ring = ring @ np.array([[cos, sin], [-sin, cos]]) + at
    patch = plate.patch(at[0] - long - 20, at[1] - long, at[0] + long + 20, at[1] + long)
    cover = patch.filled([ring])
    patch.glaze(
        [
            paint(
                blurred(patch.filled([ring + np.array([3, 4])]), 2 * plate.sheet.scale)
                * (1 - cover)
                * 0.4,
                "#4a4036",
            )
        ]
    )
    patch.glaze([paint(cover * (0.88 + 0.05 * soft_noise(patch, 40, 3)), "#e6d8b4", 0.93)])
    rim = np.clip(cover - blurred(cover, 4 * plate.sheet.scale), 0, 1)
    patch.glaze([paint(rim * 0.4, "raw_sienna")])


def _swatches(
    plate: Plate, names: Sequence[str], at: tuple[float, float], seed: int
) -> list[Setting]:
    """The mixtures tried on the page, each a few strokes of the brush, strong at one end and let down with water, and its name."""
    x, y = at
    words = []
    for n, name in enumerate(names):
        down = y + n * 104
        patch = plate.patch(x - 20, down - 20, x + 190, down + 96)
        rng = np.random.default_rng(seed + n)
        ring = np.array(
            [[0, 6], [70, 0], [158, 5], [166, 38], [160, 68], [80, 74], [4, 68], [-5, 36]]
        ) + rng.normal(0, 3.2, (8, 2))
        cover = blurred(
            patch.filled([_rounded(ring + np.array([x, down]))]), 1.0 * plate.sheet.scale
        )
        across, _ = patch.grid()
        body = np.clip(1.08 - 0.62 * (across - x) / 166, 0.2, 1.1).astype(np.float32)
        said, mix = MIXES[name]
        dried = wash(cover, patch.sheet, body=body, pool=0.30, options=WET)
        layers: list[PigmentLayer] = [
            paint(dried * share, pigment) for pigment, share in mix.items()
        ]
        patch.glaze(layers)
        words.append(Setting(said, 27, anchor=(x + 196, down + 48), face="notebook-cursive"))
    return words


def _rounded(ring: np.ndarray) -> np.ndarray:
    """A ring with its corners taken off."""
    closed = np.concatenate([ring[-1:], ring, ring[:2]])
    s = np.linspace(1, len(ring) + 1, 60, endpoint=False)
    return np.stack([np.interp(s, np.arange(len(closed)), closed[:, k]) for k in (0, 1)], -1)


def _begun(plate: Plate) -> None:
    """The first lines of a study: the axes a flower was hung on, the oval of its trumpet, and a line rubbed out."""
    x, y = 1395.0, 470.0
    patch = plate.patch(x - 330, y - 300, x + 290, y + 420)
    a = np.linspace(-0.4, 2 * np.pi + 0.5, 60)
    oval = np.stack([x + 236 * np.cos(a), y + 222 * np.sin(a)], -1)
    small = np.stack([x + 66 + 96 * np.cos(a + 1), y + 44 + 76 * np.sin(a + 1)], -1)
    lines = [
        oval,
        small,
        np.array([[x - 290, y - 40], [x + 250, y + 44]]),
        np.array([[x + 26, y - 270], [x - 40, y + 262]]),
        np.array([[x - 20, y + 210], [x - 6, y + 390]]),
    ]
    patch.glaze([paint(patch.inked(lines, Pen.pencil(1.8), seed=5) * 0.42, GRAPHITE)])


def _words() -> tuple[list[Setting], list[Setting]]:
    """What is written in ink, which is quoted, and in pencil, which is only names."""
    texts = json.loads((DATA / "texts.json").read_text(encoding="utf-8"))
    ink: list[Setting] = []
    for name, ends, at, width in (
        ("grasmere_daffodils", DAFFODILS, (1115, 985), 520),
        ("selborne_swifts", SWIFTS, (1836, 1180), 640),
    ):
        said = texts[name]["text"]
        start, stop = said.index(ends[0]), said.index(ends[1]) + len(ends[1])
        pattern = Setting(said[start:stop], 41, anchor=at, face="quick-cursive")
        rows = paragraph(pattern, width, leading=1.34)
        ink += rows
        foot = at[1] + 41 * 1.34 * len(rows) + 12
        ink += [
            Setting(row, 27, anchor=(at[0] + 58, foot + 36 * n), face="notebook-cursive")
            for n, row in enumerate(SIGNED[name])
        ]
    pencil = [
        Setting("Wild daffodil", 66, anchor=(192, 206), face="quick-cursive"),
        Setting("Narcissus pseudonarcissus", 31, anchor=(204, 268), face="notebook-cursive"),
        Setting("Swift", 66, anchor=(1842, 206), face="quick-cursive"),
        Setting("Apus apus", 31, anchor=(1854, 268), face="notebook-cursive"),
        Setting("dog rose, pressed", 25, anchor=(2850, 2110), face="notebook-cursive"),
        Setting("not finished", 25, anchor=(1420, 800), face="notebook-cursive"),
    ]
    return ink, pencil


def _studies(plate: Plate) -> None:
    """The daffodils and the swifts, each taken as far as it was."""
    k = plate.sheet.scale
    drawing = read_svg(
        DATA / "notebook.svg", w=round(SHEET[0] * UNIT * k), h=round(SHEET[1] * UNIT * k)
    )
    line, faint = _drawn(1.0), _drawn(0.8)
    colour = [(_colours("first"), False, 1.0), (_colours("second"), False, 0.8)]
    stalk = placed(select(drawing, "#daffodil-line")[0], to=(-95 * k, 60 * k))
    _lay(plate, stalk, [(_drawn(1.0, shade=True), True, 0.55)], SEED + 90, leaves_off=(690, 900))
    flower = placed(select(drawing, "#daffodil")[0], to=(60 * k, 80 * k))
    _lay(
        plate,
        flower,
        [(line, True, 0.62), *colour, (faint, True, 0.45)],
        SEED,
        leaves_off=(1790, 1985),
    )
    todo: tuple[tuple[str, tuple[float, float], list[tuple[Recipe, bool, float]]], ...] = (
        ("daffodil-begun", (-110, -130), [(faint, False, 0.40)]),
        ("swift-turning", (870, -560), [(_drawn(1.0, shade=True), True, 0.62)]),
        ("swift-banking", (330, -225), [(line, False, 0.60)]),
    )
    for n, (name, (dx, dy), passes) in enumerate(todo):
        shapes = placed(select(drawing, f"#{name}")[0], to=(dx * k, dy * k))
        _lay(plate, shapes, passes, SEED + n)
    bird = placed(select(drawing, "#swift-under")[0], to=(205 * k, 50 * k))
    _lay(plate, bird, [(line, False, 0.6), *colour, (line, False, 0.6)], SEED + 5)
    _lay(plate, bird, [(_plumage(), True, 0.86)], SEED + 91, covers=0.80)
    speck = select(drawing, "#swift-far")[0]
    for n, (x, y, size, turn) in enumerate(
        (
            (3135, 1090, 0.62, 10),
            (3222, 1030, 0.46, 40),
            (3240, 1150, 0.34, -30),
            (3075, 1050, 0.38, 75),
        )
    ):
        shapes = placed(
            speck,
            about=(275 * UNIT * k, 105 * UNIT * k),
            to=(x * k, y * k),
            scale=size,
            turn_deg=turn,
        )
        _lay(plate, shapes, [(_colours("first"), False, 1.0)], SEED + 50 + n)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the spread."""
    scale = size / SIZE
    plate = Plate.blank(SIZE, HIGH, scale=scale, seed=SEED, style=PAPER)
    _book(plate)
    _begun(plate)
    _studies(plate)
    rose = read_svg(
        DATA / "dog-rose.svg",
        w=round(LEAF_SHEET[0] * LEAF_UNIT * scale),
        h=round(LEAF_SHEET[1] * LEAF_UNIT * scale),
    )
    leaf = select(rose, ".before")[0]
    _pressed(plate, leaf)
    names = _swatches(plate, ("petal", "trumpet", "leaf", "sheath"), (1096, 1790), SEED)
    names += _swatches(plate, ("bird",), (1850, 965), SEED + 9)
    ink, pencil = _words()
    write(plate, ink, dataclasses.replace(PENNED, ink=Colour(INK)), seed=SEED)
    write(plate, [*pencil, *names], PENCILLED, seed=SEED + 1)
    _ring(plate)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "field-notebook.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
