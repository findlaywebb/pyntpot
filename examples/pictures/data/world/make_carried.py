"""Make `natural-earth.npz`, the set that `pyntpot.atlas` carries, out of `outlines.npz`.

Every river is turned to run down its stream, says how much river is above it and has its English name beside its own; the towns of Britain and
Ireland are added; each city is put on the ground that it stands on; and what nothing reads is left out.

It fetches nothing. Give it the outlines, the folder of Natural Earth's zipped shapefiles, and the surface of ETOPO 2022 in minutes, as
`README.md` lists them. Run it with `uv run --with h5py --with pyshp --with shapely`.
"""

import argparse
import logging
from collections import defaultdict
from pathlib import Path
from typing import Any

import arcs
import numpy as np
import read_outlines
from outline_words import pieces, table
from river_ways import KM, WHOLE, Ground, Survey, river_above, run_downhill

#: The columns of the outlines that no part of the atlas reads.
UNREAD = (
    *("arc_part", "part_note", "ring_hole", "lake_island", "city_country"),
    *("country_people", "country_counted", "country_sovereign", "country_number", "country_kind"),
    "country_label_rank",
)
#: The countries whose lesser towns are in as well, the source's rank down to which they are, and how many live in one that is in past that.
ISLES, TOWN_RANK, CITY_RANK, LARGE = ("GBR", "IRL", "IMN"), 7, 4, 250_000
#: Towns of those that the source calls by a shorter name or a longer one than people do, and one whose namesake in Australia is meant.
TOWNS = {
    "Newcastle": "Newcastle upon Tyne",
    "Stoke": "Stoke-on-Trent",
    "Kingston upon Hull": "Hull",
}
LEFT_OUT = ("Perth",)
#: Capitals of the source that are none or are none any longer, and one that it does not have for one.
NOT_CAPITALS, CAPITAL = ("Johannesburg", "Abidjan", "Yangon", "Dar es Salaam"), "Dodoma"
#: The source has two called Niamey: the one east of this is Maradi, as its other names for it say.
NIAMEY, MARADI, BETWEEN = "Niamey", "Maradi", 5.0
#: How far a line of the outlines may be from the one it was made from, in thousandths of a degree.
SAME = 3
#: How far over a border that has been simplified a border town may be, in kilometres.
OVER = 15.0


def rows_of_rivers(source: Path, lines: list[np.ndarray]) -> list[dict[str, Any]]:
    """The row of the source for each line of a river, which is the one with its ends."""
    ends: dict[tuple[int, ...], list[tuple[dict[str, Any], np.ndarray]]] = defaultdict(list)
    for row, shape in zip(*table(source), strict=True):
        for line in pieces(shape):
            for tip in line[[0, -1]]:
                ends[tuple(np.rint(tip * 100).astype(int))].append((row, line[[0, -1]] * WHOLE))
    out = []
    for line in lines:
        across, up = np.rint(line[0] / 10).astype(int).tolist()
        near = [
            each
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
            for each in ends.get((across + dx, up + dy), ())
        ]
        tips = line[[0, -1]]
        off = [min(np.abs(own - tips).max(), np.abs(own[::-1] - tips).max()) for _, own in near]
        best = int(np.argmin(off))
        if off[best] >= SAME:
            raise ValueError(f"no river of the source has the ends {tips.tolist()}")
        out.append(near[best][0])
    return out


def rivers(held: dict[str, np.ndarray], sources: Path, relief: Path) -> dict[str, np.ndarray]:
    """The rivers, each line running down its stream, with the kilometres of river above it."""
    lines = _whole(held, "river")
    rows = rows_of_rivers(sources / "ne_10m_rivers_lake_centerlines.zip", lines)
    outlines = _whole(held, "arc")
    coast = [line for line, kind in zip(outlines, held["arc_kind"], strict=True) if kind == 0]
    survey = Survey(
        lines,
        {n for n, row in enumerate(rows) if row["featurecla"] == "Canal"},
        [line / WHOLE for line in _whole(held, "lake")],
        Ground(relief, np.concatenate(coast) / WHOLE),
    )
    reaches, drains = run_downhill(survey)
    of = [reach.of for reach in reaches]
    names = [str(rows[n]["name_en"] or rows[n]["name"] or "") for n in of]
    called, which = np.unique(names, return_inverse=True)
    local, which_local = np.unique(held["river_name"][of], return_inverse=True)
    system = np.unique([drains.system[reach.start] for reach in reaches], return_inverse=True)[1]
    return {
        **arcs.packed("river", [reach.line / WHOLE for reach in reaches], WHOLE),
        "river_name": called,
        "river_called": which.astype(np.int16),
        "river_local": local,
        "river_known": which_local.astype(np.int16),
        "river_rank": held["river_rank"][of],
        "river_above": np.rint(river_above(reaches, drains, names)).astype(np.uint16),
        "river_system": system.astype(np.int16),
    }


