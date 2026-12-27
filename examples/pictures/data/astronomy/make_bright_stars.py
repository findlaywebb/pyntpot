"""Rebuild `bright-stars.npz`, the naked eye's stars of the whole sky, from d3-celestial's catalogue.

It fetches nothing: give it the folder that holds the two files `README.md` lists.
"""

import argparse
import json
from pathlib import Path

import numpy as np

#: The faintest star kept, by magnitude.
FAINTEST = 3.0


def main() -> None:
    """Write `bright-stars.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    called = json.loads((given.sources / "starnames.json").read_text(encoding="utf-8"))
    star, name = [], []
    for found in json.loads((given.sources / "stars.6.json").read_text(encoding="utf-8"))[
        "features"
    ]:
        magnitude = float(found["properties"]["mag"])
        if magnitude <= FAINTEST:
            longitude, declination = found["geometry"]["coordinates"]
            star.append((longitude % 360, declination, magnitude))
            name.append(called.get(str(found["id"]), {}).get("name", ""))
    np.savez_compressed(
        given.out / "bright-stars.npz",
        allow_pickle=False,
        star=np.array(star, np.float32),
        name=np.array(name),
    )


if __name__ == "__main__":
    main()
