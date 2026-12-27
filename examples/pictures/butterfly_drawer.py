"""A cabinet drawer of nine British butterflies, set and pinned, and one place still empty.

The wings are drawings of our own, in `data/nature/butterflies.svg`: the right pair of each species, with its veins and
its markings. They are painted by a recipe, as a miniaturist paints: a wash of thick colour, fine strokes along the veins in a
darker one, and body colour laid over in strokes where the light catches the scales, always from the top left. The small tortoiseshell has
been through a winter, and shows it. They are all at one scale, by the span usual for the kind. The labels say when and
where each kind flies in Britain, and are no one's record of a capture.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/butterfly_drawer.py out/`; it writes `out/butterfly-drawer.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from butterfly_kit import Specimen, brush_shadow, paint_specimen
from nature_kit import Patch, Plate, paint, soft_noise, write
from painting_kit import paint_from_command

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    ramp,
    read_svg,
    save_image,
    select,
    wash,
)
from pyntpot.letters import PENNED, Setting, measure_setting

#: The picture's width and height in pixels, how many pixels a millimetre of butterfly is, and how wide the wood is.
SIZE, HIGH = 3200, 2600
MM = 11.4
WOOD = 128.0
SEED = 71
DATA = Path(__file__).parent / "data" / "nature" / "butterflies.svg"
#: Pixels to a hundredth of a forewing the drawing is read at, and how its species stand on its sheet.
UNIT, CELL, HOME, ACROSS = 4, (110, 155), (5, 72), 3
#: The paper the drawer is lined with, and what the labels are cut from.
LINING = PaperStyle(
    paper_hex=Colour("#e9e0cb"),
    paper_tooth=0.07,
    paper_foxing=0.0,
    paper_worn=0.0,
    paper_vignette=0.0,
)
INK = "#3b2a1c"


@dataclasses.dataclass(frozen=True, kw_only=True)
class Label:
    """What is written under a butterfly, and where the slip lies."""

    name: str
    latin: str
    flies: str
    at: tuple[float, float]
    turn: float


FURS = {
    "brown": ("#33261f", "#7a5a3e", "#b0906a"),
    "black": ("#241d1b", "#4a3a30", "#8a745e"),
    "pale": ("#5a5038", "#b5a76a", "#ece2b4"),
    "grey": ("#4a4644", "#8c8880", "#dcd8ce"),
    "blue": ("#4a4f66", "#8892b8", "#d3dbea"),
}
DRAWN = (
    "swallowtail",
    "peacock",
    "red-admiral",
    "brimstone",
    "marbled-white",
    "small-tortoiseshell",
    "orange-tip",
    "common-blue",
    "small-copper",
)
SPECIMENS = (
    Specimen(
        name="swallowtail",
        at=(700, 610),
        span=82 * MM,
        turn=-2.4,
        raised=(2.5, 0.0, -1.5, 1.0),
        fur=FURS["pale"],
        seed=3,
    ),
    Specimen(
        name="peacock",
        at=(1690, 570),
        span=66 * MM,
        turn=1.8,
        raised=(0.5, 3.5, 2.0, -3.0),
        fur=FURS["brown"],
        seed=8,
    ),
    Specimen(
        name="red-admiral",
        at=(2590, 600),
        span=68 * MM,
        turn=-1.0,
        raised=(-2.5, -1.0, -3.0, 1.5),
        fur=FURS["black"],
        seed=5,
    ),
    Specimen(
        name="brimstone",
        at=(600, 1450),
        span=59 * MM,
        turn=3.0,
        raised=(1.5, -2.5, 0.0, -4.0),
        fur=FURS["pale"],
        seed=13,
    ),
    Specimen(
        name="marbled-white",
        at=(1390, 1370),
        span=54 * MM,
        turn=-6.0,
        raised=(0.0, 3.0, -2.5, 0.5),
        fur=FURS["grey"],
        seed=6,
    ),
    Specimen(
        name="small-tortoiseshell",
        at=(2090, 1410),
        span=51 * MM,
        turn=2.4,
        raised=(1.0, -10.0, -1.0, -7.0),
        fur=FURS["brown"],
        bites=4,
        seed=9,
    ),
    Specimen(
        name="small-copper",
        at=(2720, 1375),
        span=32 * MM,
        turn=-3.2,
        raised=(4.5, 1.5, 1.0, -2.0),
        fur=FURS["brown"],
        seed=4,
    ),
    Specimen(
        name="orange-tip",
        at=(545, 2090),
        span=46 * MM,
        turn=1.4,
        raised=(-4.0, -1.5, -3.5, 1.0),
        fur=FURS["grey"],
        seed=2,
    ),
    Specimen(
        name="common-blue",
        at=(1270, 2055),
        span=35 * MM,
        turn=4.0,
        raised=(2.0, 6.0, 3.0, 0.0),
        fur=FURS["blue"],
        seed=7,
    ),
)
LABELS = (
    Label(
        name="Swallowtail",
        latin="Papilio machaon",
        flies="June, the fens",
        at=(905, 1062),
        turn=-1.0,
    ),
    Label(name="Peacock", latin="Aglais io", flies="August, gardens", at=(1700, 985), turn=0.8),
    Label(
        name="Red Admiral",
        latin="Vanessa atalanta",
        flies="September, on ivy",
        at=(2600, 1010),
        turn=-0.5,
    ),
    Label(
        name="Brimstone",
        latin="Gonepteryx rhamni",
        flies="March, wood edges",
        at=(585, 1782),
        turn=1.3,
    ),
    Label(
        name="Marbled White",
        latin="Melanargia galathea",
        flies="July, chalk grass",
        at=(1400, 1680),
        turn=-1.6,
    ),
    Label(
        name="Small Tortoiseshell",
        latin="Aglais urticae",
        flies="April, after wintering",
        at=(2080, 1712),
        turn=0.6,
    ),
    Label(
        name="Small Copper",
        latin="Lycaena phlaeas",
        flies="August, heaths",
        at=(2730, 1610),
        turn=-2.0,
    ),
    Label(
        name="Orange-tip",
        latin="Anthocharis cardamines",
        flies="May, damp meadows",
        at=(560, 2352),
        turn=-0.7,
    ),
    Label(
        name="Common Blue",
        latin="Polyommatus icarus",
        flies="June, short turf",
        at=(1265, 2290),
        turn=1.5,
    ),
    Label(
        name="Purple Emperor",
        latin="Apatura iris",
        flies="July, oak woods. Wanted",
        at=(2180, 2325),
        turn=-1.2,
    ),
)
#: A speck of foxing this wide or wider has soaked in, and is soft.
SPOT = 3.0
#: The pin that waits for the last of them.
EMPTY = (2180.0, 2090.0)


def _wood(plate: Plate) -> None:
    """The drawer's four sides: a mahogany board each, mitred, its grain running the way it lies."""
    corners = np.array([[0, 0], [SIZE, 0], [SIZE, HIGH], [0, HIGH]], float)
    inner = np.array(
        [[WOOD, WOOD], [SIZE - WOOD, WOOD], [SIZE - WOOD, HIGH - WOOD], [WOOD, HIGH - WOOD]], float
    )
    lit = (0.86, 1.0, 0.92, 0.80)
    for n in range(4):
        m = (n + 1) % 4
        board = np.array([corners[n], corners[m], inner[m], inner[n]])
        (left, top), (right, foot) = board.min(0), board.max(0)
        patch = plate.patch(left, top, right, foot)
        cover = patch.filled([board])
        body = np.clip(0.84 * lit[n] + 0.16 * soft_noise(patch, 210, SEED + n), 0, 1).astype(
            np.float32
        )
        patch.glaze([paint(wash(cover, patch.sheet, body=body, pool=0.12), "#7a4427", 0.8)])
        for colour, count, wide, strength in (
            ("#4d2814", 52, 2.8, 0.36),
            ("#2b1409", 16, 1.2, 0.62),
            ("#b3744a", 34, 2.0, 0.34),
        ):
            lines = _grain(board, count, seed=SEED * 7 + n * 11 + int(wide * 10))
            pen = dataclasses.replace(Pen.crayon(wide), vary=0.6, ink=0.9)
            patch.glaze([paint(patch.inked(lines, pen, seed=n) * cover * strength, colour, 0.75)])
        lip = np.array([inner[n], inner[m]])
        mitre = np.array([corners[n], inner[n]])
        edge = patch.inked([lip], Pen.ruling(5.0), seed=n) * (0.95 if n in (0, 3) else 0.5)
        joint = patch.inked([mitre], Pen.ruling(2.4), seed=n + 4)
        patch.glaze([paint(np.maximum(edge, joint * 0.85), "#1d0e07", 0.6)])
        gleam = patch.inked([lip + _outward(n) * 9], Pen.crayon(3.4), seed=n + 8)
        patch.glaze([paint(gleam * (0.30 if n in (0, 3) else 0.62), "#d9a273", 0.85)])


