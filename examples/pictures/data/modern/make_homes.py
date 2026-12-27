"""Rebuild `homes.json`: who owns the home they live in, by ethnic group, England and Wales, 2021.

It fetches nothing. Give it a folder holding `rm134.csv`, the census table that `README.md` beside
it lists. The names of the groups are the census's own.
"""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

#: What a household may be to its home: the key here, and the census's words for it.
TENURES = {
    "households": "Total",
    "owned_outright": "Owned: Owns outright",
    "owned_with_mortgage": "Owned: Owns with a mortgage or loan or shared ownership",
    "social_rented": "Rented: Social rented",
    "private_rented": "Rented: Private rented or lives rent free",
}


def main() -> None:
    """Write `homes.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    count: defaultdict[str, dict[str, int]] = defaultdict(dict)
    with (given.sources / "rm134.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            count[row["C2021_ETH_8_NAME"]][row["C2021_HHTENURE_5_NAME"]] = int(row["OBS_VALUE"])
    rows = [
        {"group": group} | {key: held[words] for key, words in TENURES.items()}
        for group, held in count.items()
    ]
    text = json.dumps(rows, separators=(",", ":"), ensure_ascii=False)
    (given.out / "homes.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
