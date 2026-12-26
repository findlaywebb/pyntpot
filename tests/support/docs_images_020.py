"""The docs images 020 adds: the theme how-to's figures, Oxford in the packaged themes, and their budget share.

Key types: `IMAGES_020`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_020`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the slice's images may weigh together.
SHARES_020: dict[str, int] = {"020-theme-page": 1_200_000}

#: Each figure of `examples/how_to_theme.py`, with the fixture it is painted on.
_FIGURES: tuple[tuple[str, str], ...] = (
    ("themes", "ambleside"),
    ("first", "ambleside"),
    ("transparency", "ambleside"),
    ("colours", "ambleside"),
    ("palette", "ambleside"),
    ("pigments", "ambleside"),
    ("extends", "ambleside"),
    ("effects", "ambleside"),
    ("reserve", "ambleside"),
    ("unions", "ambleside"),
    ("cover-order", "oxford"),
    ("pins", "oxford"),
    ("pin-angle", "oxford"),
)


def _entry(image: str, stem: str, figure: str, fixture: str) -> DocsImage:
    """Return one page-width figure of the slice."""
    return DocsImage(
        image,
        stem,
        (("figure", figure),),
        fixture,
        720,
        "page",
        "webp-lossy",
        "020-theme-page",
    )


IMAGES_020: tuple[DocsImage, ...] = (
    *(
        _entry(f"how-to/theme-{figure}.webp", "how_to_theme", figure, fixture)
        for figure, fixture in _FIGURES
    ),
    *(
        _entry(f"map-styles/oxford-{theme}.webp", "map_styles", theme, "oxford")
        for theme in ("pen-and-ink", "sepia", "bold", "winter")
    ),
)