def _outward(side: int) -> np.ndarray:
    """The way out of the drawer over one of its sides."""
    return np.array([[0, -1], [1, 0], [0, 1], [-1, 0]], float)[side]


def _grain(board: np.ndarray, count: int, seed: int) -> list[np.ndarray]:
    """Lines of the grain along a board: nearly level, bunched, and drifting together."""
    rng = np.random.default_rng(seed)
    start, along, over = board[0], board[1] - board[0], board[3] - board[0]
    over = over - along * (over @ along) / (along @ along)
    length = np.hypot(*along)
    drift = np.cumsum(rng.normal(0, 0.012, 60))
    out = []
    for _ in range(count):
        at, run = rng.beta(1.4, 1.4), rng.uniform(0.10, 0.75)
        first = rng.uniform(-0.05, 1.0 - run * 0.6)
        s = np.linspace(first, first + run, max(int(run * length / 40), 6))
        sway = np.interp(np.clip(s, 0, 1), np.linspace(0, 1, 60), drift) + 0.012 * np.sin(
            s * 40 + rng.uniform(0, 7)
        )
        out.append(start + s[:, None] * along + (at + sway * 2)[:, None] * over)
    return out


def _lining(plate: Plate) -> None:
    """The lining paper: its slow stains, its cockles, and the shadow of the two sides nearest the light."""
    patch = plate.whole()
    x, y = patch.grid()
    aged = np.clip(0.035 + 0.035 * soft_noise(patch, 700, SEED), 0, 1)
    patch.glaze([paint(aged, "raw_sienna"), paint(_foxing(patch), "burnt_sienna")])
    patch.glaze([paint(_tide(patch), "raw_sienna")])
    wander = 6 * soft_noise(patch, 300, SEED + 2)
    from_left, from_top = x - WOOD + wander, y - WOOD + wander
    ragged = 4 * soft_noise(patch, 46, SEED + 8)
    first = np.maximum(ramp(from_left + ragged, 92, 87), ramp(from_top + ragged, 74, 69)) * 0.34
    second = np.maximum(ramp(from_left - ragged, 50, 42), ramp(from_top - ragged, 40, 32)) * 0.36
    deep = first + second
    deep = np.maximum(
        deep, np.maximum(ramp(SIZE - WOOD - x, 22, 0), ramp(HIGH - WOOD - y, 22, 0)) * 0.30
    )
    inside = (from_left > -WOOD) & (from_top > -WOOD)
    deep = blurred((deep * inside).astype(np.float32), 0.8 * plate.sheet.scale)
    brush_shadow(patch, deep, 0.50, SEED)


