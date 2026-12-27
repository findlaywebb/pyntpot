"""Galileo's record of Jupiter's moons, 7 January to 2 March 1610, as `four_moons.py` sets it out.

`LOOKS` is what he saw at his first look each night, `CLOUD` the nights he saw nothing, and `NOTES` the words for the
margin. They are taken from *The Sidereal Messenger* in the translation by Edward Stafford Carlos, 1880, whose text is
`data/astronomy/galileo-1610.json`. A night is its month and day. This module holds the record and paints nothing.
"""

#: Galileo's first look each night: hours after sunset, then each moon's distance from Jupiter in minutes
#: of arc, east positive, with + or - after it for one he called larger or smaller than the rest.
#: The first four nights have places from the ephemeris, for he gave no distances.
LOOKS = """
01-07 0.7 9.1+ 2.2 -5.4+
01-08 1.0 -2.0 -3.1 -4.8
01-10 1.0 7.7 3.7
01-11 1.0 5.7+ 4.8
01-12 1.0 2+ -2
01-13 1.0 2 -1 -2 -3
01-15 3.0 -2- -4 -6 -10+
01-16 1.0 0.67 -0.67 -8
01-17 0.5 3+ -11
01-18 0.33 8+ -10
01-19 2.0 6 -5 -9
01-20 1.25 1- -1- -2-
01-21 0.5 0.83- 1.67 2.5 -4
01-22 2.0 5 -1- -1.67- -7
01-23 0.67 2.67 9.67 -3.33
01-24 1.0 2 2.5 11.5
01-25 1.67 6+ 11+
01-26 0.67 5.33 11.33 -3
01-27 1.0 7-
01-30 1.0 2.5 -3 -4-
01-31 2.0 2.33 2.83 -10-
02-01 2.0 6 0.33- -8
02-02 1.0 6 -4 -12
02-03 7.0 1.5 -2 -12
02-04 2.0 3.67 0.67- -4 -10
02-06 1.0 2 -3
02-07 1.0 1 2
02-08 1.0 1.33- 5.33+ 5.67-
02-09 0.5 7+ 11- -4-
02-10 1.5 10- 0.33-
02-11 1.0 4 12 -4
02-12 0.67 0.67- 10 -1- -8
02-13 0.5 2 6- -3.95- -4+
02-15 1.0 0.83- 1.17- 3.17+
02-16 6.0 7 -5 -8
02-17 1.0 3+ -10
02-18 1.0 3 -2 -10
02-19 0.67 -7+ -13+
02-21 1.5 2- -3- -10-
02-25 1.5 4 8 -2
02-26 0.5 10- -6
02-27 1.07 10+ 0.5- -2.5- -3.5+
02-28 1.0 9 -2
03-01 0.67 2 3 3.33+ 7.33-
03-02 0.67 7+ 6.5- -2-
"""
#: The nights he could not see, and what he wrote of them.
CLOUD = {
    "01-09": "“clouds in every direction”",
    "01-14": "cloudy",
    "01-28": "cloud",
    "01-29": "cloud",
    "02-05": "cloudy",
    "02-14": "covered with clouds",
    "02-20": "cloudy",
    "02-22": "overcast",
    "02-23": "overcast",
    "02-24": "overcast",
}
#: What stands in the margin: his words in the quotation marks, and what the threads say outside them.
NOTES = {
    "01-07": "“three little stars, small but very bright”",
    "01-08": "“all west of Jupiter”. Callisto was far to the east, and he missed it",
    "01-10": "“two only”. Io was going behind",
    "01-11": "“moving about Jupiter, as Venus and Mercury round the Sun”",
    "01-13": "“For the first time four satellites were in view”",
    "01-17": "the eastern one “twice as large”: it was two, Europa and Ganymede",
    "01-27": "“a single satellite only”. The other three lay close about him",
    "02-07": "Europa and Callisto together, and taken for one",
    "02-19": "“Two satellites only”. Io and Europa lay close to the planet",
    "02-26": "“for the first time” he measures from a fixed star",
    "03-01": "“Four satellites, all on the east”",
}
