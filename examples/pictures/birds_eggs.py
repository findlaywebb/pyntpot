"""Thirty-four eggs of British birds at one scale, after the plates of W. C. Hewitson, 1846.

Every length and breadth is Howard Saunders's, 1899, and so are the colours, which he gives in words: a sentence for
each egg, painted here as ground, under-marks and over-marks. The outline is drawn from the two
measures by Preston's curve, and how pointed each egg is, is the painter's. Hewitson's plates were lithographs
coloured by hand, so the roundness and the shadow are crayon grain and the colour is thin wash over it.

The measures are in `data/nature/eggs.json`; `natural-history.toml` says where they are from. It takes
`size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/birds_eggs.py out/`; it writes `out/birds-eggs.png`.
"""

import dataclasses
import json
from pathlib import Path

import numpy as np
from egg_kit import Kind, Marks, Shell, egg_patch, marks_on
from nature_kit import Patch, Plate, loose_ring, mixed, paint, soft_noise, write
from painting_kit import paint_from_command

from pyntpot.ink import (
    Colour,
    PaperStyle,
    Pen,
    WashOptions,
    blurred,
    hatch,
    ink_lines,
    ramp,
    ruled,
    save_image,
    tint,
    wash,
)
from pyntpot.letters import ENGRAVED, PENCILLED, Setting

#: The picture's width and height in pixels, and how many of them an inch of egg is.
SIZE, HIGH = 3400, 2660
INCH = 200.0
MM = INCH / 25.4
SEED = 46
DATA = Path(__file__).parent / "data" / "nature" / "eggs.json"
#: The crayon's grey, the shadow's, and the pigments the marks are mixed from.
CRAYON, SHADOW, INK = "#4b4340", "#5a5552", "#2b211a"
ASH = {"paynes_grey": 0.30, "perylene_maroon": 0.10}
LILAC = {"paynes_grey": 0.22, "quinacridone_rose": 0.10}
UMBER = {"burnt_sienna": 0.55, "indigo": 0.62}
OLIVE = {"raw_sienna": 0.45, "indigo": 0.42}
RUST = {"burnt_sienna": 0.75, "raw_sienna": 0.2}
RED = {"burnt_sienna": 0.42, "quinacridone_rose": 0.10}
BLACK = {"indigo": 0.95, "burnt_sienna": 0.75}
PURPLE = {"perylene_maroon": 0.62, "indigo": 0.45}
TITLE = "EGGS OF BRITISH BIRDS."
NOTE = "After the plates of W. C. Hewitson, 1846. The length and breadth of each, in millimetres, from H. Saunders, 1899."
#: Marks strewn a little thicker towards the blunt end.
EVEN = (0.6, 0.35, 1.0)
#: How the ground is washed on, and how each touch of a marking is.
WASH = WashOptions(wobble=1.6, dry=0.8, rim_px=5.0, gran=0.22, uneven=0.25, tooth=0.42)
TOUCH = WashOptions(wobble=0.8, dry=0.5, rim_px=2.4, gran=0.25, uneven=0.25, tooth=0.25)
#: A plate printed on smooth, pale paper that has yellowed and spotted a little.
PAPER = PaperStyle(paper_hex=Colour("#f0e9da"), paper_tooth=0.06, paper_foxing=0.14, paper_worn=0.10, paper_vignette=0.02)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Egg:
    """One egg on the plate: where it lies, how it is shaped, and how Saunders's sentence is painted."""

    bird: str
    at: tuple[float, float]
    turn: float
    blunt: float
    ground: dict[str, float]
    marks: tuple[Marks, ...] = ()
    oblong: float = 0.0
    gloss: float = 0.0
    name: str = ""


def _marks(kind: Kind, count: int, size: tuple[float, float], mix: dict[str, float], zone=EVEN) -> Marks:
    """Marks of one kind, their size in millimetres, crowded as a zone says: where, how wide, and how many elsewhere."""
    return Marks(kind=kind, count=count, size_mm=size, mix=mix, zone=zone[0], reach=zone[1], spread=zone[2])


