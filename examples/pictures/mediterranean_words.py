"""What is written on the chart of the Mediterranean: the ports, the seas, the islands, the title and the notes.

The ports are where Natural Earth's list of populated places has them, and have the names that English uses today. A port's
name begins a little way in from the shore and runs away from the sea, so that the water is left to the figures. It draws nothing.
"""

import numpy as np
from engraved_land_kit import spread
from engraved_sea_kit import inland

from pyntpot import atlas
from pyntpot.letters import Setting

ROMAN, ITALIC = "engraver-roman", "engraver-italic"

#: The ports: a name, where it is, and which way its name runs, in degrees round from east.
PORTS = (
    ("Gibraltar", (-5.38, 36.13), 86),
    ("Malaga", (-4.42, 36.72), 86),
    ("Cartagena", (-0.98, 37.60), 148),
    ("Alicante", (-0.48, 38.35), 170),
    ("Valencia", (-0.40, 39.49), 180),
    ("Barcelona", (2.18, 41.39), 130),
    ("Marseille", (5.37, 43.29), 90),
    ("Toulon", (5.92, 43.13), 75),
    ("Nice", (7.26, 43.72), 90),
    ("Genoa", (8.93, 44.41), 80),
    ("Livorno", (10.30, 43.55), 25),
    ("Civitavecchia", (11.80, 42.10), 33),
    ("Naples", (14.24, 40.84), 50),
    ("Ancona", (13.50, 43.60), 200),
    ("Venice", (12.33, 45.44), 150),
    ("Trieste", (13.80, 45.65), 18),
    ("Split", (16.47, 43.52), 45),
    ("Dubrovnik", (18.09, 42.66), 45),
    ("Durres", (19.45, 41.32), 10),
    ("Bari", (16.87, 41.11), 205),
    ("Taranto", (17.23, 40.51), 178),
    ("Patras", (21.73, 38.23), 290),
    ("Thessaloniki", (22.88, 40.70), 60),
    ("Kavala", (24.40, 40.94), 75),
    ("Istanbul", (29.01, 41.11), 171),
    ("Izmir", (27.15, 38.44), 10),
    ("Antalya", (30.70, 36.89), 80),
    ("Mersin", (34.62, 36.80), 90),
    ("Latakia", (35.78, 35.54), 0),
    ("Beirut", (35.51, 33.87), 0),
    ("Haifa", (34.98, 32.82), 338),
    ("Jaffa", (34.77, 32.08), 0),
    ("Gaza", (34.45, 31.53), 330),
    ("Port Said", (32.29, 31.26), 318),
    ("Damietta", (31.82, 31.42), 246),
    ("Alexandria", (29.95, 31.20), 218),
    ("Tobruk", (23.96, 32.08), 270),
    ("Derna", (22.64, 32.76), 270),
    ("Benghazi", (20.06, 32.12), 0),
    ("Sirte", (16.59, 31.21), 260),
    ("Misrata", (15.10, 32.38), 225),
    ("Tripoli", (13.18, 32.89), 265),
    ("Gabes", (10.10, 33.90), 190),
    ("Sfax", (10.72, 34.75), 180),
    ("Tunis", (10.18, 36.80), 222),
    ("Bizerte", (9.85, 37.29), 236),
    ("Annaba", (7.76, 36.92), 255),
    ("Bejaia", (5.07, 36.76), 262),
    ("Algiers", (3.05, 36.77), 255),
    ("Oran", (-0.62, 35.71), 262),
    ("Melilla", (-2.95, 35.30), 262),
    ("Ceuta", (-5.31, 35.89), 250),
)
#: How far in from the shore a name begins, in pixels, and the one that has to look for its room.
SET_IN, FARTHER = 20, {"Istanbul": 70}
#: Names that lie level: what they are, their size, their face, where they stand and which end is there.
LEVEL = (
    ("Majorca", 24, ITALIC, (3.05, 38.93), "middle"),
    ("Minorca", 24, ITALIC, (4.35, 40.25), "middle"),
    ("Ibiza", 24, ITALIC, (1.15, 38.9), "end"),
    ("CORSICA", 22, ROMAN, (8.4, 42.32), "end"),
    ("Malta", 24, ITALIC, (14.8, 35.75), "start"),
    ("Corfu", 24, ITALIC, (19.55, 39.3), "end"),
    ("Rhodes", 24, ITALIC, (28.35, 35.82), "start"),
    ("Gulf of Lions", 25, ITALIC, (4.5, 42.7), "middle"),
    ("Gulf of Sidra", 26, ITALIC, (18.2, 31.35), "middle"),
    ("Calypso Deep", 25, ITALIC, (20.55, 36.5), "end"),
)
#: Names in capitals along a bow.
SPREAD = (
    ("SARDINIA", 26, ROMAN, ((9.02, 40.85), (9.0, 40.1), (9.02, 39.3))),
    ("SICILY", 26, ROMAN, ((13.35, 37.75), (14.1, 37.55), (14.85, 37.5))),
    ("CRETE", 22, ROMAN, ((23.9, 34.62), (24.8, 34.56), (25.7, 34.56))),
    ("CYPRUS", 22, ROMAN, ((32.4, 34.32), (33.1, 34.3), (33.9, 34.45))),
    ("TYRRHENIAN SEA", 34, ITALIC, ((10.6, 41.3), (12.3, 40.1), (14.6, 39.3))),
    ("ADRIATIC SEA", 34, ITALIC, ((13.6, 44.5), (15.6, 42.95), (18.2, 41.7))),
    ("IONIAN SEA", 38, ITALIC, ((17.0, 38.1), (18.6, 37.55), (20.5, 37.35))),
    ("AEGEAN SEA", 26, ITALIC, ((23.35, 36.0), (24.9, 35.95), (26.5, 35.8))),
    ("BLACK SEA", 46, ITALIC, ((29.7, 43.9), (32.2, 43.3), (35.2, 43.4))),
    ("LEVANTINE SEA", 40, ITALIC, ((26.9, 32.9), (29.8, 32.35), (32.8, 32.7))),
    ("BALEARIC SEA", 34, ITALIC, ((3.1, 37.85), (5.3, 37.95), (7.5, 38.05))),
)


