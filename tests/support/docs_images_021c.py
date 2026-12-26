"""The docs images 021 adds to the how-tos about how a map looks, and their budget share.

Key types: `IMAGES_021C`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_021C`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage, Encoding

#: The most the slice's images may weigh together.
SHARES_021C: dict[str, int] = {"021c": 550_000}

#: Each image's name under `how-to/`, with its script, figure, fixture and encoding.
_FIGURES: tuple[tuple[str, str, str, str | None, Encoding], ...] = (
    ("card-sizes", "map_comparisons", "card-sizes", "ambleside", "webp-lossy"),
    ("seeds", "map_comparisons", "seeds", "ambleside", "webp-lossy"),
    ("relief-fell", "map_comparisons", "relief", "ambleside", "webp-lossy"),
    ("contours", "map_comparisons", "contours", "ambleside", "webp-lossy"),
    ("water-lines-close", "how_to_water", "close-lines", "ambleside", "webp-lossy"),
    ("font-traces", "lettering_comparisons", "traces", None, "webp-lossy"),
    ("command-line-words", "lettering_comparisons", "words", None, "webp-lossy"),
    ("title-inks", "lettering_comparisons", "title-inks", None, "webp-lossy"),
    ("brush-ids", "brush_sheet", "sheet", None, "webp-lossy"),
    ("wash-colours", "how_to_wash_colour", "named", None, "webp-lossy"),
    ("own-shapes-more", "how_to_own_shapes", "more", None, "webp-lossy"),
)

IMAGES_021C: tuple[DocsImage, ...] = tuple(
    DocsImage(
        f"how-to/{name}.webp",
        stem,
        (("figure", figure),),
        fixture,
        720,
        "page",
        encoding,
        "021c",
    )
    for name, stem, figure, fixture, encoding in _FIGURES
)