EGGS = (
    # Not in the Manual's sentence as scanned; it says only that a Razorbill's is less pear-shaped and less green.
    Egg(
        bird="Common guillemot", at=(345, 580), turn=-84, blunt=0.32,
        ground={"cerulean": 0.36, "sap_green": 0.20, "raw_sienna": 0.03},
        marks=(
            _marks("blotch", 26, (1.0, 3.2), ASH, (0.55, 0.4, 0.5)),
            _marks("scrawl", 34, (10, 34), UMBER, (0.45, 0.35, 0.35)),
            _marks("scrawl", 26, (8, 26), BLACK, (0.55, 0.3, 0.15)),
            _marks("blotch", 24, (0.8, 3.6), BLACK, (0.66, 0.22, 0.12)),
            _marks("spot", 60, (0.2, 0.7), BLACK, (0.5, 0.5, 0.5)),
        ),
    ),
    # "white or pale chocolate-brown, blotched and often zoned with mahogany-colour or black"
    Egg(
        bird="Razorbill", at=(842, 590), turn=-101, blunt=0.25,
        ground={"raw_sienna": 0.13, "burnt_sienna": 0.06},
        marks=(
            _marks("blotch", 46, (0.8, 3.0), ASH, (0.6, 0.35, 0.6)),
            _marks("blotch", 60, (0.6, 3.6), {"burnt_sienna": 0.85, "perylene_maroon": 0.45}, (0.58, 0.17, 0.12)),
            _marks("blotch", 46, (0.5, 4.2), BLACK, (0.62, 0.16, 0.14)),
            _marks("spot", 90, (0.2, 0.9), UMBER, (0.4, 0.5, 0.9)),
        ),
    ),
    # "dull greyish-white ... streaked, blotched, or even richly suffused with shades of reddish brown and lilac"
    Egg(
        bird="Golden eagle", at=(1430, 600), turn=-70, blunt=0.06,
        ground={"raw_sienna": 0.05, "paynes_grey": 0.07},
        marks=(
            _marks("blotch", 40, (1.2, 5.0), LILAC, (0.3, 0.6, 0.7)),
            _marks("blotch", 90, (0.5, 4.6), {"burnt_sienna": 0.50, "raw_sienna": 0.22}, (0.55, 0.42, 0.35)),
            _marks("streak", 40, (3, 11), {"burnt_sienna": 0.6}, (0.5, 0.5, 0.6)),
            _marks("spot", 150, (0.2, 0.9), RUST, (0.4, 0.6, 0.9)),
        ),
    ),
    # "uniform bluish-green"
    Egg(bird="Common heron", at=(1995, 560), turn=-112, blunt=0.05, ground={"cerulean": 0.40, "sap_green": 0.17}),
    # "yellowish stone-colour, spotted and scrolled with ash-grey and dark brown"
    Egg(
        bird="Oyster-catcher", at=(2500, 535), turn=-78, blunt=0.19,
        ground={"yellow_ochre": 0.24, "raw_sienna": 0.13, "paynes_grey": 0.05},
        marks=(
            _marks("blotch", 40, (0.6, 1.9), ASH),
            _marks("scrawl", 22, (5, 14), UMBER),
            _marks("blotch", 60, (0.4, 1.9), UMBER),
            _marks("spot", 70, (0.2, 0.7), BLACK),
        ),
    ),
    # "from greyish-white to olive-buff, blotched and zoned with ash-grey and rich brown"
    Egg(
        bird="Kittiwake gull", at=(2985, 585), turn=-96, blunt=0.19,
        ground={"yellow_ochre": 0.15, "paynes_grey": 0.12},
        marks=(
            _marks("blotch", 64, (0.6, 2.6), ASH, (0.5, 0.3, 0.4)),
            _marks("blotch", 58, (0.4, 2.6), {"burnt_sienna": 0.72, "indigo": 0.3}, (0.55, 0.2, 0.25)),
            _marks("spot", 60, (0.2, 0.7), UMBER, (0.3, 0.6, 0.8)),
        ),
    ),
    # "yellowish stone-colour handsomely blotched and spotted with rich brownish-black"
    Egg(
        bird="Golden plover", at=(330, 1290), turn=-75, blunt=0.29,
        ground={"yellow_ochre": 0.26, "raw_sienna": 0.10},
        marks=(
            _marks("blotch", 30, (0.6, 2.0), ASH),
            _marks("blotch", 76, (0.5, 3.4), {"burnt_sienna": 0.85, "indigo": 0.85}, (0.6, 0.3, 0.4)),
            _marks("spot", 90, (0.2, 0.9), UMBER),
        ),
    ),
    # "from olive-green to stone-buff ... the blotches being blackish-brown"
    Egg(
        bird="Lapwing", at=(745, 1250), turn=-104, blunt=0.28,
        ground={"yellow_ochre": 0.26, "sap_green": 0.13, "burnt_sienna": 0.06},
        marks=(
            _marks("blotch", 24, (0.5, 1.6), ASH),
            _marks("blotch", 96, (0.4, 2.4), BLACK, (0.6, 0.35, 0.6)),
            _marks("streak", 26, (2, 5), BLACK),
            _marks("spot", 90, (0.2, 0.6), BLACK),
        ),
    ),
    # "bluish-green, flecked with olive-brown"
    Egg(
        bird="Raven", at=(1190, 1290), turn=-86, blunt=0.13,
        ground={"cerulean": 0.28, "sap_green": 0.18, "raw_sienna": 0.05},
        marks=(
            _marks("blotch", 60, (0.4, 1.6), {"paynes_grey": 0.3, "sap_green": 0.15}),
            _marks("streak", 130, (1.2, 4.5), OLIVE, (0.6, 0.45, 0.8)),
            _marks("spot", 300, (0.2, 0.9), OLIVE, (0.6, 0.45, 0.8)),
            _marks("spot", 60, (0.2, 0.8), UMBER, (0.6, 0.4, 0.6)),
        ),
    ),
    # "white ... rather smooth in surface and nearly round in shape"
    Egg(bird="Tawny owl", at=(1625, 1225), turn=-60, blunt=0.02, ground={"yellow_ochre": 0.02}, gloss=0.5),
    # "usually brownish-red, but sometimes have a mottled yellowish-white ground-colour"
    Egg(
        bird="Kestrel", at=(2060, 1250), turn=-95, blunt=0.06,
        ground={"raw_sienna": 0.24, "burnt_sienna": 0.14},
        marks=(
            _marks("blotch", 150, (0.5, 3.2), {"burnt_sienna": 0.52, "perylene_maroon": 0.12}, (0.3, 0.8, 1.0)),
            _marks("spot", 300, (0.2, 1.0), {"burnt_sienna": 0.72, "perylene_maroon": 0.16}),
        ),
    ),
    # "pale bluish-white, blotched, mottled, and often zoned with various shades of reddish-brown"
    Egg(
        bird="Sparrow-hawk", at=(2430, 1215), turn=-113, blunt=0.06,
        ground={"cerulean": 0.09, "paynes_grey": 0.03},
        marks=(
            _marks("blotch", 26, (0.6, 2.2), LILAC, (0.3, 0.4, 0.4)),
            _marks("blotch", 60, (0.5, 3.6), {"burnt_sienna": 0.75, "perylene_maroon": 0.28}, (0.28, 0.2, 0.12)),
            _marks("spot", 90, (0.2, 1.0), RUST, (0.3, 0.5, 0.5)),
        ),
    ),
    # "buffish-white ground-colour, mottled with rich red or brown"
    Egg(
        bird="Red grouse", at=(2790, 1265), turn=-83, blunt=0.10,
        ground={"yellow_ochre": 0.16, "raw_sienna": 0.07},
        marks=(
            _marks("blotch", 180, (0.4, 2.2), {"burnt_sienna": 0.66, "perylene_maroon": 0.5}, (0.2, 0.9, 1.2)),
            _marks("spot", 340, (0.2, 0.8), {"burnt_sienna": 0.6, "perylene_maroon": 0.4}, (0.2, 0.9, 1.2)),
        ),
    ),
    # "from dull grey to stone-buff, blotched with bluish-ash and dark brown"
    Egg(
        bird="Common tern", at=(3130, 1225), turn=-99, blunt=0.17,
        ground={"yellow_ochre": 0.20, "paynes_grey": 0.07},
        marks=(
            _marks("blotch", 42, (0.5, 1.7), {"paynes_grey": 0.42}, (0.5, 0.4, 0.6)),
            _marks("blotch", 60, (0.3, 1.9), UMBER, (0.55, 0.3, 0.5)),
            _marks("spot", 60, (0.15, 0.6), BLACK),
        ),
    ),
    # "bluish-green, blotched and streaked with olive-brown"
    Egg(
        bird="Rook", at=(290, 1815), turn=-97, blunt=0.14,
        ground={"cerulean": 0.24, "sap_green": 0.20},
        marks=(
            _marks("blotch", 40, (0.4, 1.4), ASH),
            _marks("streak", 70, (1.2, 4.0), OLIVE),
            _marks("blotch", 90, (0.4, 1.8), OLIVE, (0.6, 0.4, 0.8)),
        ),
    ),
    # "greyish-white ... spotted and streaked with several shades of dark grey and pale brown"
    Egg(
        bird="Chough", at=(610, 1770), turn=-79, blunt=0.13,
        ground={"yellow_ochre": 0.06, "paynes_grey": 0.05},
        marks=(
            _marks("spot", 80, (0.3, 1.0), ASH),
            _marks("spot", 110, (0.2, 1.0), {"raw_sienna": 0.42, "paynes_grey": 0.22}),
            _marks("streak", 40, (1, 3), {"paynes_grey": 0.55, "burnt_sienna": 0.2}),
        ),
    ),
    # "pear-shaped, and of a stone-buff colour, spotted with black"
    Egg(
        bird="Ringed plover", at=(960, 1845), turn=-70, blunt=0.30,
        ground={"yellow_ochre": 0.19, "burnt_sienna": 0.05},
        marks=(_marks("spot", 26, (0.3, 0.8), ASH), _marks("spot", 100, (0.2, 0.9), BLACK, (0.5, 0.5, 0.8))),
    ),
    # "reddish-buff, rather minutely spotted with two shades of brown"
    Egg(
        bird="Common sandpiper", at=(1255, 1790), turn=-103, blunt=0.29,
        ground={"raw_sienna": 0.20, "burnt_sienna": 0.09},
        marks=(
            _marks("spot", 110, (0.2, 0.9), {"raw_sienna": 0.4, "burnt_sienna": 0.3}, (0.5, 0.45, 0.7)),
            _marks("spot", 120, (0.2, 0.8), UMBER, (0.55, 0.4, 0.6)),
        ),
    ),
    # "oblong and equally rounded at each end; and creamy-white, marbled and veined with brownish-black and lilac-grey"
    Egg(
        bird="Nightjar", at=(1570, 1835), turn=-88, blunt=0.0, oblong=0.05,
        ground={"yellow_ochre": 0.06},
        marks=(
            _marks("scrawl", 34, (4, 12), LILAC, (0.0, 2.0, 1.0)),
            _marks("blotch", 26, (0.6, 2.2), LILAC, (0.0, 2.0, 1.0)),
            _marks("scrawl", 22, (3, 11), {"burnt_sienna": 0.4, "indigo": 0.42}, (0.0, 2.0, 1.0)),
        ),
    ),
    # "oval, rough in texture, and dead-white"
    Egg(bird="Swift", at=(1845, 1780), turn=-99, blunt=0.05, oblong=0.03, ground={"paynes_grey": 0.02}),
    # "roundish glossy-white"
    Egg(bird="Kingfisher", at=(2085, 1830), turn=-72, blunt=0.05, ground={"quinacridone_rose": 0.012}, gloss=1.0),
    # "greenish- to tawny-white, blotched with reddish-brown and lilac"
    Egg(
        bird="Mistle-thrush", at=(2390, 1770), turn=-94, blunt=0.12,
        ground={"raw_sienna": 0.09, "sap_green": 0.05},
        marks=(
            _marks("blotch", 26, (0.4, 1.4), LILAC),
            _marks("blotch", 44, (0.3, 1.6), RUST),
            _marks("spot", 50, (0.15, 0.5), RUST),
        ),
    ),
    # "greenish-blue, flecked and spotted with reddish-brown; bolder and handsomer as a rule than those of the Blackbird"
    Egg(
        bird="Ring-ouzel", at=(2680, 1840), turn=-80, blunt=0.13,
        ground={"cerulean": 0.33, "sap_green": 0.12},
        marks=(
            _marks("blotch", 70, (0.3, 1.5), {"burnt_sienna": 0.6, "raw_sienna": 0.1}, (0.5, 0.5, 0.8)),
            _marks("spot", 80, (0.15, 0.6), {"burnt_sienna": 0.6}),
        ),
    ),
    # "a shining greenish-blue, blotched with black or rusty-brown"
    Egg(
        bird="Song-thrush", at=(2950, 1775), turn=-98, blunt=0.12,
        ground={"cerulean": 0.60, "sap_green": 0.10},
        marks=(_marks("spot", 34, (0.2, 0.9), BLACK, (0.66, 0.3, 0.12)),),
        gloss=0.8,
    ),
    # "dull grey, thickly mottled and often zoned with olive-brown"
    Egg(
        bird="Sky-lark", at=(3190, 1835), turn=-84, blunt=0.12,
        ground={"yellow_ochre": 0.08, "paynes_grey": 0.13},
        marks=(
            _marks("spot", 420, (0.15, 0.7), OLIVE, (0.6, 0.25, 0.8)),
            _marks("blotch", 60, (0.3, 1.0), OLIVE, (0.62, 0.14, 0.2)),
        ),
    ),
    # "mostly of an olive-brown"
    Egg(
        bird="Nightingale", at=(420, 2210), turn=-93, blunt=0.12,
        ground={"raw_sienna": 0.36, "sap_green": 0.34, "burnt_sienna": 0.10}, gloss=0.4,
    ),
    # "usually white with light reddish blotches"
    Egg(
        bird="Redbreast", at=(720, 2240), turn=-76, blunt=0.13,
        ground={"raw_sienna": 0.05},
        marks=(_marks("blotch", 80, (0.2, 1.0), RED, (0.6, 0.35, 0.6)), _marks("spot", 120, (0.12, 0.4), RED)),
    ),
    # "a pale greenish-blue, clouded with reddish- and spotted with purplish-brown"
    Egg(
        bird="Chaffinch", at=(1010, 2205), turn=-100, blunt=0.14,
        ground={"cerulean": 0.20, "sap_green": 0.06},
        marks=(
            _marks("blotch", 16, (0.6, 2.0), {"burnt_sienna": 0.16, "quinacridone_rose": 0.08}),
            _marks("spot", 24, (0.2, 0.8), PURPLE, (0.6, 0.4, 0.5)),
            _marks("streak", 8, (1, 3), PURPLE),
        ),
    ),
    # "a clear greenish-blue, speckled and streaked with purplish-grey and dark brownish-purple ... at the larger end"
    Egg(
        bird="Bullfinch", at=(1295, 2235), turn=-86, blunt=0.15,
        ground={"cerulean": 0.36, "sap_green": 0.08},
        marks=(
            _marks("spot", 24, (0.2, 0.7), LILAC, (0.7, 0.2, 0.1)),
            _marks("spot", 34, (0.15, 0.6), PURPLE, (0.72, 0.18, 0.08)),
            _marks("streak", 9, (1, 2.6), PURPLE, (0.72, 0.18, 0.05)),
        ),
    ),
    # "a yellowish clay-colour, clouded or mottled with a brownish-shade, and often streaked ... with black hair-lines"
    Egg(
        bird="Sedge-warbler", at=(1600, 2205), turn=-72, blunt=0.12,
        ground={"yellow_ochre": 0.30, "raw_sienna": 0.10},
        marks=(
            _marks("spot", 300, (0.12, 0.5), {"raw_sienna": 0.4, "paynes_grey": 0.18}, (0.3, 1.0, 1.0)),
            _marks("scrawl", 5, (2, 6), BLACK, (0.75, 0.15, 0.0)),
        ),
    ),
    # "white, generally spotted with red"
    Egg(
        bird="Wren", at=(1890, 2240), turn=-95, blunt=0.13,
        ground={"raw_sienna": 0.03},
        marks=(_marks("spot", 80, (0.12, 0.4), {"burnt_sienna": 0.6, "quinacridone_rose": 0.12}, (0.65, 0.25, 0.3)),),
    ),
    # "white, spotted with light red - more minutely than those of our other Tits"
    Egg(
        bird="Blue titmouse", at=(2190, 2210), turn=-82, blunt=0.14,
        ground={"raw_sienna": 0.03},
        marks=(_marks("spot", 90, (0.1, 0.32), {"burnt_sienna": 0.5, "quinacridone_rose": 0.1}, (0.6, 0.3, 0.5)),),
    ),
    # "white, generally more or less speckled and streaked with light red"
    Egg(
        bird="Long-tailed titmouse", at=(2545, 2240), turn=-104, blunt=0.10,
        ground={"raw_sienna": 0.03},
        marks=(_marks("spot", 60, (0.1, 0.35), RED, (0.65, 0.22, 0.2)),),
    ),
    # "buff-white, minutely freckled, especially at the larger end, with reddish-brown"
    Egg(
        bird="Golden-crested wren", at=(2920, 2212), turn=-88, blunt=0.12,
        ground={"yellow_ochre": 0.12, "burnt_sienna": 0.04},
        marks=(_marks("spot", 220, (0.08, 0.25), {"burnt_sienna": 0.35, "raw_sienna": 0.2}, (0.75, 0.2, 0.2)),),
    ),
)