def _foxing(patch: Patch) -> np.ndarray:
    """The brown specks of old paper: a great many small, a few large, and more of them towards one corner."""
    rng = np.random.default_rng(SEED + 40)
    wide = 0.8 + rng.lognormal(0.0, 0.75, 260)
    at = np.stack([rng.beta(1.6, 1.0, 260) * SIZE, rng.beta(1.5, 1.0, 260) * HIGH], -1)
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    disc = np.stack([np.cos(a), np.sin(a)], -1)
    small, large = wide < SPOT, wide >= SPOT
    specks = patch.filled(
        [
            spot + w * disc * rng.uniform(0.75, 1.25, (12, 1))
            for spot, w in zip(at[small], wide[small], strict=True)
        ]
    )
    spots = patch.filled(
        [
            spot + w * disc * rng.uniform(0.7, 1.3, (12, 1))
            for spot, w in zip(at[large], wide[large], strict=True)
        ]
    )
    scale = patch.sheet.scale
    return blurred(specks, 0.7 * scale) * 0.24 + blurred(spots, 3.0 * scale) * 0.20


def _tide(patch: Patch) -> np.ndarray:
    """Where damp once came in at the foot and dried: hardly a tone, and a brown line at its edge that fails in places."""
    x, y = patch.grid()
    edge = (
        np.hypot((x - 2780) / 1.35, y - 2660)
        - 640
        + 46 * soft_noise(patch, 210, SEED + 5)
        + 9 * soft_noise(patch, 40, SEED + 6)
    )
    line = np.exp(-((np.clip(edge, -400, 400) / np.where(edge > 0, 2.6, 15)) ** 2))
    return line * np.clip(0.16 + 0.12 * soft_noise(patch, 170, SEED + 7), 0, 1) + (edge < 0) * 0.030


