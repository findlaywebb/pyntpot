"""What each of the thirty-four eggs looks like: Howard Saunders's words of 1899, turned into pigments and marks.

Above each egg stands what the Manual says of it. `Egg` holds how that is painted: the ground a mixture of pigments, and
the markings from the first laid to the last. How pointed an egg is and where it lies on the plate are the
painter's own. `birds_eggs.py` paints them.

It is a helper, not a picture.
"""

import dataclasses

from egg_kit import Kind, Marks

#: What the marks are mixed from: the grey and lilac that lie under the shell's last coat, and the browns on it.
ASH = {"paynes_grey": 0.30, "perylene_maroon": 0.10}
LILAC = {"paynes_grey": 0.22, "quinacridone_rose": 0.10}
UMBER = {"burnt_sienna": 0.55, "indigo": 0.62}
OLIVE = {"raw_sienna": 0.45, "indigo": 0.42}
RUST = {"burnt_sienna": 0.75, "raw_sienna": 0.2}
RED = {"burnt_sienna": 0.42, "quinacridone_rose": 0.10}
BLACK = {"indigo": 0.95, "burnt_sienna": 0.75}
PURPLE = {"perylene_maroon": 0.62, "indigo": 0.45}
#: Marks strewn a little thicker towards the blunt end.
EVEN = (0.6, 0.35, 1.0)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Egg:
    """One egg on the plate: where it lies, how it is shaped, and how Saunders's sentence is painted.

    `turn` is the way its blunt end points, in degrees clockwise from the right, `blunt` and `oblong` are the two
    numbers of its curve, `gloss` is how bright a gleam it has, and `aside` is how far its name is set off its middle.
    """

    bird: str
    at: tuple[float, float]
    turn: float
    blunt: float
    ground: dict[str, float]
    marks: tuple[Marks, ...] = ()
    oblong: float = 0.0
    gloss: float = 0.0
    aside: float = 0.0


def _marks(
    kind: Kind,
    count: int,
    size: tuple[float, float],
    mix: dict[str, float],
    zone: tuple[float, float, float] = EVEN,
) -> Marks:
    """Marks of one kind, their size in millimetres, crowded as a zone says: where, how wide, and how many elsewhere."""
    return Marks(
        kind=kind, count=count, size_mm=size, mix=mix, zone=zone[0], reach=zone[1], spread=zone[2]
    )


