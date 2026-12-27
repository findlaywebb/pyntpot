"""Rebuild `wealth-by-race.json`: how the wealth of households in the United States is shared.

It fetches nothing. Give it a folder holding `dfa.zip`, the Federal Reserve's Distributional
Financial Accounts. The names of the groups are the Federal Reserve's own.
"""

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path
from typing import Any

#: The columns kept, by the key each has here.
KEPT = {
    "net_worth": "Net worth",
    "real_estate": "Real estate",
    "shares": "Corporate equities and mutual fund shares",
    "business": "Unincorporated businesses",
    "consumer_durables": "Consumer durables",
    "mortgages": "Home mortgages",
    "consumer_credit": "Consumer credit",
}
GROUPS = ("White", "Black", "Hispanic", "Other")


def main() -> None:
    """Write `wealth-by-race.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    with zipfile.ZipFile(given.sources / "dfa.zip") as z:
        text = z.read("dfa-race-levels.csv").decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    quarters = list(dict.fromkeys(row["Date"] for row in rows))
    level = {(row["Date"], row["Category"]): row for row in rows}
    data: dict[str, Any] = {"quarter": [q.replace(":", " ") for q in quarters]}
    for key, column in KEPT.items():
        whole = [sum(float(level[q, g][column]) for g in GROUPS) for q in quarters]
        data[key] = {
            g: [
                round(100 * float(level[q, g][column]) / w, 2)
                for q, w in zip(quarters, whole, strict=True)
            ]
            for g in GROUPS
        }
        data[key]["total_billions"] = [round(w / 1000) for w in whole]
    out = json.dumps(data, separators=(",", ":"))
    (given.out / "wealth-by-race.json").write_text(out + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