def named(on: atlas.MapPanel, shores: list[np.ndarray]) -> tuple[list[Setting], list[np.ndarray]]:
    """Every name on the chart, and the places of the ports on the shore."""
    words: list[Setting] = []
    spots = []
    points = np.concatenate(shores)
    for text, (lng, lat), way in PORTS:
        place = on.at(lng, lat)[0]
        shore = points[np.hypot(*(points - place).T).argmin()]
        word = Setting(text, 23, anchor=(0, 0), face=ITALIC, tracking=0.02)
        words.append(inland(word, shore, way, off=FARTHER.get(text, SET_IN)))
        spots.append(shore[None])
    for text, size, face, through in SPREAD:
        word = Setting(text, size, anchor=(0, 0), face=face)
        words += spread(word, on.at(*np.transpose(through)))
    for text, size, face, (lng, lat), align in LEVEL:
        x, y = on.at(lng, lat)[0]
        words.append(Setting(text, size, anchor=(x, y), align=align, face=face, tracking=0.02))
    return words, spots


def titled(frame: tuple[float, float, float, float]) -> list[Setting]:
    """The title on the empty land, and the notes under the chart."""
    middle = 660.0
    rows = (
        ("THE MEDITERRANEAN", 66, 1350, ROMAN, 0.12),
        ("with its depths in metres", 38, 1410, ITALIC, 0.02),
        ("after William Heather's chart of 1797", 29, 1463, ITALIC, 0.02),
    )
    words = [
        Setting(text, size, anchor=(middle, y), align="middle", face=face, tracking=wide)
        for text, size, y, face, wide in rows
    ]
    left, _, right, foot = frame
    low = foot + 130
    said = "The depths are from a grid made in 2022, and not from a lead line. Not for finding a way at sea."
    source = "Depths: NOAA, ETOPO 2022. Coasts: Natural Earth. Drawn in 2026."
    return [
        *words,
        Setting(said, 27, anchor=(left, low), align="start", face=ITALIC),
        Setting(source, 27, anchor=(right, low), align="end", face=ITALIC),
    ]