def _shaped(egg: Egg, sizes: dict[str, tuple[float, float]]) -> Shell:
    """The egg as a solid, at the size the Manual gives it."""
    long, broad = sizes[egg.bird]
    x, y = egg.at
    return Shell(
        x=x, y=y, length=long * INCH, breadth=broad * INCH, blunt=egg.blunt, oblong=egg.oblong, turn_deg=egg.turn
    )


def _shadow(patch: Patch, shell: Shell, cover: np.ndarray, seed: int) -> None:
    """The shadow the egg throws on the paper, down and to the right: crayon, darkest where the two touch."""
    scale = patch.sheet.scale
    drop = shell.breadth * np.array([0.13, 0.15])
    ring = shell.outline()
    far = blurred(patch.filled([ring * 0.94 + 0.06 * np.array(shell.middle) + drop]), shell.breadth * 0.085 * scale)
    near = blurred(patch.filled([ring + drop * 0.30]), shell.breadth * 0.028 * scale)
    uneven = 1 + 0.22 * soft_noise(patch, 60, seed)
    tone = np.clip((0.40 * far**1.2 + 0.40 * near**1.5) * uneven, 0, 0.86) * (1 - cover)
    grain = tint(tone.astype(np.float32), patch.sheet, kind="crayon", angle=0.9, seed=seed)
    patch.glaze([paint(grain * 0.80, SHADOW), paint(blurred(tone, 3 * scale) * 0.16, "indigo")])