def _slip(plate: Plate, label: Label, seed: int) -> list[Setting]:
    """A slip of paper cut with scissors, its shadow, and what is to be written on it."""
    rng = np.random.default_rng(seed)
    rows = (
        (label.name, 47, "quick-cursive", -24),
        (label.latin, 27, "notebook-cursive", 17),
        (label.flies, 24, "notebook-cursive", 50),
    )
    longest = max(
        measure_setting(Setting(text, size, anchor=(0, 0), face=face))[0]
        for text, size, face, _ in rows
    )
    wide, high = longest + 54 + rng.uniform(0, 34), 146 + rng.uniform(-6, 8)
    turn = np.radians(label.turn)
    spin = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    x, y = label.at
    ring = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * (wide / 2, high / 2) + rng.normal(
        0, 2.6, (4, 2)
    )
    sides = [np.linspace(ring[n], ring[(n + 1) % 4], 12, endpoint=False) for n in range(4)]
    ring = np.concatenate(sides) + rng.normal(0, 0.45, (48, 2))
    ring = ring @ spin + label.at
    patch = plate.patch(x - wide * 0.62, y - high, x + wide * 0.62, y + high)
    cover = patch.filled([ring])
    patch.glaze([paint(_under(patch, ring, cover, rng), "#5a4f45")])
    patch.glaze([paint(cover * (0.90 + 0.06 * soft_noise(patch, 60, seed)), "#f3ecda", 0.94)])
    rim = np.clip(cover - blurred(cover, 5 * plate.sheet.scale), 0, 1)
    patch.glaze(
        [
            paint(
                rim * 0.30 + np.clip(0.03 + 0.03 * soft_noise(patch, 260, seed + 1), 0, 1) * cover,
                "raw_sienna",
            )
        ]
    )
    out = []
    for text, size, face, down in rows:
        ends = np.array([[-wide / 2 + 26, down], [wide / 2 + 200, down]]) @ spin + label.at
        out.append(Setting(text, size, path=ends, face=face))
    return out


def _under(
    patch: Patch, ring: np.ndarray, cover: np.ndarray, rng: np.random.Generator
) -> np.ndarray:
    """The shadow of a slip: one stroke of grey wash along its foot and its right side, wide where a corner has curled up."""
    corner = ring[int(rng.choice([24, 36, 12]))]
    curl = np.exp(-((np.hypot(*(ring - corner).T) / 105) ** 2))
    aside = 3.4 + 15 * curl + rng.normal(0, 0.5, len(ring))
    laid = np.clip(patch.filled([ring + aside[:, None] * np.array([0.62, 0.86])]) - cover, 0, 1)
    fresh = WashOptions(wobble=1.1, dry=0.5, rim_px=2.6, gran=0.2, uneven=0.4, tooth=0.25)
    return wash(laid.astype(np.float32), patch.sheet, body=0.34, pool=0.16, options=fresh)


def _empty_pin(plate: Plate) -> None:
    """A pin stood ready where a butterfly is wanted, and the holes of others before it."""
    x, y = EMPTY
    patch = plate.patch(x - 90, y - 90, x + 110, y + 120)
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    disc = np.stack([np.cos(a), np.sin(a)], -1)
    top = np.array([x - 9, y - 30])
    shade = np.array([[x, y], [x + 34, y + 44], [x + 62, y + 82]])
    fallen = blurred(patch.inked([shade], Pen.ruling(2.8), seed=1), 1.6 * plate.sheet.scale)
    patch.glaze([paint(fallen * 0.55, "#4a4036")])
    holes = [np.array([x + dx, y + dy]) + 2.3 * disc for dx, dy in ((0, 0), (-46, 22), (30, -52))]
    patch.glaze([paint(patch.filled(holes) * 0.75, "#3a2e22")])
    patch.glaze(
        [paint(patch.inked([np.array([[x, y], top])], Pen.ruling(3.0), seed=2), "#5c4a2c", 0.9)]
    )
    patch.glaze([paint(patch.filled([top + (0.6, 0.8) + 8.2 * disc]), "#4d3a1c", 0.92)])
    patch.glaze([paint(patch.filled([top - (0.4, 0.6) + 6.7 * disc]) * 0.95, "#b98f3e", 0.9)])
    patch.glaze([paint(patch.filled([top - (2.6, 2.6) + 1.9 * disc]) * 0.9, "titanium_white")])


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the drawer."""
    across, down = CELL
    drawing = read_svg(DATA, w=across * ACROSS * UNIT, h=down * ACROSS * UNIT)
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=LINING)
    _lining(plate)
    _wood(plate)
    words = [row for n, label in enumerate(LABELS) for row in _slip(plate, label, SEED + n)]
    for one in SPECIMENS:
        n = DRAWN.index(one.name)
        home = ((across * (n % ACROSS) + HOME[0]) * UNIT, (down * (n // ACROSS) + HOME[1]) * UNIT)
        paint_specimen(plate, one, select(drawing, f"#{one.name}")[0], home, UNIT)
    _empty_pin(plate)
    write(
        plate,
        words,
        dataclasses.replace(PENNED, ink=Colour(INK), spread_px=0.42, hairline_fade=0.12, fade=0.34),
        seed=SEED,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "butterfly-drawer.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
