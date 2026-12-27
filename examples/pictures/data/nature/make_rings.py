"""Rebuild `rings.json`: the ring widths of oaks, from a file of the Tree-Ring Data Bank.

It fetches nothing. Give it a folder holding `brit008.rwl`, in the Tucson decadal format.
"""

import argparse
import json
from pathlib import Path
from typing import Any

#: Each value's width in characters, and the columns before the first.
CELL, LEAD = 6, 12
#: The marks that end a core, and the unit in millimetres each says its widths are in.
ENDS = {999: 0.01, -9999: 0.001}
#: Lines of description before the first core.
HEADER = 3


def cores(path: Path) -> list[dict[str, Any]]:
    """Each core's name, first year and ring widths in millimetres, the longest first."""
    found: dict[str, dict[int, int]] = {}
    unit: dict[str, float] = {}
    for line in path.read_text(encoding="latin-1").splitlines()[HEADER:]:
        name, year = line[:8].strip(), int(line[8:LEAD])
        values = [int(line[i : i + CELL]) for i in range(LEAD, len(line.rstrip()), CELL)]
        for step, value in enumerate(values):
            if value in ENDS:
                unit[name] = ENDS[value]
                break
            found.setdefault(name, {})[year + step] = value
    out = []
    for name, widths in found.items():
        first, last = min(widths), max(widths)
        mm = [
            round(widths[y] * unit[name], 3) if y in widths else None
            for y in range(first, last + 1)
        ]
        out.append({"core": name, "first_year": first, "width_mm": mm})
    return sorted(out, key=lambda c: -len(c["width_mm"]))


def main() -> None:
    """Write `rings.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    out = {
        "site": "Lockwood",
        "species": "European oak",
        "cores": cores(given.sources / "brit008.rwl"),
    }
    text = json.dumps(out, separators=(",", ":"))
    (given.out / "rings.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
