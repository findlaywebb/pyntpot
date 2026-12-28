"""Read `outlines.npz`: a country's rings to fill, and its coasts and borders to ink once each."""

from pathlib import Path

import numpy as np

#: What `arc_kind` says an arc is. An edge is where the data stops: fill to it and never ink it.
COAST, BORDER, INNER, EDGE = range(4)


def lines(held: dict[str, np.ndarray], name: str) -> list[np.ndarray]:
    """Every `arc`, `lake` or `river` in degrees: longitude, then latitude."""
    steps = held[f"{name}_high"].astype(np.int64) * 256 + held[f"{name}_low"]
    start, out = held[f"{name}_start"], []
    for i, first in enumerate(held[f"{name}_from"]):
        run = np.cumsum([first, *steps[start[i] : start[i + 1]]], axis=0)
        out.append(run / held["scale"])
    return out


def rings(
    held: dict[str, np.ndarray], arcs: list[np.ndarray], parts: np.ndarray
) -> list[np.ndarray]:
    """The closed rings of the numbered parts, to fill by the even-odd rule."""
    out = []
    for i in np.flatnonzero(np.isin(held["ring_part"], parts)):
        run = held["ring_arcs"][held["ring_start"][i] : held["ring_start"][i + 1]]
        pieces = [arcs[n - 1] if n > 0 else arcs[-n - 1][::-1] for n in run]
        out.append(np.concatenate([pieces[0], *(p[1:] for p in pieces[1:])]))
    return out


def parts_of(held: dict[str, np.ndarray], country: str) -> np.ndarray:
    """The numbers of a country's parts, by its name or its three-letter code."""
    named = (held["country_code"] == country) | (held["country_name"] == country)
    return np.flatnonzero(np.isin(held["part_country"], np.flatnonzero(named)))


def load(path: Path) -> dict[str, np.ndarray]:
    """The file as a dictionary, so that each array is unpacked once."""
    with np.load(path, allow_pickle=False) as held:
        return {name: held[name] for name in held.files}
