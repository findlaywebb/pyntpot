"""Rebuild `eggs.json`: the sizes of British birds' eggs, from Saunders's Manual.

It fetches nothing. Give it a folder holding the text of two editions, `saunders.txt` (1899)
and `s1889.txt` (1889), at the addresses `README.md` beside it gives. A size is kept from the
1899 text, and `agrees` says whether the 1889 scan reads the same.
"""

import argparse
import json
import re
from pathlib import Path
from typing import Any

#: A running head of a species' account.
HEAD = re.compile(r"^\s*THE ([A-Z][A-Z'\u2019\- ]{3,40})[.,]?\s*$", re.MULTILINE)
#: A figure as the scan read it: the decimal point comes through as any of several marks.
FIGURE = r"([0-9\u2018\u2019'\u00b0*\u00b7\u201c\u201d.\-]{1,6})"
SIZE = re.compile(
    rf"(?:measur\w+|average size)\W{{0,40}}?{FIGURE}\s*(?:in\.?)?\s+by\s+{FIGURE}\s*in"
)
#: The British breeding birds kept, as the Manual heads them.
KEPT = """MISTLE-THRUSH|SONG-THRUSH|RING-OUZEL|WHEATEAR|WHINCHAT|STONECHAT|REDSTART|REDBREAST|
NIGHTINGALE|WHITETHROAT|BLACKCAP|GOLDEN-CRESTED WREN|WILLOW-WREN|WOOD-WREN|SEDGE-WARBLER|
DIPPER|GREAT TITMOUSE|BLUE TITMOUSE|LONG-TAILED TITMOUSE|NUTHATCH|WREN|TREE-CREEPER|
PIED WAGTAIL|GREY WAGTAIL|MEADOW-PIPIT|SPOTTED FLYCATCHER|SWALLOW|MARTIN|GOLDFINCH|
CHAFFINCH|LINNET|BULLFINCH|CROSSBILL|CORN-BUNTING|CHOUGH|CARRION-CROW|RAVEN|ROOK|SKY-LARK|
SWIFT|NIGHTJAR|KINGFISHER|TAWNY OWL|GOLDEN EAGLE|SPARROW-HAWK|MERLIN|KESTREL|GANNET|
COMMON HERON|MALLARD|EIDER DUCK|RED GROUSE|LAPWING|GOLDEN PLOVER|RINGED PLOVER|
OYSTER-CATCHER|WOODCOCK|COMMON SANDPIPER|COMMON TERN|KITTIWAKE GULL|RAZORBILL|
COMMON GUILLEMOT|PUFFIN|RED-THROATED DIVER|STORM-PETREL""".replace("\n", "").split("|")


def inches(figure: str) -> float:
    """A scanned figure in inches, putting back a decimal point that the scan lost.

    A bare pair or three figures beginning 1 or 2 is a length over an inch (`16` is 1.6); any
    other bare figures of two or more are under one (`82` is 0.82).
    """
    parts = [p for p in re.split(r"\D+", figure) if p]
    if len(parts) > 1:
        return float(f"{parts[0]}.{parts[1]}")
    digits = parts[0]
    if not figure[0].isdigit():
        return float(f"0.{digits}")
    if len(digits) == 1:
        return float(digits)
    if digits[0] in "12":
        return float(f"{digits[0]}.{digits[1:]}")
    return float(f"0.{digits}")


def read(path: Path) -> dict[str, tuple[float, float, str]]:
    """Each species' first length and breadth in inches, with the sentences that give them."""
    text = re.sub(r"-\n\s*", "", path.read_text(encoding="utf-8", errors="replace"))
    heads = [(m.start(), m.group(1).strip()) for m in HEAD.finditer(text)]
    out: dict[str, tuple[float, float, str]] = {}
    for m in SIZE.finditer(text):
        above = [name for at, name in heads if at < m.start()]
        if not above or above[-1] in out:
            continue
        before = " ".join(text[max(0, m.start() - 400) : m.end()].split())
        start = before.rfind("eggs")
        said = before[before.rfind(". ", 0, start) + 2 :] if start >= 0 else ""
        out[above[-1]] = (inches(m.group(1)), inches(m.group(2)), said)
    return out


def table(folder: Path) -> list[dict[str, Any]]:
    """The kept species found in the 1899 text, the longest egg first."""
    later, earlier = read(folder / "saunders.txt"), read(folder / "s1889.txt")
    rows = []
    for name in KEPT:
        if name not in later:
            continue
        length, breadth, said = later[name]
        rows.append(
            {
                "bird": name.capitalize(),
                "length_in": length,
                "breadth_in": breadth,
                "agrees": name in earlier and earlier[name][:2] == (length, breadth),
                "in_1889": list(earlier[name][:2]) if name in earlier else None,
                "said": said,
            }
        )
    return sorted(rows, key=lambda r: -r["length_in"])


def main() -> None:
    """Write `eggs.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded texts")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    text = json.dumps(table(given.sources), indent=0, ensure_ascii=False)
    (given.out / "eggs.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