def cities(held: dict[str, np.ndarray], sources: Path) -> dict[str, np.ndarray]:
    """The cities of the outlines with the towns of Britain and Ireland, the most important first, each on its ground."""
    rows = [
        row
        for row in table(sources / "ne_10m_populated_places.zip")[0]
        if row["adm0_a3"] in ISLES
        and row["scalerank"] > CITY_RANK
        and (row["scalerank"] <= TOWN_RANK or row["pop_max"] > LARGE)
        and row["name"] not in LEFT_OUT
    ]
    towns = {
        "name": [TOWNS.get(row["name"], row["name"]) for row in rows],
        "at": [(row["longitude"], row["latitude"]) for row in rows],
        "country": [row["adm0_a3"] for row in rows],
        "rank": [row["scalerank"] for row in rows],
        "capital": [False] * len(rows),
        "people": [row["pop_max"] for row in rows],
    }
    every = {
        key: np.concatenate(
            [
                held[f"city_{key}"],
                np.array(new, None if key == "name" else held[f"city_{key}"].dtype),
            ]
        )
        for key, new in towns.items()
    }
    order = np.lexsort((-every["people"], every["rank"]))
    every = {key: column[order] for key, column in every.items()}
    called, east = every["name"].tolist(), every["at"][:, 0] > BETWEEN
    capital = every["capital"] & ~np.isin(called, NOT_CAPITALS) | (every["name"] == CAPITAL)
    every["name"] = np.array(
        [
            MARADI if name == NIAMEY and is_east else " ".join(name.split())
            for name, is_east in zip(called, east, strict=True)
        ]
    )
    every["capital"] = capital
    every["part"] = ground_under(held, every["at"].astype(float), every["country"].tolist())
    return {f"city_{key}": column for key, column in every.items()}


def ground_under(
    held: dict[str, np.ndarray], places: np.ndarray, countries: list[str]
) -> np.ndarray:
    """The part of the map that each place is on, which is the land beside the nearest outline, on the place's side of it.

    A port that is a hair out to sea is on its land, and a town that is a hair over its border is in the country that the source says.

    Args:
        held: The outlines.
        places: Where each is, in degrees.
        countries: The code of the country that the source has each in.
    """
    begins, ends, sides = _steps(held)
    codes = held["country_code"]
    owners = np.stack([codes[held["part_country"]], codes[held["part_held"]]], axis=1)
    out = []
    for (lng, lat), country in zip(places, countries, strict=True):
        shrink = np.array((np.cos(np.radians(lat)), 1))
        a, b = (begins - (lng, lat)) * shrink, (ends - (lng, lat)) * shrink
        way = b - a
        square = np.maximum((way * way).sum(axis=1), 1e-12)
        share = np.clip(-(a * way).sum(axis=1) / square, 0, 1)
        off = np.hypot(*(a + share[:, None] * way).T)
        # At a corner two pieces are as near, and the one that the place is most square to says which side of them it is on.
        near = np.flatnonzero(off < off.min() + 1e-9)
        turn = (way[:, 1] * a[:, 0] - way[:, 0] * a[:, 1]) / np.hypot(*way.T).clip(1e-12)
        nearest = near[np.abs(turn[near]).argmax()]
        left, right = sides[nearest]
        part = left if turn[nearest] > 0 else right
        part = part if part >= 0 else max(left, right)
        theirs = np.flatnonzero((owners == country).any(axis=1))
        if part not in theirs and len(theirs):
            beside = np.where(np.isin(sides, theirs).any(axis=1), off, np.inf)
            nearest = int(beside.argmin())
            if beside[nearest] * KM < OVER:
                part = next(side for side in sides[nearest] if side in theirs)
        out.append(part)
    return np.array(out, np.int16)


def _steps(held: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Every piece of an outline from one point to the next, in degrees, and the parts on its left and on its right, -1 for none."""
    lines = [line / WHOLE for line in _whole(held, "arc")]
    sides = np.full((len(lines), 2), -1)
    run = held["ring_arcs"]
    of = np.repeat(held["ring_part"], np.diff(held["ring_start"]))
    sides[np.abs(run) - 1, (run > 0).astype(int)] = of
    each = np.repeat(sides, [len(line) - 1 for line in lines], axis=0)
    kept = each[:, 0] != each[:, 1]
    begins, ends = (
        np.concatenate(each) for each in zip(*((x[:-1], x[1:]) for x in lines), strict=True)
    )
    return begins[kept], ends[kept], each[kept]


def _whole(held: dict[str, np.ndarray], name: str) -> list[np.ndarray]:
    """The lines of a kind in whole thousandths of a degree."""
    return [np.rint(line * WHOLE).astype(np.int64) for line in read_outlines.lines(held, name)]


def main() -> None:
    """Write the carried set from the outlines and the sources named on the command line."""
    logging.basicConfig(level=logging.INFO)
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("outlines", type=Path, help="what make_outlines.py writes")
    ask.add_argument("sources", type=Path, help="the folder of zipped shapefiles")
    ask.add_argument("relief", type=Path, help="ETOPO 2022's surface, 60 seconds, as netCDF")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent / "natural-earth.npz")
    given = ask.parse_args()
    held = read_outlines.load(given.outlines)
    made = {**held, **rivers(held, given.sources, given.relief), **cities(held, given.sources)}
    unread = {*UNREAD, "river_lake"}
    kept = {name: column for name, column in made.items() if name not in unread}
    np.savez_compressed(given.out, allow_pickle=False, **kept)


if __name__ == "__main__":
    main()
