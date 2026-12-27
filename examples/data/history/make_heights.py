"""Rebuild `heights.json`: mountains and rivers for a comparative plate, from Wikidata.

It fetches nothing. Give it a folder holding the answers of the Wikidata Query Service, in its
JSON form, to the queries that `README.md` beside it describes: the names of the files are in
`ANSWERS`. Which things are kept is set by their Wikidata identifiers.
"""

import argparse
import json
from pathlib import Path
from typing import Any

ANSWERS = (
    "british_mountains",
    "world_mountains",
    "british_rivers",
    "world_rivers",
    "extra_mountains",
    "extra_rivers",
    "extra_rivers2",
)
#: The things kept, by group.
KEPT = {
    "british mountains": (
        "Q104674 Q816560 Q897186 Q1025930 Q603956 Q3395632 Q816556 Q948061 Q3064120 Q3396261 "
        "Q1786941 Q1533452 Q217142 Q3109361 Q3405438 Q774479 Q3402219 Q1325530 Q1146222 "
        "Q427283 Q2292191 Q1502223 Q1141169 Q8519896 Q1741750 Q1164985 Q1241723 Q1579697 "
        "Q3086209 Q550163"
    ),
    "world mountains": (
        "Q513 Q43512 Q39739 Q14081 Q181476 Q130018 Q7296 Q43105 Q583 Q1374 Q72303 Q39231 "
        "Q16990 Q524 Q181157 Q38954 Q5059 Q15312 Q80344"
    ),
    "british rivers": (
        "Q19682 Q19686 Q19714 Q19716 Q19695 Q19719 Q19720 Q19721 Q503262 Q19722 Q195364 "
        "Q964949 Q408636 Q216373 Q1523834 Q2454720 Q19699 Q19724"
    ),
    "world rivers": (
        "Q3392 Q3783 Q5413 Q1497 Q78707 Q7355 Q973 Q3503 Q6862 Q46841 Q41179 Q3411 Q183078 "
        "Q626 Q7348 Q5089 Q1653 Q584 Q131792"
    ),
}
#: Welsh places, which are called by their Welsh names.
WELSH = frozenset(["Q217142", "Q1523834", "Q2454720", "Q19699"])


def answers(folder: Path) -> dict[str, dict[str, Any]]:
    """The first answer for each thing, by its identifier."""
    out: dict[str, dict[str, Any]] = {}
    for name in ANSWERS:
        text = (folder / f"{name}.json").read_text(encoding="utf-8")
        for row in json.loads(text)["results"]["bindings"]:
            cells = {key: cell["value"] for key, cell in row.items()}
            out.setdefault(cells["m"].rsplit("/", 1)[-1], cells)
    return out


def entry(q: str, cells: dict[str, Any], *, river: bool) -> dict[str, Any]:
    """One mountain's height in metres, or one river's length in kilometres."""
    name = cells["cy"] if q in WELSH else cells["name"]
    name = name.removesuffix(" (river)").removeprefix("River ")
    out: dict[str, Any] = {"name": name, "wikidata": q}
    if river:
        out["length_km"] = round(float(cells["v"]) / 1000)
        return out
    out["height_m"] = round(float(cells["v"]))
    out["lat"], out["lon"] = round(float(cells["lat"]), 3), round(float(cells["lon"]), 3)
    return out


def table(found: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Each group, the greatest first."""
    out = {}
    for group, ids in KEPT.items():
        river = "rivers" in group
        rows = [entry(q, found[q], river=river) for q in ids.split()]
        out[group] = sorted(rows, key=lambda r: -r["length_km" if river else "height_m"])
    return out


def main() -> None:
    """Write `heights.json` from the folder of answers named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of saved answers")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    text = json.dumps(table(answers(given.sources)), indent=0, ensure_ascii=False)
    (given.out / "heights.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
