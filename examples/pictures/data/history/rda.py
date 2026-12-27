"""Read the tables of an R `.rda` or `.RData` file in plain Python.

It knows only what the HistData tables need: data frames of numbers, text, factors and dates,
in the XDR serialisation R writes (versions 2 and 3), compressed with gzip, bzip2 or xz. It
does not read functions, environments or other R objects.
"""

import bz2
import gzip
import lzma
import math
import struct
from pathlib import Path
from typing import Any

NIL, SYM, PAIRLIST, CHARSXP = 254, 1, 2, 9
LGL, INT, REAL, STR, VEC = 10, 13, 14, 16, 19
ALTREP, REF = 238, 255
HAS_ATTRIBUTES, HAS_TAG, NA_INT = 1 << 9, 1 << 10, -(2**31)


class _Stream:
    """The serialised bytes, read once from front to back."""

    def __init__(self, raw: bytes) -> None:
        self.raw, self.at, self.symbols = raw, 0, []

    def take(self, n: int) -> bytes:
        """The next `n` bytes."""
        self.at += n
        return self.raw[self.at - n : self.at]

    def number(self) -> int:
        """The next 32-bit integer."""
        return struct.unpack(">i", self.take(4))[0]

    def item(self) -> Any:  # noqa: ANN401 - an R value is of any kind
        """The next R value, with a data frame given as a dict of its columns."""
        flags = self.number()
        kind = flags & 255
        if kind in (NIL, SYM, REF, CHARSXP):
            return self.atom(kind, flags)
        if kind == PAIRLIST:
            return self.pairs(flags)
        if kind == ALTREP:
            return self.compact()
        value = self.vector(kind)
        return _dressed(value, self.item()) if flags & HAS_ATTRIBUTES else value

    def atom(self, kind: int, flags: int) -> Any:  # noqa: ANN401
        """Nothing, a symbol, a back reference to one, or one string."""
        if kind == NIL:
            return None
        if kind == REF:
            return self.symbols[(flags >> 8) - 1]
        if kind == SYM:
            self.symbols.append(self.item())
            return self.symbols[-1]
        size = self.number()
        return None if size < 0 else self.take(size).decode("utf-8", "replace")

    def pairs(self, flags: int) -> list[tuple[str, Any]]:
        """A pairlist as its names and values: attributes are one."""
        out = []
        while flags & 255 == PAIRLIST:
            if flags & HAS_ATTRIBUTES:
                self.item()
            tag = self.item() if flags & HAS_TAG else ""
            out.append((tag, self.item()))
            flags = self.number()
        return out

    def vector(self, kind: int) -> list[Any]:
        """A vector of one kind, a missing value as None."""
        n = self.number()
        if kind in (LGL, INT):
            values = struct.unpack(f">{n}i", self.take(4 * n))
            return [None if v == NA_INT else v for v in values]
        if kind == REAL:
            return [None if math.isnan(v) else v for v in struct.unpack(f">{n}d", self.take(8 * n))]
        if kind in (STR, VEC):
            return [self.item() for _ in range(n)]
        raise ValueError(f"R type {kind} is not one this reader knows")

    def compact(self) -> list[Any]:
        """R's compact forms: a run of numbers, a wrapped vector, or numbers as text."""
        name = self.item()[0][1]
        state = self.item()
        attributes = self.item()
        if name in ("compact_intseq", "compact_realseq"):
            n, start, step = state
            value = [start + i * step for i in range(int(n))]
        elif name.startswith("wrap_"):
            value = state[0]
        else:
            raise ValueError(f"compact form {name} is not one this reader knows")
        return _dressed(value, attributes) if attributes else value


def _dressed(value: list[Any], attributes: list[tuple[str, Any]]) -> Any:  # noqa: ANN401
    """A vector with its attributes applied: factors to their words, data frames to dicts."""
    a = dict(attributes)
    if "levels" in a:
        return [None if i is None else a["levels"][i - 1] for i in value]
    if "data.frame" in (a.get("class") or []):
        return dict(zip(a["names"], value, strict=True))
    return value


def load(path: Path) -> dict[str, Any]:
    """Every object saved in the file, by its R name."""
    raw = path.read_bytes()
    for magic, opener in ((b"\x1f\x8b", gzip), (b"BZh", bz2), (b"\xfd7zXZ", lzma)):
        if raw.startswith(magic):
            raw = opener.decompress(raw)
    if raw[:5] not in (b"RDX2\n", b"RDX3\n") or raw[5:7] != b"X\n":
        raise ValueError(f"{path.name} is not an R data file in XDR form")
    stream = _Stream(raw)
    stream.at = 7
    version = stream.number()
    stream.take(8)
    if version == 3:  # noqa: PLR2004 - version 3 names its encoding
        stream.take(stream.number())
    return dict(stream.item())