def _colour(patch: Patch, shell: Shell, egg: Egg, seed: int) -> None:
    """The ground: one thin wash that wanders over the crayon's edge and stops short of it."""
    rng = np.random.default_rng(seed)
    loose = loose_ring(shell.outline() + rng.normal(0, 0.9, 2), min(4.2, shell.breadth * 0.026), seed)
    x, y = patch.grid()
    down = np.clip((y - shell.y) / shell.length * 0.30 + (x - shell.x) / shell.length * 0.14, -0.3, 0.3)
    body = np.clip(0.92 + down + 0.12 * soft_noise(patch, 90, seed + 1), 0.4, 1.3).astype(np.float32)
    laid = wash(patch.filled([loose]), patch.sheet, body=body * 0.72, pool=0.24, options=WASH)
    patch.glaze(mixed(laid, egg.ground))


def _mark(patch: Patch, shell: Shell, marks: Marks, seed: int) -> None:
    """One kind of marking, each touch of it wet enough to darken at its edge."""
    laid = marks_on(shell, marks, MM, seed)
    if marks.kind == "spot":
        dens = patch.filled(laid) * np.clip(0.86 + 0.3 * soft_noise(patch, 6, seed), 0.4, 1)
    elif marks.kind == "blotch":
        body = np.clip(0.80 + 0.30 * soft_noise(patch, 14, seed), 0.3, 1.0).astype(np.float32)
        dens = wash(patch.filled(laid), patch.sheet, body=body, pool=0.30, options=TOUCH)
    else:
        thick = 0.34 if marks.kind == "scrawl" else 0.42
        width = thick * MM * (shell.breadth / (50 * MM)) ** 0.45
        pen = dataclasses.replace(Pen.pointed(max(width, 1.1)), swell=0.6, vary=0.5, lift_px=22, lift_to=0.1)
        dens = patch.inked(laid, pen, seed=seed)
    patch.glaze(mixed(dens * patch.filled([shell.outline()]), marks.mix))


