"""What countries are called: the name lettered for each, and the others that a table may have for it.

Key function: `told_apart`, a name with its case, its accents, its points and its "the" taken off, so that two ways of writing
one name are the same. Key values: `PART_NAMES`, what else a part of a country is called; `NAMES`, by code, the name to letter and then the others in use; `EITHER`, names
that are no one country's.

A country that is not here is known by Natural Earth's own names alone.

Invariants: no name is given to two countries. "Congo" by itself is neither, because tables use it for both.
"""

import re
import unicodedata

#: By code: the name to letter, then every other name in use that a table may have.
NAMES: dict[str, tuple[str, ...]] = {
    "ALA": ("Åland", "Åland Islands"),
    "ARE": ("United Arab Emirates", "UAE"),
    "BHS": ("Bahamas", "Bahamas, The"),
    "BIH": ("Bosnia and Herzegovina", "Bosnia Herzegovina", "Bosnia"),
    "BLM": ("Saint Barthélemy",),
    "BOL": ("Bolivia", "Bolivia (Plurinational State of)"),
    "BRN": ("Brunei", "Brunei Darussalam"),
    "CIV": ("Côte d'Ivoire", "Ivory Coast"),
    "CNM": ("Cyprus Buffer Zone",),
    "COD": (
        "Democratic Republic of the Congo",
        "DR Congo",
        "DRC",
        "Congo (DRC)",
        "Congo, Dem. Rep.",
        "Congo-Kinshasa",
        "Democratic Republic of Congo",
        "Congo (Democratic Republic of the)",
        "Zaire",
    ),
    "COG": (
        "Republic of the Congo",
        "Congo, Rep.",
        "Congo-Brazzaville",
        "Congo Republic",
        "Republic of Congo",
    ),
    "CPV": ("Cabo Verde", "Cape Verde", "Republic of Cabo Verde"),
    "CUW": ("Curaçao",),
    "CZE": ("Czechia", "Czech Republic"),
    "EGY": ("Egypt", "Egypt, Arab Rep."),
    "ESH": ("Western Sahara", "Sahrawi Republic"),
    "FLK": ("Falkland Islands", "Falkland Islands (Malvinas)", "Malvinas"),
    "FRO": ("Faroe Islands", "Faeroe Islands", "Faroes"),
    "FSM": (
        "Micronesia",
        "Federated States of Micronesia",
        "Micronesia, Fed. Sts.",
        "Micronesia (Fed. States of)",
    ),
    "GBR": (
        "United Kingdom",
        "UK",
        "Great Britain",
        "Britain",
        "United Kingdom of Great Britain and Northern Ireland",
    ),
    "GMB": ("The Gambia", "Gambia, The"),
    "HMD": ("Heard Island and McDonald Islands",),
    "HKG": (
        "Hong Kong",
        "Hong Kong SAR, China",
        "China, Hong Kong SAR",
        "Hong Kong (SAR of China)",
    ),
    "IRN": ("Iran", "Iran, Islamic Rep.", "Iran (Islamic Republic of)"),
    "KGZ": ("Kyrgyzstan", "Kyrgyz Republic"),
    "KNA": ("Saint Kitts and Nevis",),
    "KOR": ("South Korea", "Republic of Korea", "Korea, Rep.", "Korea, South"),
    "LAO": ("Laos", "Lao PDR", "Lao People's Democratic Republic"),
    "LCA": ("Saint Lucia",),
    "MAC": ("Macao", "Macau", "Macao SAR, China", "China, Macao SAR", "Macao (SAR of China)"),
    "MAF": ("Saint Martin", "St. Martin (French part)", "Saint Martin (French part)"),
    "MDA": ("Moldova", "Republic of Moldova"),
    "MKD": ("North Macedonia", "Macedonia"),
    "MMR": ("Myanmar", "Burma"),
    "NLD": ("Netherlands", "Netherlands (Kingdom of the)", "Holland"),
    "PRK": (
        "North Korea",
        "Korea, Dem. People's Rep.",
        "Democratic People's Republic of Korea",
        "Dem. People's Republic of Korea",
        "DPRK",
        "Korea, North",
    ),
    "PRI": ("Puerto Rico", "Puerto Rico (US)"),
    "PSE": (
        "Palestine",
        "State of Palestine",
        "Palestine (State of)",
        "West Bank and Gaza",
        "Palestinian Territories",
    ),
    "RUS": ("Russia", "Russian Federation"),
    "SGS": ("South Georgia and the South Sandwich Islands", "South Georgia and the Islands"),
    "SOM": ("Somalia", "Somalia, Fed. Rep."),
    "STP": ("São Tomé and Príncipe",),
    "SVK": ("Slovakia", "Slovak Republic"),
    "SWZ": ("Eswatini", "Swaziland", "Kingdom of Eswatini"),
    "SXM": ("Sint Maarten", "Sint Maarten (Dutch part)"),
    "SYR": ("Syria", "Syrian Arab Republic"),
    "TLS": ("Timor-Leste", "East Timor"),
    "TUR": ("Türkiye", "Turkey", "Turkiye"),
    "TWN": (
        "Taiwan",
        "Taiwan, China",
        "Chinese Taipei",
        "Taiwan, Province of China",
        "China, Taiwan Province of China",
    ),
    "TZA": ("Tanzania", "United Republic of Tanzania", "Tanzania (the United Republic of)"),
    "USA": ("United States", "United States of America", "USA", "US", "U.S.A."),
    "VAT": ("Vatican City", "Vatican", "Holy See"),
    "VCT": ("Saint Vincent and the Grenadines",),
    "VEN": ("Venezuela", "Venezuela, RB", "Venezuela (Bolivarian Republic of)"),
    "VGB": ("British Virgin Islands", "Virgin Islands (British)"),
    "VIR": ("United States Virgin Islands", "Virgin Islands (U.S.)", "US Virgin Islands"),
    "VNM": ("Vietnam", "Viet Nam"),
    "WLF": ("Wallis and Futuna", "Wallis and Futuna Islands"),
    "XKX": ("Kosovo", "Kosovo (under UNSC res. 1244)"),
    "YEM": ("Yemen", "Yemen, Rep."),
}

