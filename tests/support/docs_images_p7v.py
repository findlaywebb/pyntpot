"""The docs images of the slices P7.V10 to P7.V14, P7.14 and the glyph sheet.

Key types: `IMAGES_P7V`, the entries in slice order, which `support.docs_images.IMAGES`
appends after `support.docs_images_p7.IMAGES_P7`. Each slice's block sits under a comment
naming it.

It holds no image path rule and no budget of its own: `support.docs_image` describes an
entry, and `support.docs_budgets` holds every budget, these slices' shares included.
"""

from support.docs_image import DocsImage
from support.docs_images_p7 import place_card

IMAGES_P7V: tuple[DocsImage, ...] = (
    # P7.V10: the Ambleside hero card, in its showcase theme.
    place_card("ambleside", "examples/themes/ambleside.yaml", None, "P7.V10"),
    # P7.V12d: the SVG drawing a step at a time (the finished painting is P7.6c's entry above).
    *(
        DocsImage(
            f"painting-with-python/svg-{figure}.webp",
            "svg_drawing",
            (("figure", figure),),
            None,
            720,
            "page",
            encoding,
            "P7.V12d",
        )
        for figure, encoding in (
            ("flat", "webp-lossless"),
            ("washes", "webp-lossy"),
            ("ink", "webp-lossy"),
        )
    ),
)

IMAGES_P7V += (
    # P7.V12c: the tree, the tree family and the fern family.
    DocsImage(
        "painting-with-python/tree.webp",
        "trees",
        (("figure", "tree"),),
        None,
        600,
        "page",
        "webp-lossy",
        "P7.V12c",
    ),
    DocsImage(
        "painting-with-python/tree-family.webp",
        "trees",
        (("figure", "family"),),
        None,
        720,
        "page",
        "webp-lossy",
        "P7.V12c",
    ),
    DocsImage(
        "painting-with-python/fern-family.webp",
        "fern",
        (("figure", "family"),),
        None,
        900,
        "page",
        "webp-lossy",
        "P7.V12c",
    ),
)

IMAGES_P7V += (
    # P7.V12b: the watercolour tutorial's variation grids, one per rung, and the hand and nib page's two grids.
    *(
        DocsImage(
            f"tutorials/grid-{figure}.webp",
            "tutorial_grids",
            (("figure", figure),),
            None,
            720,
            "page",
            encoding,
            "P7.V12b",
        )
        for figure, encoding in (
            ("paper", "webp-lossy"),
            ("wash", "webp-lossy"),
            ("brush", "webp-lossy"),
            ("pigments", "webp-lossy"),
            ("nib", "webp-lossless"),
            ("lettering", "webp-lossless"),
            ("composition", "webp-lossy"),
        )
    ),
    *(
        DocsImage(
            f"explanation/nib-{figure}.webp",
            "nib_stages",
            (("figure", figure), ("size", 840)),
            None,
            840,
            "page",
            encoding,
            "P7.V12b",
        )
        for figure, encoding in (("angles", "webp-lossy"), ("hands", "webp-lossless"))
    ),
)

IMAGES_P7V += (
    # P7.V12a: the route-ink grid, three treatments by four colours on the Ambleside card, and the command-line how-to's map.
    DocsImage(
        "how-to/route-ink-grid.webp",
        "how_to_route_ink",
        (("figure", "grid"), ("theme", "examples/themes/ambleside.yaml")),
        "ambleside",
        720,
        "page",
        "webp-lossy",
        "P7.V12a",
    ),
    DocsImage(
        "how-to/command-line.webp",
        "route_map",
        (),
        "oxford",
        720,
        "page",
        "webp-lossy",
        "P7.V12a",
    ),
)

IMAGES_P7V += (
    # P7.14: the docs site's paper and brush-stroke rule.
    DocsImage(
        "site/paper.webp",
        "site_theme",
        (("figure", "paper"),),
        None,
        512,
        "page",
        "webp-lossy",
        "P7.14",
    ),
    DocsImage(
        "site/rule.webp",
        "site_theme",
        (("figure", "rule"),),
        None,
        1600,
        "page",
        "webp-lossy",
        "P7.14",
    ),
)

IMAGES_P7V += (
    # P7.V14: the painted band behind the site's header; the paper and the rule above are
    # repainted at their new sizes.
    DocsImage(
        "site/header.webp",
        "site_theme",
        (("figure", "header"),),
        None,
        1600,
        "page",
        "webp-lossy",
        "P7.V14",
    ),
)

IMAGES_P7V += (
    # glyph-sheet: every printable ASCII glyph of the hand, in cells and as small running lines.
    DocsImage(
        "reference/glyph-sheet.webp",
        "glyph_sheet",
        (),
        None,
        720,
        "page",
        "webp-lossless",
        "glyph-sheet",
    ),
)
