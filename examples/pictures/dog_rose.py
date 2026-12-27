"""The dog rose, after the stipple plates of Redouté: a flowering shoot, and its parts lettered b to g.

The drawing is `data/nature/dog-rose.svg`, our own, in millimetres. It is painted from recipes in four passes, as those plates were printed
in colour and finished by hand: a thin tint that strays from its line; the shade, in dots on the petals, stems and fruit and in strokes
along the veins of the leaves; the pale veins, laid in body colour; and last the few lines there are. The light is from the top left.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/dog_rose.py out/`; it writes `out/dog-rose.png`.
"""

import dataclasses
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from form_kit import HALF, as_one_wash, crescent, has_edge, weakened, with_lines
from nature_kit import Plate, paint, soft_noise, write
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
    edge_distance,
    misfit,
    placed,
    ramp,
    read_svg,
    save_image,
    select,
    tint,
    wash,
)
from pyntpot.letters import ENGRAVED, Setting

#: The picture's width and height in pixels, and how many pixels a millimetre of the drawing is.
SIZE, HIGH = 2592, 3552
MM = 12
SEED = 1817
DATA = Path(__file__).parent / "data" / "nature" / "dog-rose.svg"
PAPER = PaperStyle(
    paper_hex=Colour("#f2ebda"),
    paper_edge="aged",
    paper_vignette=0.20,
    paper_pulp=0.07,
    paper_foxing=0.05,
    paper_worn=0.05,
)
#: How the tint strays, and how it dries.
STRAY = Looseness(sway_px=1.6, sway_cell_px=60, corner_px=2.0)
THIN = WashOptions(wobble=1.0, dry=0.35, rim_px=2.5, gran=0.16, uneven=0.30, tooth=0.18)
#: What each part is tinted with, and what its shade is laid in.
TINTS: dict[str, dict[str, float]] = {
    ".petal": {"#f0b3bf": 0.26},
    ".back": {"#e79bb0": 0.40},
    ".turned": {"#e3bfd3": 0.50},
    ".sepal, .lobe": {"#8c9c58": 0.80},
    ".cup": {"#7f9550": 0.85},
    ".stem": {"#8a9654": 0.80},
    ".stalk, .stipule": {"#97a263": 0.75},
    ".cut": {"#dfe0b0": 0.70},
    ".prickle": {"#b0683f": 0.80},
    ".anther": {"#dd9d2c": 0.92},
    ".stigma": {"#c4c275": 0.85},
    ".ovary": {"#bfca82": 0.85},
    ".hollow": {"#ead9a0": 0.70},
    ".seed": {"#cfa865": 0.85},
    ".hip": {"#dc1f1c": 0.96},
    ".crown": {"#6d5236": 0.90},
}
SHADES: dict[str, dict[str, float]] = {
    ".petal": {"#d2668a": 0.46},
    ".back": {"#bb4a74": 0.60},
    ".turned": {"#b27fa6": 0.42},
    ".sepal, .lobe, .cup, .stipule": {"#3f5a2e": 0.85},
    ".stem, .stalk": {"#6b4028": 0.66},
    ".prickle, .crown": {"#4a2416": 0.85},
    ".hollow": {"#a8742f": 0.60},
    ".seed, .ovary, .stigma": {"#7a5322": 0.75},
    ".hip": {"#6e0c26": 0.66},
}
#: The greens of a leaf's face, of its back, and of one that is turning: tint, and strokes.
GREENS = {
    "face": ({"#4f7a45": 0.72, "#2f5f58": 0.24}, "#1f4034"),
    "back": ({"#94ad88": 0.70, "#5d8a80": 0.14}, "#4d7060"),
    "turning": ({"#b7a146": 0.72, "#6f8a45": 0.30}, "#7a4a24"),
}


#: The greens of a figure's leaves, and its flowers' middles with how far each one's paleness reaches, in millimetres.
type Kind = tuple[str, tuple[tuple[float, float, float], ...]]