EGGS = (
    # Not in the Manual's sentence as scanned; it says only that a Razorbill's is less pear-shaped and less green.
    Egg(
        bird="Common guillemot",
        at=(345, 580),
        turn=-84,
        blunt=0.32,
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
        bird="Razorbill",
        at=(842, 590),
        turn=-101,
        blunt=0.25,
        ground={"raw_sienna": 0.13, "burnt_sienna": 0.06},
        marks=(
            _marks("blotch", 46, (0.8, 3.0), ASH, (0.6, 0.35, 0.6)),
            _marks(
                "blotch",
                60,
                (0.6, 3.6),
                {"burnt_sienna": 0.85, "perylene_maroon": 0.45},
                (0.58, 0.17, 0.12),
            ),
            _marks("blotch", 46, (0.5, 4.2), BLACK, (0.62, 0.16, 0.14)),
            _marks("spot", 90, (0.2, 0.9), UMBER, (0.4, 0.5, 0.9)),
        ),
    ),
    # "dull greyish-white ... streaked, blotched, or even richly suffused with shades of reddish brown and lilac"
    Egg(
        bird="Golden eagle",
        at=(1430, 600),
        turn=-70,
        blunt=0.06,
        ground={"raw_sienna": 0.05, "paynes_grey": 0.07},
        marks=(
            _marks("blotch", 40, (1.2, 5.0), LILAC, (0.3, 0.6, 0.7)),
            _marks(
                "blotch",
                90,
                (0.5, 4.6),
                {"burnt_sienna": 0.50, "raw_sienna": 0.22},
                (0.55, 0.42, 0.35),
            ),
            _marks("streak", 40, (3, 11), {"burnt_sienna": 0.6}, (0.5, 0.5, 0.6)),
            _marks("spot", 150, (0.2, 0.9), RUST, (0.4, 0.6, 0.9)),
        ),
    ),
    # "uniform bluish-green"
    Egg(
        bird="Common heron",
        at=(1995, 560),
        turn=-112,
        blunt=0.05,
        ground={"cerulean": 0.40, "sap_green": 0.17},
    ),
    # "yellowish stone-colour, spotted and scrolled with ash-grey and dark brown"
    Egg(
        bird="Oyster-catcher",
        at=(2500, 535),
        turn=-78,
        blunt=0.19,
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
        bird="Kittiwake gull",
        at=(2985, 585),
        turn=-96,
        blunt=0.19,
        ground={"yellow_ochre": 0.15, "paynes_grey": 0.12},
        marks=(
            _marks("blotch", 64, (0.6, 2.6), ASH, (0.5, 0.3, 0.4)),
            _marks(
                "blotch", 58, (0.4, 2.6), {"burnt_sienna": 0.72, "indigo": 0.3}, (0.55, 0.2, 0.25)
            ),
            _marks("spot", 60, (0.2, 0.7), UMBER, (0.3, 0.6, 0.8)),
        ),
    ),
    # "yellowish stone-colour handsomely blotched and spotted with rich brownish-black"
    Egg(
        bird="Golden plover",
        at=(330, 1290),
        turn=-75,
        blunt=0.29,
        ground={"yellow_ochre": 0.26, "raw_sienna": 0.10},
        marks=(
            _marks("blotch", 30, (0.6, 2.0), ASH),
            _marks(
                "blotch", 76, (0.5, 3.4), {"burnt_sienna": 0.85, "indigo": 0.85}, (0.6, 0.3, 0.4)
            ),
            _marks("spot", 90, (0.2, 0.9), UMBER),
        ),
    ),
    # "from olive-green to stone-buff ... the blotches being blackish-brown"
    Egg(
        bird="Lapwing",
        at=(745, 1250),
        turn=-104,
        blunt=0.28,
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
        bird="Raven",
        at=(1190, 1290),
        turn=-86,
        blunt=0.13,
        ground={"cerulean": 0.28, "sap_green": 0.18, "raw_sienna": 0.05},
        marks=(
            _marks("blotch", 60, (0.4, 1.6), {"paynes_grey": 0.3, "sap_green": 0.15}),
            _marks("streak", 130, (1.2, 4.5), OLIVE, (0.6, 0.45, 0.8)),
            _marks("spot", 300, (0.2, 0.9), OLIVE, (0.6, 0.45, 0.8)),
            _marks("spot", 60, (0.2, 0.8), UMBER, (0.6, 0.4, 0.6)),
        ),
    ),
    # "white ... rather smooth in surface and nearly round in shape"
    Egg(
        bird="Tawny owl",
        at=(1625, 1225),
        turn=-60,
        blunt=0.02,
        ground={"yellow_ochre": 0.02},
        gloss=0.5,
    ),
    # "usually brownish-red, but sometimes have a mottled yellowish-white ground-colour"
    Egg(
        bird="Kestrel",
        at=(2060, 1250),
        turn=-95,
        blunt=0.06,
        ground={"raw_sienna": 0.24, "burnt_sienna": 0.14},
        marks=(
            _marks(
                "blotch",
                150,
                (0.5, 3.2),
                {"burnt_sienna": 0.52, "perylene_maroon": 0.12},
                (0.3, 0.8, 1.0),
            ),
            _marks("spot", 300, (0.2, 1.0), {"burnt_sienna": 0.72, "perylene_maroon": 0.16}),
        ),
    ),
    # "pale bluish-white, blotched, mottled, and often zoned with various shades of reddish-brown"
    Egg(
        bird="Sparrow-hawk",
        at=(2430, 1215),
        turn=-113,
        blunt=0.06,
        ground={"cerulean": 0.09, "paynes_grey": 0.03},
        marks=(
            _marks("blotch", 26, (0.6, 2.2), LILAC, (0.3, 0.4, 0.4)),
            _marks(
                "blotch",
                60,
                (0.5, 3.6),
                {"burnt_sienna": 0.75, "perylene_maroon": 0.28},
                (0.28, 0.2, 0.12),
            ),
            _marks("spot", 90, (0.2, 1.0), RUST, (0.3, 0.5, 0.5)),
        ),
    ),
    # "buffish-white ground-colour, mottled with rich red or brown"
    Egg(
        bird="Red grouse",
        at=(2790, 1265),
        turn=-83,
        blunt=0.10,
        ground={"yellow_ochre": 0.16, "raw_sienna": 0.07},
        marks=(
            _marks(
                "blotch",
                180,
                (0.4, 2.2),
                {"burnt_sienna": 0.66, "perylene_maroon": 0.5},
                (0.2, 0.9, 1.2),
            ),
            _marks(
                "spot",
                340,
                (0.2, 0.8),
                {"burnt_sienna": 0.6, "perylene_maroon": 0.4},
                (0.2, 0.9, 1.2),
            ),
        ),
    ),
    # "from dull grey to stone-buff, blotched with bluish-ash and dark brown"
    Egg(
        bird="Common tern",
        at=(3130, 1225),
        turn=-99,
        blunt=0.17,
        ground={"yellow_ochre": 0.20, "paynes_grey": 0.07},
        marks=(
            _marks("blotch", 42, (0.5, 1.7), {"paynes_grey": 0.42}, (0.5, 0.4, 0.6)),
            _marks("blotch", 60, (0.3, 1.9), UMBER, (0.55, 0.3, 0.5)),
            _marks("spot", 60, (0.15, 0.6), BLACK),
        ),
    ),
    # "bluish-green, blotched and streaked with olive-brown"
    Egg(
        bird="Rook",
        at=(290, 1815),
        turn=-97,
        blunt=0.14,
        ground={"cerulean": 0.24, "sap_green": 0.20},
        marks=(
            _marks("blotch", 40, (0.4, 1.4), ASH),
            _marks("streak", 70, (1.2, 4.0), OLIVE),
            _marks("blotch", 90, (0.4, 1.8), OLIVE, (0.6, 0.4, 0.8)),
        ),
    ),
    # "greyish-white ... spotted and streaked with several shades of dark grey and pale brown"
    Egg(
        bird="Chough",
        at=(610, 1770),
        turn=-79,
        blunt=0.13,
        ground={"yellow_ochre": 0.06, "paynes_grey": 0.05},
        marks=(
            _marks("spot", 80, (0.3, 1.0), ASH),
            _marks("spot", 110, (0.2, 1.0), {"raw_sienna": 0.42, "paynes_grey": 0.22}),
            _marks("streak", 40, (1, 3), {"paynes_grey": 0.55, "burnt_sienna": 0.2}),
        ),
    ),
    # "pear-shaped, and of a stone-buff colour, spotted with black"
    Egg(
        bird="Ringed plover",
        at=(960, 1845),
        turn=-70,
        blunt=0.30,
        ground={"yellow_ochre": 0.19, "burnt_sienna": 0.05},
        marks=(
            _marks("spot", 26, (0.3, 0.8), ASH),
            _marks("spot", 100, (0.2, 0.9), BLACK, (0.5, 0.5, 0.8)),
        ),
    ),
    # "reddish-buff, rather minutely spotted with two shades of brown"
    Egg(
        bird="Common sandpiper",
        at=(1255, 1790),
        turn=-103,
        blunt=0.29,
        ground={"raw_sienna": 0.20, "burnt_sienna": 0.09},
        marks=(
            _marks(
                "spot", 110, (0.2, 0.9), {"raw_sienna": 0.4, "burnt_sienna": 0.3}, (0.5, 0.45, 0.7)
            ),
            _marks("spot", 120, (0.2, 0.8), UMBER, (0.55, 0.4, 0.6)),
        ),
    ),
    # "oblong and equally rounded at each end; and creamy-white, marbled and veined with brownish-black and lilac-grey"
    Egg(
        bird="Nightjar",
        at=(1570, 1835),
        turn=-88,
        blunt=0.0,
        oblong=0.05,
        ground={"yellow_ochre": 0.06},
        marks=(
            _marks("scrawl", 34, (4, 12), LILAC, (0.0, 2.0, 1.0)),
            _marks("blotch", 26, (0.6, 2.2), LILAC, (0.0, 2.0, 1.0)),
            _marks("scrawl", 22, (3, 11), {"burnt_sienna": 0.4, "indigo": 0.42}, (0.0, 2.0, 1.0)),
        ),
    ),
    # "oval, rough in texture, and dead-white"
    Egg(
        bird="Swift",
        at=(1845, 1780),
        turn=-99,
        blunt=0.05,
        oblong=0.03,
        ground={"paynes_grey": 0.02},
    ),
    # "roundish glossy-white"
    Egg(
        bird="Kingfisher",
        at=(2085, 1830),
        turn=-72,
        blunt=0.05,
        ground={"quinacridone_rose": 0.012},
        gloss=1.0,
    ),
    # "greenish- to tawny-white, blotched with reddish-brown and lilac"
    Egg(
        bird="Mistle-thrush",
        at=(2390, 1770),
        turn=-94,
        blunt=0.12,
        ground={"raw_sienna": 0.09, "sap_green": 0.05},
        marks=(
            _marks("blotch", 26, (0.4, 1.4), LILAC),
            _marks("blotch", 44, (0.3, 1.6), RUST),
            _marks("spot", 50, (0.15, 0.5), RUST),
        ),
    ),
    # "greenish-blue, flecked and spotted with reddish-brown; bolder and handsomer as a rule than those of the Blackbird"
    Egg(
        bird="Ring-ouzel",
        at=(2680, 1840),
        turn=-80,
        blunt=0.13,
        ground={"cerulean": 0.33, "sap_green": 0.12},
        marks=(
            _marks(
                "blotch", 70, (0.3, 1.5), {"burnt_sienna": 0.6, "raw_sienna": 0.1}, (0.5, 0.5, 0.8)
            ),
            _marks("spot", 80, (0.15, 0.6), {"burnt_sienna": 0.6}),
        ),
    ),
    # "a shining greenish-blue, blotched with black or rusty-brown"
    Egg(
        bird="Song-thrush",
        at=(2950, 1775),
        turn=-98,
        blunt=0.12,
        ground={"cerulean": 0.60, "sap_green": 0.10},
        marks=(_marks("spot", 34, (0.2, 0.9), BLACK, (0.66, 0.3, 0.12)),),
        gloss=0.8,
    ),
    # "dull grey, thickly mottled and often zoned with olive-brown"
    Egg(
        bird="Sky-lark",
        at=(3190, 1835),
        turn=-84,
        blunt=0.12,
        ground={"yellow_ochre": 0.08, "paynes_grey": 0.13},
        marks=(
            _marks("spot", 420, (0.15, 0.7), OLIVE, (0.6, 0.25, 0.8)),
            _marks("blotch", 60, (0.3, 1.0), OLIVE, (0.62, 0.14, 0.2)),
        ),
    ),
    # "mostly of an olive-brown"
    Egg(
        bird="Nightingale",
        at=(430, 2188),
        turn=-93,
        blunt=0.12,
        ground={"raw_sienna": 0.36, "sap_green": 0.34, "burnt_sienna": 0.10},
        gloss=0.4,
    ),
    # "usually white with light reddish blotches"
    Egg(
        bird="Redbreast",
        at=(752, 2264),
        turn=-70,
        blunt=0.13,
        ground={"raw_sienna": 0.05},
        marks=(
            _marks("blotch", 80, (0.2, 1.0), RED, (0.6, 0.35, 0.6)),
            _marks("spot", 120, (0.12, 0.4), RED),
        ),
    ),
    # "a pale greenish-blue, clouded with reddish- and spotted with purplish-brown"
    Egg(
        bird="Chaffinch",
        at=(1090, 2192),
        turn=-104,
        aside=-66,
        blunt=0.14,
        ground={"cerulean": 0.20, "sap_green": 0.06},
        marks=(
            _marks("blotch", 16, (0.6, 2.0), {"burnt_sienna": 0.16, "quinacridone_rose": 0.08}),
            _marks("spot", 24, (0.2, 0.8), PURPLE, (0.6, 0.4, 0.5)),
            _marks("streak", 8, (1, 3), PURPLE),
        ),
    ),
    # "a clear greenish-blue, speckled and streaked with purplish-grey and dark brownish-purple ... at the larger end"
    Egg(
        bird="Bullfinch",
        at=(1206, 2234),
        turn=-66,
        aside=84,
        blunt=0.15,
        ground={"cerulean": 0.36, "sap_green": 0.08},
        marks=(
            _marks("spot", 24, (0.2, 0.7), LILAC, (0.7, 0.2, 0.1)),
            _marks("spot", 34, (0.15, 0.6), PURPLE, (0.72, 0.18, 0.08)),
            _marks("streak", 9, (1, 2.6), PURPLE, (0.72, 0.18, 0.05)),
        ),
    ),
    # "a yellowish clay-colour, clouded or mottled with a brownish-shade, and often streaked ... with black hair-lines"
    Egg(
        bird="Sedge-warbler",
        at=(1560, 2272),
        turn=-28,
        blunt=0.12,
        ground={"yellow_ochre": 0.30, "raw_sienna": 0.10},
        marks=(
            _marks(
                "spot", 300, (0.12, 0.5), {"raw_sienna": 0.4, "paynes_grey": 0.18}, (0.3, 1.0, 1.0)
            ),
            _marks("scrawl", 5, (2, 6), BLACK, (0.75, 0.15, 0.0)),
        ),
    ),
    # "white, generally spotted with red"
    Egg(
        bird="Wren",
        at=(1838, 2190),
        turn=-98,
        blunt=0.13,
        ground={"raw_sienna": 0.03},
        marks=(
            _marks(
                "spot",
                80,
                (0.12, 0.4),
                {"burnt_sienna": 0.6, "quinacridone_rose": 0.12},
                (0.65, 0.25, 0.3),
            ),
        ),
    ),
    # "white, spotted with light red - more minutely than those of our other Tits"
    Egg(
        bird="Blue titmouse",
        at=(2125, 2258),
        turn=-81,
        blunt=0.14,
        ground={"raw_sienna": 0.03},
        marks=(
            _marks(
                "spot",
                90,
                (0.1, 0.32),
                {"burnt_sienna": 0.5, "quinacridone_rose": 0.1},
                (0.6, 0.3, 0.5),
            ),
        ),
    ),
    # "white, generally more or less speckled and streaked with light red"
    Egg(
        bird="Long-tailed titmouse",
        at=(2520, 2196),
        turn=-122,
        blunt=0.10,
        ground={"raw_sienna": 0.03},
        marks=(_marks("spot", 60, (0.1, 0.35), RED, (0.65, 0.22, 0.2)),),
    ),
    # "buff-white, minutely freckled, especially at the larger end, with reddish-brown"
    Egg(
        bird="Golden-crested wren",
        at=(2800, 2270),
        turn=-88,
        blunt=0.12,
        ground={"yellow_ochre": 0.12, "burnt_sienna": 0.04},
        marks=(
            _marks(
                "spot",
                220,
                (0.08, 0.25),
                {"burnt_sienna": 0.35, "raw_sienna": 0.2},
                (0.75, 0.2, 0.2),
            ),
        ),
    ),
)
