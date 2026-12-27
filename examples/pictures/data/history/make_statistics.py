"""Rebuild the Nightingale, Playfair, Snow, Arbuthnot and Galton files from R packages.

It fetches nothing. Give it a folder holding `HistData/data/` and `GDAdata/data/`, unpacked
from the CRAN source packages that `README.md` beside it lists.
"""

import argparse
import json
from itertools import groupby
from pathlib import Path
from typing import Any

import numpy as np
import rda


def frame(folder: Path, package: str, name: str, suffix: str = "RData") -> dict[str, list[Any]]:
    """One data frame of a package, a list to each column."""
    return rda.load(folder / package / "data" / f"{name}.{suffix}")[name]


def write(path: Path, content: dict[str, Any]) -> None:
    """Save a table a person may want to read."""
    text = json.dumps(content, separators=(",", ":"), ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


def nightingale(folder: Path) -> dict[str, list[Any]]:
    """Army strength and deaths by cause for each month, April 1854 to March 1856."""
    t = frame(folder, "HistData", "Nightingale")
    t.pop("Date")
    return {k.lower().replace(".", "_"): v for k, v in t.items()}


def playfair(folder: Path) -> dict[str, Any]:
    """Wheat, wages and reigns, and England's trade with the East Indies."""
    return {
        "wheat": frame(folder, "HistData", "Wheat"),
        "monarchs": frame(folder, "HistData", "Wheat.monarchs"),
        "east_indies": frame(folder, "GDAdata", "EastIndiesTrade", "rda"),
    }


def snow(folder: Path) -> dict[str, np.ndarray]:
    """The deaths, pumps and streets of Snow's map, and the daily counts, as arrays."""

    def t(name: str) -> dict[str, list[Any]]:
        return frame(folder, "HistData", f"Snow.{name}")

    deaths, pumps, streets, days = t("deaths"), t("pumps"), t("streets"), t("dates")
    ids = [len(list(g)) for _, g in groupby(streets["street"])]
    day0 = np.datetime64("1970-01-01")
    date = [str(day0 + np.timedelta64(int(d), "D")) if d is not None else "" for d in days["date"]]
    return {
        "death": np.c_[deaths["x"], deaths["y"]].astype(np.float32),
        "pump": np.c_[pumps["x"], pumps["y"]].astype(np.float32),
        "pump_name": np.array(pumps["label"]),
        "street": np.c_[streets["x"], streets["y"]].astype(np.float32),
        "street_start": np.cumsum([0, *ids[:-1]]).astype(np.int32),
        "date": np.array(date),
        "attacks": np.array(days["attacks"], np.int32),
        "deaths": np.array(days["deaths"], np.int32),
    }


def main() -> None:
    """Write the files from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder, out = given.sources, given.out
    write(out / "nightingale.json", nightingale(folder))
    write(out / "playfair.json", playfair(folder))
    np.savez_compressed(out / "snow.npz", allow_pickle=False, **snow(folder))
    write(out / "arbuthnot.json", frame(folder, "HistData", "Arbuthnot"))
    write(out / "galton-families.json", frame(folder, "HistData", "GaltonFamilies"))


if __name__ == "__main__":
    main()
