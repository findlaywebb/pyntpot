"""Rebuild `texts.json`: short passages for journal pages, copied from downloaded books.

It fetches nothing. Give it a folder holding the books' text files that `README.md` beside it
lists. Each passage runs from its first words to its last, with the book's line breaks closed up.
"""

import argparse
import json
from pathlib import Path
from typing import Any

#: A passage's key, the file it is in, who wrote it and where, its first words and its last.
PASSAGES = (
    (
        "grasmere_daffodils",
        "42856.txt",
        "Dorothy Wordsworth, Grasmere journal, Thursday 15 April 1802, ed. Knight, 1897, vol. 1",
        "When we were in the woods beyond",
        "simplicity, unity, and life of that one busy highway.",
    ),
    (
        "selborne_swifts",
        "1408.txt",
        "Gilbert White, The Natural History of Selborne, to Thomas Pennant, Letter X",
        "How strange is it that the swift",
        "an uncommon assemblage of summer and winter birds.",
    ),
    (
        "selborne_tortoise",
        "1408.txt",
        "Gilbert White, The Natural History of Selborne, to Daines Barrington, Letter L",
        "While I was writing this letter, a moist and warm afternoon",
        "a very amusing occurrence!",
    ),
    (
        "darwin_beetles",
        "2010.txt",
        "Charles Darwin, Autobiography, ed. Francis Darwin",
        "I will give a proof of my zeal",
        "which was lost, as was the third one.",
    ),
    (
        "dickens_royal_charter",
        "914.txt",
        "Charles Dickens, The Uncommercial Traveller, The Shipwreck",
        "O reader, haply turning this page",
        "has never stirred since!",
    ),
    (
        "howard_cirrus",
        "howard.txt",
        "Luke Howard, On the Modifications of Clouds, 3rd ed., 1865",
        "Parallel, flexuous, or diverging fibres",
        "in all directions.",
    ),
    (
        "howard_cumulus",
        "howard.txt",
        "Luke Howard, On the Modifications of Clouds, 3rd ed., 1865",
        "Convex or conical heaps",
        "from a horizontal base.",
    ),
    (
        "howard_stratus",
        "howard.txt",
        "Luke Howard, On the Modifications of Clouds, 3rd ed., 1865",
        "A widely extended, continuous, horizontal sheet",
        "from below upward.",
    ),
)


def passage(text: str, first: str, last: str) -> str:
    """The words from `first` to the next `last`, spaced singly."""
    flat = " ".join(text.split())
    start = flat.index(first)
    return flat[start : flat.index(last, start) + len(last)]


def passages(folder: Path) -> dict[str, dict[str, Any]]:
    """Each passage and where it comes from."""
    return {
        key: {
            "from": source,
            "text": passage((folder / name).read_text(encoding="utf-8-sig"), first, last),
        }
        for key, name, source, first, last in PASSAGES
    }


def main() -> None:
    """Write `texts.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded books")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    text = json.dumps(passages(given.sources), indent=1, ensure_ascii=False)
    (given.out / "texts.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
