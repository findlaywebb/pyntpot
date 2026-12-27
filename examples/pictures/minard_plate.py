"""Where everything stands on Minard's plate of 1869: the roads, the rivers, the names and the numbers.

`data/history/minard.json` has how many men were at each place, and only roughly where the place was
drawn. The places here were read off a scan of the plate 1,280 pixels wide, and are in its
pixels; the names and dates are spelt as he spells them.

`on_page` puts one of them in the picture.

It is a helper, not a picture.
"""

from collections.abc import Sequence

import numpy as np

#: How many pixels of the scan a hundred thousand men take up, measured across the band at ten places.
MEN_PX = 24.4

#: How much larger the picture is than the scan, and where on the page that begins, in pixels.
LARGER, LEFT, TOP = 2.48, 88.0, 92.0

#: The road there, one place for each row of the main army's advance.
ADVANCE = (
    (72, 321),
    (140, 302),
    (222, 314),
    (262, 304),
    (318, 288.5),
    (418, 261),
    (433, 259),
    (491, 252.5),
    (545, 246),
    (625, 237.5),
    (770, 290),
    (893, 248),
    (1014, 135),
    (1085, 156),
    (1104, 161),
    (1229.5, 99),
)
#: And back again, one for each row of its retreat.
RETREAT = (
    (1242, 120),
    (1226, 128),
    (1219, 211),
    (1200, 221),
    (1075, 191),
    (988, 233),
    (902, 277),
    (785, 317),
    (660, 342),
    (565, 384.5),
    (502, 401),
    (486, 399),
    (408, 351),
    (362, 377),
    (318, 364),
    (205, 358),
    (120, 362),
    (105, 363),
    (88, 364),
)
#: The corps that left for Polotzk at Wilna: out, then south to the army at Bobr.
POLOTZK_OUT = ((59, 274), (137, 252), (224, 265), (329, 184), (402, 191), (511, 203))
POLOTZK_BACK = ((511, 203), (565, 384.5))
#: The corps that turned north, there and back.
NORTH_OUT = ((56, 264), (136, 242.5), (141, 154))
NORTH_BACK = ((133.5, 152), (118, 362))

#: The Niémen, the Bérésina, the river at Orscha and the Moskowa, each from its upper end.
RIVERS = (
    (
        (6, 251),
        (11, 253),
        (18, 250),
        (26, 244),
        (33, 242),
        (37, 246),
        (36, 252),
        (40, 256),
        (45, 257),
        (55, 255),
        (60, 259),
        (65, 265),
        (66, 274),
        (68, 280),
        (73, 286),
        (76, 295),
        (74, 304),
        (71, 309),
        (70, 313),
        (73, 320),
        (80, 325),
        (86, 327),
        (90, 333),
        (90, 342),
        (91, 351),
        (96, 360),
        (98, 368),
        (97, 375),
        (91, 384),
        (90, 390),
        (94, 397),
        (92, 404),
        (86, 414),
        (92, 421),
        (99, 427),
        (99, 436),
        (98, 440),
        (93, 446),
        (90, 454),
    ),
    (
        (438, 334),
        (443, 338),
        (450, 344),
        (457, 345),
        (463, 351),
        (473, 349),
        (476, 355),
        (483, 359),
        (485, 365),
        (482, 373),
        (486, 380),
        (486, 392),
        (487, 413),
        (492, 418),
        (492, 427),
        (499, 431),
        (500, 438),
        (503, 445),
        (503, 453),
    ),
    (
        (711, 311),
        (705, 317),
        (699, 318),
        (688, 318),
        (680, 319),
        (674, 320),
        (671, 327),
        (665, 333),
        (661, 338),
        (660, 345),
        (656, 354),
        (658, 363),
        (658, 374),
        (664, 377),
        (668, 386),
        (667, 398),
        (663, 405),
        (657, 411),
        (656, 420),
        (657, 425),
        (655, 433),
        (660, 441),
        (663, 449),
    ),
    (
        (1019, 75),
        (1026, 80),
        (1034, 88),
        (1035, 95),
        (1042, 101),
        (1047, 110),
        (1051, 114),
        (1058, 118),
        (1064, 117),
        (1068, 118),
        (1074, 119),
        (1081, 118),
        (1085, 126),
        (1090, 132),
        (1091, 143),
    ),
)
#: A river's name, and the line it is written along.
RIVER_NAMES = (
    ("Niémen", ((15, 247), (23, 240), (33, 237.5), (42, 239), (60, 244))),
    ("R.", ((46, 252), (56, 252))),
    ("Niémen", ((82, 418), (85, 394), (87, 380))),
    ("R.", ((88, 377), (91, 368))),
    ("Bérésina", ((441, 334), (455, 339), (475, 349))),
    ("R.", ((481, 354), (487, 359))),
    ("Moskowa", ((1023, 76), (1036, 87), (1046, 101), (1052, 112))),
    ("R.", ((1060, 113), (1070, 114.5))),
)

