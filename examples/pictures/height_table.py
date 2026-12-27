"""Where each mountain stands on the comparative plate, and what kind of mountain it is.

`WORLD` has a `Place` for each of the great mountains and `BRITISH` one for each hill along the front, by the names of
`data/history/heights.json`. What is measured is not here: a place says how far across the page a summit is and
which row it is in, and nothing about how high. `CALLED` is what is written where that is not the name in the file.

It is a helper, not a picture.
"""

import dataclasses


@dataclasses.dataclass(frozen=True)
class Place:
    """Where a mountain stands, and its look: see `mountain_kit.Peak`, which takes the same names.

    `snow` is in metres here. `aside` moves its label from over the summit, across and down.
    """

    x: float
    kind: str = "horn"
    rank: int = 0
    broad: float = 0.7
    snow: float = 20_000
    cut: float = 0.5
    turned: bool = False
    aside: tuple[float, float] = (0.0, 0.0)


WORLD = {
    "Mount Everest": Place(690, "horn", 0, 0.60, 5300),
    "K2": Place(1085, "horn", 0, 0.52, 5000),
    "Aconcagua": Place(372, "ridge", 1, 0.62, 4700),
    "Chimborazo": Place(1490, "dome", 1, 0.80, 4700),
    "Denali": Place(885, "twin", 2, 0.66, 2300, aside=(-8, 0)),
    "Cotopaxi": Place(1800, "cone", 1, 0.86, 4750, 0.22),
    "Mount Kilimanjaro": Place(2125, "table", 1, 0.98, 5000, 0.30, aside=(-92, 0)),
    "Mount Elbrus": Place(1285, "twin", 2, 0.74, 3500, 0.35),
    "Popocatépetl": Place(1650, "cone", 2, 0.80, 4700, 0.24),
    "Mount Ararat": Place(1960, "twin", 2, 0.80, 4100, 0.35),
    "Mont Blanc": Place(545, "dome", 3, 0.86, 2700),
    "Matterhorn": Place(1120, "horn", 3, 0.50, 2900),
    "Jungfrau": Place(1440, "ridge", 3, 0.74, 2700),
    "Mount Fuji": Place(2420, "cone", 2, 1.02, 2900, 0.16),
    "Aoraki / Mount Cook": Place(2640, "ridge", 2, 0.70, 2000),
    "Teide": Place(800, "cone", 4, 0.95, cut=0.26),
    "Mount Etna": Place(1810, "cone", 3, 1.25, 2900, 0.20),
    "Mount Olympus": Place(2872, "ridge", 3, 0.95, 2600, 0.45, turned=True),
    "Mount Vesuvius": Place(3010, "cone", 4, 1.15, cut=0.20),
}
CALLED = {
    "Mount Everest": "Everest",
    "Mount Kilimanjaro": "Kilimanjaro",
    "Mount Elbrus": "Elbrus",
    "Mount Ararat": "Ararat",
    "Mount Fuji": "Fuji",
    "Aoraki / Mount Cook": "Aoraki",
    "Mount Etna": "Etna",
    "Mount Olympus": "Olympus",
    "Mount Vesuvius": "Vesuvius",
    "Amazon River": "Amazon",
    "Congo River": "Congo",
    "Lena River": "Lena",
    "Mississippi River": "Mississippi",
    "Indus River": "Indus",
    "Murray River": "Murray",
    "Mackenzie River": "Mackenzie",
}
#: The British hills from the left, the farther row and then the nearer, each with its kind.
FAR_ROW = (
    ("Ben Macdui", "dome"),
    ("Cairn Toul", "horn"),
    ("Ben Nevis", "ridge"),
    ("Braeriach", "dome"),
    ("Ben Lawers", "dome"),
    ("Liathach", "ridge"),
    ("Yr Wyddfa", "horn"),
    ("Ben More", "horn"),
    ("Schiehallion", "cone"),
    ("Glyder Fawr", "ridge"),
    ("Sgùrr Alasdair", "ridge"),
    ("Scafell Pike", "dome"),
    ("An Teallach", "ridge"),
    ("Ben Lomond", "horn"),
    ("Helvellyn", "dome"),
)
NEAR_ROW = (
    ("Skiddaw", "dome"),
    ("Tryfan", "ridge"),
    ("Cadair Idris", "ridge"),
    ("Aran Fawddwy", "horn"),
    ("Great Gable", "dome"),
    ("Cross Fell", "dome"),
    ("Slieve Donard", "dome"),
    ("Goat Fell", "horn"),
    ("Pen y Fan", "horn"),
    ("Merrick", "dome"),
    ("The Cheviot", "dome"),
    ("Whernside", "dome"),
    ("Ingleborough", "table"),
    ("Pen-y-ghent", "table"),
    ("Kinder Scout", "table"),
)


def _british() -> dict[str, Place]:
    """The two rows along the front, a little uneven in their spacing."""
    out = {}
    for row, (hills, first, rank) in enumerate(((FAR_ROW, 330, 5), (NEAR_ROW, 432, 6))):
        for n, (name, kind) in enumerate(hills):
            stray = 13 * ((n * 7 + row * 3) % 5 - 2) / 2
            broad = {"ridge": 1.35, "horn": 1.25, "table": 1.7}.get(kind, 1.6)
            out[name] = Place(first + 202 * n + stray, kind, rank, broad, cut=0.4)
    return out


BRITISH = _british()