def _model(patch: Patch, shell: Shell, egg: Egg, seed: int) -> None:
    """The crayon that makes it round: grain, then strokes round the form, and a broken line on its dark side."""
    scale = patch.sheet.scale
    dark, gleam = shell.shade(*patch.grid())
    cover = patch.filled([shell.outline()])
    fine = min(1.0, 0.45 + shell.breadth / 520)
    tone = ramp(dark, 0.04, 1.0) ** 0.9 * cover * (1 + 0.2 * soft_noise(patch, 40, seed))
    # A white shell throws the light about, so its dark side is never as dark as a coloured one's.
    depth = 0.66 + 0.34 * min(sum(egg.ground.values()) / 0.3, 1)
    tone = np.clip(tone * depth, 0, 1).astype(np.float32)
    grain = tint(tone * fine, patch.sheet, kind="crayon", grain_px=0.95, angle=0.7, seed=seed)
    strokes = hatch(
        np.clip(tone - 0.10, 0, 1),
        angle=shell.round_it(*patch.grid()),
        spacing_px=(3.4 * scale, 11 * scale),
        length_px=max(shell.breadth * 0.30, 20) * scale,
        seed=seed,
    )
    crayon = dataclasses.replace(Pen.crayon(1.5), ink=0.6, vary=0.3, lift_to=0.2)
    worked = ink_lines(strokes, crayon, patch.sheet, seed=seed)
    ring = np.concatenate([shell.outline()] * 2)
    out = ring - np.array(shell.middle)
    away = out @ np.array([0.62, 0.78]) / np.hypot(*out.T)
    line = patch.inked(_runs(ring, away > -0.15), Pen.crayon(1.7), seed=seed) * 0.75
    drawn = np.maximum(np.maximum(grain * 0.62, worked * 0.42 * fine), line)
    patch.glaze([paint(tone * 0.14 * depth, "burnt_sienna"), paint(tone * 0.11, "indigo"), paint(drawn, CRAYON)])
    if egg.gloss:
        broken = np.clip(gleam * cover * (0.8 + 0.4 * soft_noise(patch, 9, seed)), 0, 1)
        patch.glaze([paint(broken * egg.gloss * 0.85, "chinese_white")])