def _tinted(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """A thin tint that misses its line a little, weaker where the light falls."""
    laid = misfit(cover, miss_px=1.8, scale=sheet.scale, seed=seed)
    lit = 1.0 - 0.40 * crescent(cover, (1, 1), sheet)
    return wash(laid, sheet, body=strength * lit, pool=strength * 0.22, options=THIN)


def _unlit(cover: np.ndarray, sheet: Sheet) -> np.ndarray:
    """How much paint a shining thing takes at each place: none in the spark, and a little less in the glow round it."""
    rows, columns = np.nonzero(cover > HALF)
    if not len(rows):
        return np.ones_like(cover)
    top, left = rows.min(), columns.min()
    high, wide = np.ptp(rows) + 1, np.ptp(columns) + 1
    y, x = np.mgrid[: cover.shape[0], : cover.shape[1]].astype(np.float32)
    u, v = (x - left) / wide - 0.33, (y - top) / high - 0.30
    spark = np.exp(-(((u * 0.8 + v * 0.6) / 0.055) ** 2) - ((u * 0.6 - v * 0.8) / 0.15) ** 2)
    glow = np.exp(-(((u + 0.02) / 0.20) ** 2) - ((v + 0.02) / 0.24) ** 2)
    return blurred(np.clip(1 - 1.25 * spark - 0.30 * glow, 0, 1), 1.2 * sheet.scale)


def _glossed(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """The tint of a shining thing: bare paper is left where the light strikes it."""
    return _tinted(cover, strength, sheet, seed) * _unlit(cover, sheet)


def _dotted(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """The shade in dots: thick on the side away from the light, and a little all round the edge."""
    if not has_edge(cover):
        return np.zeros_like(cover)
    near = np.exp(-np.clip(edge_distance(cover), 0, None) / (7 * sheet.scale)) * cover
    tone = (
        np.clip(1.05 * crescent(cover, (-1, -1), sheet) + 0.30 * near + 0.03 * cover, 0, 1)
        * strength
    )
    return tint(tone.astype(np.float32), sheet, kind="stipple", grain_px=2.5, seed=seed)


def _dotted_round(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """The shade of a shining thing: no dot is set in the light."""
    kept = ramp(_unlit(cover, sheet), 0.72, 0.90)
    return _dotted(cover, (strength * kept).astype(np.float32), sheet, seed)


def _petalled(cover: np.ndarray, strength: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """A petal's shade in dots: deepest just within its edge, faint across it, and in clouds."""
    if not has_edge(cover):
        return np.zeros_like(cover)
    inside = np.clip(edge_distance(cover), 0, None) / sheet.scale
    rim = np.exp(-inside / 17) * 0.62 + np.exp(-inside / 60) * 0.30
    tone = np.clip(rim + 0.10 + 0.35 * crescent(cover, (-1, -1), sheet), 0, 1) * cover * strength
    return tint(tone.astype(np.float32), sheet, kind="stipple", grain_px=2.7, seed=seed)


def _tints(leaf: str) -> Recipe:
    """The first pass: every part in its thin colour."""
    parts: dict[Selector, Handling] = {
        "*": Handling(
            fill=as_one_wash(_tinted), stroke="none", body=1.0, gap_px=0.8, loose_colour=STRAY
        ),
        ".upper": Handling(pigment=GREENS[leaf][0], toward_deg=120, body=(0.72, 1.0)),
        ".under": Handling(pigment=GREENS["back"][0]),
    }
    parts |= {name: Handling(pigment=mix) for name, mix in TINTS.items()}
    parts[".hip"] = dataclasses.replace(parts[".hip"], fill=as_one_wash(_glossed))
    return Recipe(parts=parts)


def _shades(leaf: str) -> Recipe:
    """The second: dots on what is round or soft, and on a leaf strokes that run with its veins."""
    along = Handling(
        fill="hatch",
        pigment=GREENS[leaf][1],
        body=(0.45, 0.95),
        toward_deg=60,
        spacing_px=(3.2, 8.5),
        length_px=58,
        follow=".side",
        brush=Pen.pointed(1.05),
    )
    parts: dict[Selector, Handling] = {
        "*": Handling(fill=as_one_wash(_dotted), stroke="none", body=1.0, loose_colour=STRAY),
        ".blade": along,
        ".under": Handling(pigment=GREENS["back"][1], body=(0.15, 0.6)),
        ".cut, .anther": Handling(body=0),
    }
    parts |= {name: Handling(pigment=mix) for name, mix in SHADES.items()}
    parts[".petal, .turned"] = Handling(fill=as_one_wash(_petalled))
    parts[".hip"] = dataclasses.replace(parts[".hip"], fill=as_one_wash(_dotted_round))
    return Recipe(parts=parts)


#: The pale lines, in body colour: the veins of the leaves, the threads of the stamens and the hairs in the hip.
_PALE = Recipe(
    parts={
        "*": Handling(fill="wash", body=0, stroke="none"),
        ".side": Handling(
            stroke="ink",
            ink="#b4c596",
            brush=Pen.pointed(1.7),
            loose_line=Looseness(sway_px=0.8, ends_px=4),
        ),
        ".mid": Handling(
            stroke="ink", ink="#c8d2a4", brush=Pen.pointed(3.2), loose_line=Looseness(sway_px=0.6)
        ),
        ".filament, .style": Handling(stroke="ink", ink="#ecd98a", brush=Pen.pointed(2.2)),
        ".hair": Handling(stroke="ink", ink="#f6eed2", brush=Pen.pointed(1.3)),
    }
)
_LINES = Recipe(
    parts={
        "*": Handling(
            fill="wash",
            body=0,
            brush=Pen.pointed(1.3),
            loose_line=Looseness(sway_px=1.1, tremor_px=0.35, pull_px=170, ends_px=5),
        ),
        ".side, .hair": Handling(stroke="none"),
        ".petal": Handling(ink="#b4687c", width=0.75),
        ".blade": Handling(ink="#2c4a35", width=0.8),
        ".mid": Handling(ink="#3b5a36", width=0.75),
        ".edge, .cup, .sepal, .stipule": Handling(ink="#4a4a26", width=0.95),
        ".prickle, .crown, .seed, .ridge": Handling(ink="#54301c"),
        ".hip": Handling(ink="#7a1c18"),
        ".hollow": Handling(ink="#9a6a2c", width=0.8),
        ".filament, .style": Handling(ink="#a8822e", width=0.55),
        ".anther": Handling(ink="#6d3d12", width=0.9),
        ".stigma, .ovary": Handling(ink="#66703a", width=0.8),
    }
)
#: The veins on the shadow side of each pale one, and the finest ones, of the petals.
_FINE = Recipe(
    parts={
        "*": Handling(fill="wash", body=0, stroke="none"),
        ".side": Handling(
            stroke="ink",
            ink="#29493a",
            brush=Pen.pointed(1.0),
            loose_line=Looseness(sway_px=0.9, ends_px=9),
        ),
    }
)
_THREADS = Recipe(
    parts={
        "*": Handling(fill="wash", body=0, stroke="none"),
        ".vein": Handling(
            stroke="ink",
            ink="#cc6d88",
            brush=Pen.pointed(1.0),
            loose_line=Looseness(sway_px=1.6, sway_cell_px=50, ends_px=14),
        ),
        ".side, .mid": Handling(stroke="none"),
    }
)


def _figure(plate: Plate, shapes: Sequence[Shape], kind: Kind, seed: int) -> None:
    """Paint a figure piece by piece from the back, each in a window of its own and round what is in front of it."""
    pieces = select(shapes, ".piece") or [shapes]
    for n, piece in enumerate(pieces):
        front = [shape for other in pieces[n + 1 :] for shape in other if shape.fill is not None]
        _piece(plate, piece, front, kind, seed * 10 + n)


def _piece(
    plate: Plate, shapes: Sequence[Shape], front: Sequence[Shape], kind: Kind, seed: int
) -> None:
    """Paint one piece in its passes, leaving out what `front` covers."""
    scale = plate.sheet.scale
    ring = np.concatenate([np.asarray(line, float) for shape in shapes for line in shape.lines])
    (left, top), (right, foot) = ring.min(0) / scale, ring.max(0) / scale
    patch = plate.patch(left, top, right, foot)
    mine = placed(shapes, to=(-float(patch.columns.start), -float(patch.rows.start)))
    beside = placed(mine, to=(1.5 * scale, 1.7 * scale))
    leaf, hearts = kind
    hidden = patch.filled([np.asarray(shape.lines[0], float) / scale for shape in front])
    x, y = patch.grid()
    pale = np.ones_like(x)
    for across, down, reach in hearts:
        far = np.hypot(x - across * MM, y - down * MM) / (reach * MM)
        pale = np.minimum(pale, 0.10 + 0.90 * ramp(far, 0.12, 0.95))
    clouds = np.clip(1 + 0.22 * soft_noise(patch, 90, seed), 0.6, 1.4)
    for recipe, lines, moved, strength, covers in (
        (_tints(leaf), (), mine, 1.0, None),
        (_shades(leaf), ("side",), mine, clouds, None),
        (_THREADS, ("petal",), mine, 0.50 * clouds, None),
        (_FINE, ("side",), beside, 0.62, None),
        (_PALE, ("side", "mid", "filament", "style", "hair"), mine, 0.80, 0.85),
        (_LINES, ("mid", "edge", "ridge", "filament", "style"), mine, 0.80, None),
    ):
        layers = drawing_layers(with_lines(moved, lines), recipe, patch.sheet, seed=seed)
        patch.glaze(
            [
                weakened(
                    layer, (1 - hidden) * strength * (pale if _is_pink(layer) else 1.0), covers
                )
                for layer in layers
            ]
        )


#: The colours of a petal, which fade towards the middle of the flower.
_PINKS = {
    tuple(np.asarray(Colour(name).rgb).tolist())
    for part in (".petal", ".back")
    for mix in (TINTS, SHADES)
    for name in mix[part]
}


def _is_pink(layer: PigmentLayer) -> bool:
    """Whether a layer is in one of a petal's colours."""
    return tuple(np.asarray(layer[1]).tolist()) in _PINKS


def _words() -> list[Setting]:
    """The names under the plate and the key, engraved, and the letters by the figures."""
    names = [
        Setting("Rosa canina.", 92, anchor=(560, HIGH - 236), align="middle", face="copperplate"),
        Setting(
            "Dog Rose.", 92, anchor=(SIZE - 560, HIGH - 236), align="middle", face="copperplate"
        ),
    ]
    key = [
        Setting(
            row, 30, anchor=(SIZE / 2, HIGH - 146 + 42 * n), align="middle", face="engraver-italic"
        )
        for n, row in enumerate(KEY)
    ]
    letters = [
        Setting(f"{name}.", 46, anchor=(x * MM, y * MM), face="engraver-italic")
        for name, (x, y) in LETTERS.items()
    ]
    return [*names, *key, *letters]


def _rule(plate: Plate) -> list[Setting]:
    """Twenty millimetres at the scale of the shoot, ruled between the two names."""
    x, y = SIZE / 2 - 10 * MM, HIGH - 252
    patch = plate.patch(x - 20, y - 30, x + 20 * MM + 20, y + 30)
    ruled = [np.array([[x, y], [x + 20 * MM, y]])]
    ruled += [
        np.array([[x + n * MM, y - high], [x + n * MM, y]])
        for n, high in ((0, 15), (5, 8), (10, 12), (15, 8), (20, 15))
    ]
    patch.glaze([paint(patch.inked(ruled, Pen.ruling(1.9), seed=SEED) * 0.9, INK)])
    return [Setting("20 mm", 27, anchor=(SIZE / 2, y + 36), align="middle", face="engraver-roman")]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the plate."""
    scale = size / SIZE
    plate = Plate.blank(SIZE, HIGH, scale=scale, seed=SEED, style=PAPER)
    drawing = read_svg(DATA, w=plate.sheet.w, h=plate.sheet.h)
    for n, (name, kind) in enumerate(FIGURES.items()):
        _figure(plate, select(drawing, f"#{name}")[0], kind, SEED + n)
    write(
        plate, [*_words(), *_rule(plate)], dataclasses.replace(ENGRAVED, ink=Colour(INK)), seed=SEED
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "dog-rose.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


INK = "#2e2620"
#: What the letters by the figures stand for, and where they stand, in millimetres.
KEY = (
    "a, a flowering shoot.   b, a flower cut down the middle.   c, a petal.   d, the five sepals from beneath: two bearded, two bare,",
    "and one bearded on one side only.   e, ripe hips.   f, a hip cut open, and g, one of its seeds, both enlarged.",
)
LETTERS = {
    "a": (62.5, 214),
    "b": (15, 262),
    "c": (99, 260),
    "d": (50, 38),
    "e": (194, 224),
    "f": (147, 258),
    "g": (180, 261),
}
#: Each figure of the drawing, and of what kind it is.
FIGURES: Mapping[str, Kind] = {
    "habit": ("face", ((152, 79, 26), (62, 73, 16))),
    "fruit": ("turning", ()),
    "section": ("face", ((35, 238, 20),)),
    "petal-alone": ("face", ((88, 262, 16),)),
    "sepals": ("face", ()),
    "hip-cut": ("face", ()),
    "seed-alone": ("face", ()),
}

if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
