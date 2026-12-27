"""Rebuild `spectra.npz`: the Sun's spectrum, stars of each type, and laboratory lines.

It fetches nothing: give it the folder that holds the files `README.md` lists.
"""

import argparse
import csv
import re
from pathlib import Path

import numpy as np

#: The wavelengths everything is kept on, in angstroms: the visible, every 4.
WAVE = np.arange(3800.0, 7704.0, 4.0)
#: The Pickles library's file numbers and the spectral type of each.
STARS = {
    1: "O5V",
    5: "B3V",
    7: "B8V",
    9: "A0V",
    14: "F0V",
    16: "F5V",
    26: "G2V",
    31: "K0V",
    36: "K5V",
    38: "M0V",
    44: "M5V",
    93: "K5III",
}
#: A FITS file's blocks and header cards, in bytes, and the numpy kinds of its columns.
BLOCK, CARD = 2880, 80
KINDS = {"D": ">f8", "E": ">f4", "J": ">i4", "I": ">i2"}
#: How many of each element's and charge's strongest laboratory lines are kept.
STRONGEST = 25


def header(raw: bytes, at: int) -> tuple[dict[str, str], int]:
    """One FITS header's cards from byte `at`, and where its data begin."""
    cards: dict[str, str] = {}
    while True:
        card = raw[at : at + CARD].decode("ascii")
        at += CARD
        if card.startswith("END "):
            return cards, (at + BLOCK - 1) // BLOCK * BLOCK
        if card[8:10] == "= ":
            cards[card[:8].strip()] = card[10:].split("/")[0].strip().strip("'").strip()


def spectrum(path: Path) -> np.ndarray:
    """A FITS table's flux on `WAVE`, averaged over each step and scaled to 1 at its middle value."""
    raw = path.read_bytes()
    _, first = header(raw, 0)
    cards, start = header(raw, first)
    fields = range(1, int(cards["TFIELDS"]) + 1)
    kinds = [(cards[f"TTYPE{i}"], KINDS[cards[f"TFORM{i}"].lstrip("1")]) for i in fields]
    table = np.frombuffer(raw, np.dtype(kinds), int(cards["NAXIS2"]), start)
    fine = np.arange(WAVE[0] - 2, WAVE[-1] + 2, 0.5)
    flux = np.interp(fine, table["WAVELENGTH"], table["FLUX"]).reshape(len(WAVE), -1).mean(1)
    return (flux / np.median(flux)).astype(np.float32)


def lines(path: Path) -> dict[str, np.ndarray]:
    """The strongest laboratory lines of each element and charge, by wavelength in air."""
    with path.open(encoding="utf-8", newline="") as table:
        rows = list(csv.DictReader(table, delimiter="\t"))
    found: dict[str, dict[float, float]] = {}
    for row in rows:
        strength = re.match(r"\d+", row["intens"] or "")
        where = row["obs_wl_air(nm)"] or row["ritz_wl_air(nm)"]
        if strength and where and row["element"] != "element":
            name = f"{row['element']} {'I' * int(row['sp_num'])}"
            at = round(float(where.strip("+*")) * 10, 2)
            found.setdefault(name, {})[at] = float(strength[0])
    kept = [
        (at, name, strength / max(of.values()))
        for name, of in found.items()
        for at, strength in sorted(of.items(), key=lambda item: -item[1])[:STRONGEST]
    ]
    kept.sort()
    return {
        "line_angstrom": np.array([k[0] for k in kept], np.float32),
        "line_element": np.array([k[1] for k in kept]),
        "line_strength": np.array([k[2] for k in kept], np.float32),
    }


def main() -> None:
    """Write `spectra.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder = given.sources
    arrays = {
        "wavelength_angstrom": WAVE.astype(np.float32),
        "sun": spectrum(folder / "sun_reference_stis_002.fits"),
        "star_type": np.array(list(STARS.values())),
        "star": np.array([spectrum(folder / f"pickles_uk_{n}.fits") for n in STARS]),
    } | lines(folder / "nist-lines.tsv")
    np.savez_compressed(given.out / "spectra.npz", allow_pickle=False, **arrays)


if __name__ == "__main__":
    main()
