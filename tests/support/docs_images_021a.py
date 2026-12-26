"""The docs images 021 adds to the tutorials and front pages, and their budget share.

Key types: `IMAGES_021A`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_021A`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the slice's images may weigh together.
SHARES_021A: dict[str, int] = {"021a": 400_000}

#: Each opening program of the Painting with Python pages, and its picture's width in pixels.
_OPENINGS: tuple[tuple[str, int], ...] = (
    ("curves", 360),
    ("symmetry", 360),
    ("fractals", 300),
    ("pictures", 420),
    ("vector_drawing", 360),
    ("cased_strokes", 360),
)

IMAGES_021A: tuple[DocsImage, ...] = (
    *(
        DocsImage(
            f"painting-with-python/opening-{stem.replace('_', '-')}.webp",
            f"opening_{stem}",
            (),
            None,
            width,
            "page",
            "webp-lossy",
            "021a",
        )
        for stem, width in _OPENINGS
    ),
    DocsImage(
        "curves/kaleidoscope-moves.webp",
        "kaleidoscope",
        (("figure", "moves"),),
        None,
        720,
        "page",
        "webp-lossy",
        "021a",
    ),
    DocsImage(
        "painting-with-python/fern-maps.webp",
        "fern",
        (("figure", "maps"),),
        None,
        600,
        "page",
        "webp-lossy",
        "021a",
        # The fern's fine dots weigh more than a wash's flat ground.
        quality=80,
    ),
    DocsImage(
        "painting-with-python/derwentwater-stages.webp",
        "derwentwater",
        (("figure", "stages"),),
        None,
        720,
        "page",
        "webp-lossy",
        "021a",
    ),
)