#: By a part's name: its code, then its other names. A table may have a row for one, though it counts in a country.
PART_NAMES: dict[str, tuple[str, ...]] = {
    "Bouvet Island": ("BVT",),
    "Caribbean Netherlands": ("BES", "Bonaire, Sint Eustatius and Saba"),
    "French Guiana": ("GUF",),
    "Guadeloupe": ("GLP",),
    "Martinique": ("MTQ",),
    "Mayotte": ("MYT",),
    "Réunion": ("REU",),
    "Tokelau": ("TKL",),
}

#: Names that tables use for two countries, and so find neither.
EITHER = ("Congo",)

#: Words that are left out of a name when two are compared, and the one that is written two ways.
_DROPPED, _SAINT = {"the"}, {"st": "saint", "ste": "saint"}
#: How the letters begin, by their names in Unicode, that are the same with an accent and without.
_ACCENTED = ("LATIN", "GREEK")


def told_apart(name: str) -> str:
    """A name as something that is the same however it is written: "St. Lucia" and "saint lucia" are one."""
    plain = _without_accents(name).casefold()
    plain = plain.replace("&", " and ").replace("'", "").replace("\u2019", "")
    whole = re.sub(r"(?<=\b\w)\.(?=\w\b)", "", plain)  # U.S.A. is one word
    words = "".join(c if c.isalnum() or _is_mark(c) else " " for c in whole).split()
    return " ".join(_SAINT.get(word, word) for word in words if word not in _DROPPED)


def _without_accents(name: str) -> str:
    """A name with no accent on a Latin or a Greek letter; in other writing a mark is a vowel, or makes another letter."""
    kept: list[str] = []
    forgiven = False
    for c in unicodedata.normalize("NFKD", name):
        if not _is_mark(c):
            forgiven = unicodedata.name(c, "").startswith(_ACCENTED)
        elif forgiven:
            continue
        kept.append(c)
    return "".join(kept)


def _is_mark(c: str) -> bool:
    """Whether a character is written on the one before it: an accent, or a vowel sign."""
    return unicodedata.category(c).startswith("M")


def in_full(name: str) -> str:
    """A part's name without the set's short forms: "Kermadec Is." is "Kermadec Islands"."""
    whole = re.sub(r"\s+S\.A\.R\.?$", "", name)
    return re.sub(r"\bI\.", "Island", re.sub(r"\bIs\.", "Islands", whole))