#: Each place as he spells it, and where its first letter stands.
PLACES = (
    ("Kowno", 79, 308),
    ("Wilna", 199, 304),
    ("Smorgoni", 315, 358),
    ("Molodezno", 344, 389),
    ("Gloubokoe", 389, 217),
    ("Minsk", 409, 445),
    ("Studienska", 458, 417),
    ("Polotzk", 483, 191),
    ("Bobr", 569, 396),
    ("Witebsk", 602, 229),
    ("Orscha", 650, 333),
    ("Mohilow", 660, 435),
    ("Smolensk", 760, 300),
    ("Dorogobouge", 858, 250),
    ("Wizma", 984, 254),
    ("Chjat", 999, 141),
    ("Mojaisk", 1104, 185),
    ("Tarantino", 1236, 186),
    ("Malo-jarosewli", 1207, 237),
)

#: The numbers written across the bands: where the middle of each is and the way it reads, in degrees.
NUMBERS = (
    ("422.000", 95, 222, -99),
    ("400.000", 172, 229, -93),
    ("22.000", 160, 168, 1),
    ("6.000", 118, 174, -2),
    ("60.000", 302, 227, 51),
    ("33.000", 411, 167, -84),
    ("175.000", 665, 206, -72),
    ("145.000", 797, 235, -72),
    ("127.100", 1041, 139, -78),
    ("100.000", 1102, 128, -83),
    ("100.000", 1189, 80, 60),
    ("100.000", 1256, 150, 61),
    ("96.000", 1176, 252, -80),
    ("87.000", 1042, 243, -108),
    ("55.000", 955, 282, -109),
    ("37.000", 853, 325, -108),
    ("24.000", 724, 356, -98),
    ("20.000", 612, 391, -113),
    ("50.000", 535, 424, -106),
    ("30.000", 515, 313, -9),
    ("28.000", 434, 396, -58),
    ("12.000", 334, 394, -87),
    ("14.000", 254, 385, -91),
    ("8.000", 213, 383, -90),
    ("4.000", 136, 384, -86),
    ("10.000", 111, 387, -88),
)

#: Where the table's zero lies, the depth of one degree Réaumur, and the double rule over it.
ZERO, DEGREE, RULE = 496.0, 2.41, 455.5
#: Where each row of the temperatures was drawn, from Moscou back to Wilna.
COLD_AT = (1231, 1148, 902, 785, 560, 480, 408, 355, 205)
#: What is written at each, and where; `^` lifts the letters after it, and the next `^` sets them down.
COLD_NOTES = (
    ("Zéro le 18 8.^bre^", 1234, 499),
    ("Pluie 24 8.^bre^", 1127, 514),
    ("-- 9.° le 9 9.^bre^", 877, 538),
    ("-- 21.° le 14 9.^bre^", 752, 564),
    ("-- 11.°", 547, 541),
    ("-- 20.° le 28 9.^bre^", 484, 556),
    ("-- 24.° le 1.^er^ X.^bre^", 398, 578),
    ("-- 30.° le 6 X.^bre^", 300, 588),
    ("-- 26.° le 7 X.^bre^", 160, 578),
)


def on_page(points: np.ndarray | Sequence[tuple[float, float]]) -> np.ndarray:
    """Places on Minard's plate, where they fall in the picture."""
    return np.asarray(points, np.float64) * LARGER + (LEFT, TOP)


def place(x: float, y: float) -> tuple[float, float]:
    """One place on Minard's plate, where it falls in the picture."""
    return x * LARGER + LEFT, y * LARGER + TOP
