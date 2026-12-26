"""The docs images 021 adds to the how-tos about what is on the map, and their budget share.

Key types: `IMAGES_021B`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_021B`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the slice's images may weigh together.
SHARES_021B: dict[str, int] = {"021b": 350_000}

#: Each figure of `examples/how_to_names_on_the_map.py`, with the fixture it is painted on.
_FIGURES: tuple[tuple[str, str], ...] = (
    ("intents", "ambleside"),
    ("stretch", "ambleside"),
    ("wrap", "y-fenni"),
    ("places", "ambleside"),
    ("chosen", "ambleside"),
    ("notes", "ambleside"),
)

IMAGES_021B: tuple[DocsImage, ...] = tuple(
    DocsImage(
        f"how-to/names-{figure}.webp",
        "how_to_names_on_the_map",
        (("figure", figure),),
        fixture,
        720,
        "page",
        "webp-lossy",
        "021b",
        80,
    )
    for figure, fixture in _FIGURES
)
