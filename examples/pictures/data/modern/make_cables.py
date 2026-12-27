"""Rebuild `cables.npz`: the electricity that went out of and came into Great Britain by cable in 2025.

It fetches nothing. Give it a folder holding `demanddata_2025.csv` and `landings.json`, the answer
of Wikidata that `README.md` beside it describes.
"""

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

#: Each cable: its column in the operator's table, its name, the country at the far end, and the
#: places where it comes ashore, in Great Britain first, each with its number in Wikidata.
CABLES = (
    ("IFA", "IFA", "France", ("Folkestone", "Q375314"), ("Sangatte", "Q457820")),
    (
        *("IFA2", "IFA2", "France"),
        *(("Lee-on-the-Solent", "Q985587"), ("Merville-Franceville-Plage", "Q366398")),
    ),
    (
        *("ELECLINK", "ElecLink", "France"),
        *(("Folkestone, by the tunnel", "Q122975912"), ("Peuplingues", "Q122975893")),
    ),
    ("NEMO", "Nemo Link", "Belgium", ("Pegwell Bay", "Q3425604"), ("Zeebrugge", "Q184383")),
    ("BRITNED", "BritNed", "Netherlands", ("Isle of Grain", "Q1129199"), ("Maasvlakte", "Q238672")),
    (
        *("VIKING", "Viking Link", "Denmark"),
        *(("Sandilands", "Q7416352"), ("Houstrup Strand", "Q20202455")),
    ),
    ("NSL", "North Sea Link", "Norway", ("Cambois", "Q765941"), ("Kvilldal", "Q4574437")),
    (
        *("MOYLE", "Moyle", "Northern Ireland"),
        *(("Auchencrosh", "Q24656292"), ("Ballycronan More", "Q4852068")),
    ),
    ("EAST_WEST", "East West", "Ireland", ("Prestatyn", "Q13130852"), ("Rush", "Q2014213")),
    (
        *("GREENLINK", "Greenlink", "Ireland"),
        *(("Freshwater West", "Q5503127"), ("Baginbun", "Q26716337")),
    ),
)
#: The fjord that the cable to Norway goes up, a place to turn a line on its way to Kvilldal.
FJORD = "Q4582665"
#: Half-hours in a year of 365 days, and half-hourly megawatts in a gigawatt-hour.
HALF_HOURS, HALVES = 17520, 2000


def flows(path: Path) -> dict[str, np.ndarray]:
    """What each cable carried each way in the year and in each month, in gigawatt-hours."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != HALF_HOURS:
        raise ValueError(f"{path.name} has {len(rows)} half-hours, not {HALF_HOURS}")
    month = np.array([int(r["SETTLEMENT_DATE"][5:7]) for r in rows])
    flow = np.array([[float(r[f"{c[0]}_FLOW"]) for r in rows] for c in CABLES])
    into, out = np.maximum(flow, 0), np.maximum(-flow, 0)
    monthly = [
        np.stack([way[:, month == m].sum(axis=1) for m in range(1, 13)], axis=1) / HALVES
        for way in (into, out)
    ]
    return {
        "imports": (into.sum(axis=1) / HALVES).astype(np.float32),
        "exports": (out.sum(axis=1) / HALVES).astype(np.float32),
        "month_imports": monthly[0].astype(np.float32),
        "month_exports": monthly[1].astype(np.float32),
        "greatest_import": into.max(axis=1).astype(np.int32),
        "greatest_export": out.max(axis=1).astype(np.int32),
        "share_importing": (flow > 0).mean(axis=1).astype(np.float32),
    }


def landings(path: Path) -> dict[str, tuple[float, float]]:
    """The longitude and latitude of each place, by its number in Wikidata."""
    out: dict[str, tuple[float, float]] = {}
    for row in json.loads(path.read_text(encoding="utf-8"))["results"]["bindings"]:
        east, north = re.findall(r"-?[\d.]+", row["c"]["value"])
        out[row["i"]["value"].rsplit("/", 1)[1]] = (float(east), float(north))
    return out


def main() -> None:
    """Write `cables.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    where = landings(given.sources / "landings.json")
    _, names, countries, here, there = zip(*CABLES, strict=True)
    np.savez_compressed(
        given.out / "cables.npz",
        allow_pickle=False,
        cable=names,
        country=countries,
        gb_end=[name for name, _ in here],
        gb_at=np.array([where[item] for _, item in here], np.float32),
        far_end=[name for name, _ in there],
        far_at=np.array([where[item] for _, item in there], np.float32),
        fjord_at=np.array(where[FJORD], np.float32),
        **flows(given.sources / "demanddata_2025.csv"),
    )


if __name__ == "__main__":
    main()