def _runs(ring: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The longest stretch of a ring, given twice over, whose points are kept."""
    breaks = np.flatnonzero(np.diff(kept.astype(int)))
    pieces = [piece for piece in np.split(np.arange(len(ring)), breaks + 1) if kept[piece[0]]]
    return [ring[max(pieces, key=len)]]


def paint_egg(plate: Plate, egg: Egg, sizes: dict[str, tuple[float, float]], seed: int) -> None:
    """One egg: its shadow, its colour, its marks, and then the crayon over them all."""
    shell = _shaped(egg, sizes)
    patch = egg_patch(plate, shell)
    _shadow(patch, shell, patch.filled([shell.outline()]), seed)
    _colour(patch, shell, egg, seed + 1)
    for n, marks in enumerate(egg.marks):
        _mark(patch, shell, marks, seed + 10 + n)
    _model(patch, shell, egg, seed + 2)


def _words(sizes: dict[str, tuple[float, float]]) -> tuple[list[Setting], list[Setting]]:
    """What is engraved on the plate, and what somebody has since pencilled on it."""
    engraved, pencilled = [], []
    for n, egg in enumerate(EGGS):
        shell = _shaped(egg, sizes)
        ring = shell.outline()
        x, foot = shell.x + shell.breadth * 0.03, float(ring[:, 1].max()) + 52
        name = Setting(egg.bird, 31, anchor=(x, foot), align="middle", face="engraver-italic")
        long, broad = (round(inches * 25.4) for inches in sizes[egg.bird])
        size = Setting(f"{long} \u00d7 {broad}", 23, anchor=(x, foot + 33), align="middle", face="engraver-roman")
        engraved += [name, size]
        corner = (float(ring[:, 0].max()) - 6, float(ring[:, 1].min()) + 12)
        pencilled.append(Setting(str(n + 1), 34, anchor=corner, face="notebook-cursive"))
    title = Setting(TITLE, 62, anchor=(SIZE / 2, HIGH - 150), align="middle", tracking=0.12, face="engraver-roman")
    note = Setting(NOTE, 27, anchor=(SIZE / 2, HIGH - 92), align="middle", face="engraver-italic")
    return [*engraved, title, note], pencilled


def _rule(plate: Plate) -> list[Setting]:
    """Fifty millimetres at the scale of the eggs, ruled in the corner, and the figures along it."""
    x, y = SIZE - 170 - 50 * MM, HIGH - 118
    ends = [np.array([[x, y], [x + 50 * MM, y]])]
    ticks = [np.array([[x + n * MM, y], [x + n * MM, y - (20 if n % 10 == 0 else 11)]]) for n in range(0, 51, 5)]
    window = plate.patch(x - 20, y - 40, x + 50 * MM + 20, y + 20)
    drawn = window.inked(ruled([*ends, *ticks], over_px=2.0, slack_px=0.4, seed=SEED), Pen.ruling(1.7), seed=SEED)
    window.glaze([paint(drawn * 0.9, INK)])
    figures = Setting("0", 22, anchor=(x, y + 30), align="middle", face="engraver-roman")
    others = [dataclasses.replace(figures, text=str(n), anchor=(x + n * MM, y + 30)) for n in (10, 20, 30, 40)]
    return [figures, *others, dataclasses.replace(figures, text="50 mm", anchor=(x + 50 * MM + 14, y + 30))]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the plate."""
    read = json.loads(DATA.read_text(encoding="utf-8"))
    sizes = {one["bird"]: (one["length_in"], one["breadth_in"]) for one in read}
    plate = Plate.blank(SIZE, HIGH, scale=size / SIZE, seed=SEED, style=PAPER)
    for n, egg in enumerate(EGGS):
        paint_egg(plate, egg, sizes, seed=SEED + 100 * n)
    engraved, pencilled = _words(sizes)
    write(plate, [*engraved, *_rule(plate)], ENGRAVED, seed=SEED)
    write(plate, pencilled, dataclasses.replace(PENCILLED, strength=0.7), seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "birds-eggs.png"
    save_image(np.clip(plate.image, 0, 1), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
