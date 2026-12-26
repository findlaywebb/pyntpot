"""The docs images 021 adds to the explanation and reference pages, and their budget share.

Key types: `IMAGES_021D`, the entries in page order, which `support.docs_images.IMAGES` appends;
`SHARES_021D`, their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES`
includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage

#: The most the slice's images may weigh together.
SHARES_021D: dict[str, int] = {"021d": 550_000}


def _page(image: str, stem: str, figure: str | None, fixture: str | None = None) -> DocsImage:
    """Return one picture as wide as a page, painted by its script's `figure` when it has one."""
    options = () if figure is None else (("figure", figure),)
    return DocsImage(image, stem, options, fixture, 720, "page", "webp-lossy", "021d")


IMAGES_021D: tuple[DocsImage, ...] = (
    *(
        _page(f"explanation/map-{figure}.webp", "map_stages", figure, "ambleside")
        for figure in ("stages", "plates")
    ),
    _page("explanation/painting-stages.webp", "painting_stages", None),
    DocsImage(
        "explanation/wash-behaviours.webp",
        "wash_stages",
        (("figure", "behaviours"), ("size", 720)),
        None,
        720,
        "page",
        "webp-lossy",
        "021d",
    ),
    *(
        _page(f"reference/style-{figure}.webp", "style_field_maps", figure, "ambleside")
        for figure in ("roads", "rivers", "land-cover", "ribbon")
    ),
)
