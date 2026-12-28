"""The docs images of the how-to for maps of countries, and their budget share.

Key types: `IMAGES_041`, the entries, which `support.docs_images.IMAGES` appends; `SHARES_041`,
their share of the image budget, which `support.docs_budgets.SLICE_SHARE_BYTES` includes.

It holds no image path rule of its own: `support.docs_image` describes an entry, and
`support.docs_budgets` holds the kind and total budgets.
"""

from support.docs_image import DocsImage, Option

#: The most the images may weigh together.
SHARES_041: dict[str, int] = {"041-atlas": 200_000}

_MAP, _NUMBERS = "map_of_countries", "how_to_numbers_on_a_map"
#: Each picture's name, the script and the options it is painted with, and its width.
_PICTURES: tuple[tuple[str, str, tuple[Option, ...], int], ...] = (
    ("map-of-countries", _MAP, (), 680),
    ("numbers-on-a-map-shaded", _NUMBERS, (("step", 1),), 480),
    ("numbers-on-a-map-figures", _NUMBERS, (("step", 2),), 480),
    ("numbers-on-a-map-finished", _NUMBERS, (), 680),
)

IMAGES_041: tuple[DocsImage, ...] = tuple(
    DocsImage(
        f"how-to/{name}.webp",
        script,
        options,
        None,
        width,
        "page",
        "webp-lossy",
        "041-atlas",
        quality=74,
    )
    for name, script, options, width in _PICTURES
)
