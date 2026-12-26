"""The docs images the 0.3.0 release adds: the water options before and after, and their budget share.

Key types: `IMAGES_RELEASE`, the entries, which `support.docs_images.IMAGES` appends;
`SHARES_RELEASE`, their share of the image budget, which
`support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the release's images may weigh together.
SHARES_RELEASE: dict[str, int] = {"release-0.3.0": 350_000}


def _water(figure: str, fixture: str) -> DocsImage:
    """Return one before and after figure of a water option, painted on a fixture."""
    return DocsImage(
        f"how-to/water-{figure}.webp",
        "how_to_water",
        (("figure", figure),),
        fixture,
        720,
        "page",
        "webp-lossy",
        "release-0.3.0",
    )


IMAGES_RELEASE: tuple[DocsImage, ...] = (
    _water("lines", "ambleside"),
    _water("bridges", "oxford"),
)
