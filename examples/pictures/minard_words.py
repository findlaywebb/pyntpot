"""What is written on the march on Moscow: Minard's title and caption, his places and his numbers.

Every line of French is his, spelt as he spelt it. His caption is given whole but for one clause, where three points
stand: it says a millimetre is ten thousand men, which is so on his plate and not at our size. Below the border the
English is ours.

It is a helper, not a picture.
"""

import dataclasses

from data_by_hand_kit import in_a_line, raised, turned
from minard_plate import (
    COLD_NOTES,
    DEGREE,
    LARGER,
    LEFT,
    NUMBERS,
    PLACES,
    RIVER_NAMES,
    TOP,
    ZERO,
    on_page,
    place,
)

from pyntpot.letters import Setting

#: The coldest the table goes, in degrees Réaumur below zero.
COLDEST = 30
ROMAN, ITALIC, SCRIPT = "engraver-roman", "engraver-italic", "copperplate"
#: His caption, as it is broken here.
CAPTION = (
    (
        "Les nombres d'hommes présents sont représentés par les largeurs des zônes colorées ... ; ils sont"
        " de plus écrits en travers des zônes. Le rouge"
    ),
    (
        "désigne les hommes qui entrent en Russie, le noir ceux qui en sortent. -- Les renseignements"
        " qui ont servi à dresser la carte ont été puisés"
    ),
    (
        "dans les ouvrages de M.M. Thiers, de Ségur, de Fezensac, de Chambray et le journal inédit de"
        " Jacob, pharmacien de l'Armée depuis le 28 Octobre."
    ),
    (
        "Pour mieux faire juger à l'œil la diminution de l'armée, j'ai supposé que les corps du Prince"
        " Jérôme et du Maréchal Davoust qui avaient été"
    ),
    (
        "détachés sur Minsk et Mohilow et ont rejoint vers Orscha et Witebsk, avaient toujours marché"
        " avec l'armée."
    ),
)


def names() -> list[Setting]:
    """The places, the rivers, and the number of men written across the bands."""
    words = [Setting(t, 34, anchor=place(x, y), face=ITALIC) for t, x, y in PLACES]
    words.append(
        Setting(
            "MOSCOU",
            37,
            anchor=place(1199, 82),
            tracking=0.09,
            face=ROMAN,
        )
    )
    words += [Setting(t, 27, path=on_page(line), face=ITALIC) for t, line in RIVER_NAMES]
    for text, x, y, reads in NUMBERS:
        words.append(turned(Setting(text, 26, anchor=place(x, y), face=ITALIC), reads))
    return words


def table_words() -> list[Setting]:
    """What is written round the temperatures."""
    words: list[Setting] = []
    for text, x, y in COLD_NOTES:
        words += raised(Setting(text, 27, anchor=place(x, y), face=ROMAN))
    for d in (5, 10, 15, 20, 25, 30):
        at = place(1236.5, ZERO + d * DEGREE + 3)
        words.append(Setting(f"{d}" + " degrés" * (d == COLDEST), 23, anchor=at, face=ITALIC))
    first = Setting("TABLEAU GRAPHIQUE ", 50, place(526, 485), align="middle", face=ITALIC)
    second = dataclasses.replace(first, text="de la température en degrés du thermomètre ", size=48)
    third = dataclasses.replace(second, text="de Réaumur au dessous de zéro.", face=ROMAN)
    words += in_a_line([first, second, third])
    for text, x, y in (("Les Cosaques passent au galop", 27, 522), ("le Niémen gelé.", 15, 535)):
        words.append(Setting(text, 31, anchor=place(x, y), face=ITALIC))
    return words


def title() -> list[Setting]:
    """The title in a writing master's hand, whose chart it is after, and Minard's own caption."""
    middle = LEFT + 570 * LARGER
    head = (
        ("Carte Figurative ", 98),
        ("des pertes successives en hommes de l'Armée Française dans la campagne de ", 53),
        ("Russie 1812-1813.", 78),
    )
    words = [
        *in_a_line(
            [
                Setting(t, size, anchor=(middle, 150), align="middle", face=SCRIPT)
                for t, size in head
            ]
        ),
        Setting(
            "Dressée d'après M. Minard, Inspecteur Général des Ponts et Chaussées en retraite ; Paris, 1869.",
            46,
            anchor=(middle, 212),
            align="middle",
            face=SCRIPT,
        ),
    ]
    for n, row in enumerate(CAPTION):
        words.append(Setting(row, 40, anchor=(middle, 272 + 44 * n), align="middle", face=SCRIPT))
    return words


def foot() -> list[Setting]:
    """Ours, in English, under the border."""
    y = TOP + 594 * LARGER + 44
    left = "The march on Moscow, after Charles Joseph Minard, 1869. A band is as wide as the men on it are many."
    right = "One degree Réaumur is 1.25 degrees Celsius. The snow is ours."
    return [
        Setting(left, 29, anchor=(LEFT + 4, y), face=ITALIC),
        Setting(right, 29, anchor=(LEFT + 1305 * LARGER - 4, y), align="end", face=ITALIC),
    ]
