"""What rivers and lakes are called: the carried set's own names mended, and the others that they are found by.

Key functions: `river_name` and `lake_names`, what one of the set's is called here; `water_key`, a name without its "River" or its "Lac".

A name is matched whatever its case and accents, as a country's is. The set has a river's name in English and in the language of
the place, and most lakes' in one of the two.

Invariants: two names of one river that the set has, such as "Huang" and "Yellow", come out as one; one name of two rivers stays one, and
`SHARED_RIVERS` says where each is.
"""

from pyntpot.atlas.country_names import told_apart

#: What a river is called here, by what the set calls it in English: names cut short, and a second one for the same river.
_RIVERS = {
    "Bahr el Zeraf": "Bahr ez Zeraf",
    "Grande": "Rio Grande",
    "Great Bear": "Great Bear River",
    "Huang": "Yellow River",
    "Little Yenisei": "Little Yenisey",
    "Mahäna Nadï": "Mahanadi",
    "Negro": "Rio Negro",
    "Orange": "Orange River",
    "Paraná River": "Paraná",
    "Pilcomayo River": "Pilcomayo",
    "R. des Outaouais": "Ottawa River",
    "Ottawa": "Ottawa River",
    "Red": "Red River",
    "Syr Dar": "Syr Darya",
    "Yellow": "Yellow River",
}
#: Other names of a river, by the one it has here.
_RIVERS_TOO = {
    "Amu Darya": ("Oxus",),
    "Congo": ("Zaire",),
    "Ganges": ("Ganga",),
    "Salween": ("Thanlwin",),
    "Xi": ("Pearl River",),
    "Yangtze": ("Chang Jiang", "Yangzi"),
    "Yellow River": ("Huang He",),
}
#: Where each river is of a name that several have, the longest first: they are told apart as "Colorado, Argentina".
SHARED_RIVERS = {
    "Colorado": ("United States", "Argentina"),
    "Fitzroy": ("Queensland", "Western Australia"),
    "Han": ("China", "South Korea"),
    "Mackenzie": ("Canada", "Australia"),
    "Rio Grande": ("United States", "Brazil", "Bolivia"),
    "Rio Negro": ("Brazil", "Argentina", "Uruguay"),
    "San Juan": ("Argentina", "Nicaragua"),
}
#: What a lake is called here and is found by, by what the set calls it.
_LAKES = {
    "Buhayrat ath Tharthar": ("Lake Tharthar",),
    "Inarijrvi": ("Lake Inari", "Inarijärvi"),
    "Kaliningradskiy Zaliv": ("Vistula Lagoon",),
    "Khövsgöl Nuur": ("Lake Khövsgöl", "Khövsgöl Nuur"),
    "Lac Moeru": ("Lake Mweru",),
    "Lago Titicaca": ("Lake Titicaca",),
    "Lago de Nicaragua": ("Lake Nicaragua",),
    "Lake Il'Men'": ("Lake Ilmen",),
    "Lake Malawi": ("Lake Malawi", "Lake Nyasa"),
    "Qinghai Hu": ("Qinghai Lake", "Koko Nor"),
    "Tai Hu": ("Lake Tai",),
    "Zalew Wislany": ("Vistula Lagoon",),
}
#: Words that say only that a name is a river's or a lake's.
_KINDS = {
    *("river", "rio", "riu", "fiume", "fleuve", "riviere", "nahr"),
    *("lake", "lac", "lago", "lagoa", "laguna", "lough", "loch", "hu", "nuur", "ozero", "koli"),
    *("reservoir", "represa", "of", "de", "la", "du"),
}


def river_name(name: str) -> str:
    """What a river is called here that the set calls so in English."""
    return _RIVERS.get(name, name)


def river_names_too(name: str) -> tuple[str, ...]:
    """The other names of a river that is called so here, besides those the set has."""
    return _RIVERS_TOO.get(name, ())


def lake_names(name: str) -> tuple[str, ...]:
    """What a lake is called here that the set calls so, and then its other names."""
    called = _LAKES.get(name, (name,))
    return tuple(dict.fromkeys((*called, name)))


def water_key(name: str) -> str:
    """A name as something that is the same with and without its "River", "Rio" or "Lake": "Rio Negro" and "Negro" are one."""
    whole = told_apart(name)
    short = " ".join(word for word in whole.split() if word not in _KINDS)
    return short or whole
