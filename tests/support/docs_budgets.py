"""The byte budgets the docs images keep to: by kind, by slice, and for the whole directory.

Key types: `KIND_BUDGET_BYTES`, the size one file may reach by its kind;
`SLICE_SHARE_BYTES`, what each slice's images may add up to; `TOTAL_BUDGET_BYTES`, the
whole of `docs/images/`.

Sizes are decimal: a kilobyte is 1000 bytes. Over its kind's budget, an entry goes lossy
if it is a wash, else to a smaller width. A slice that registers entries adds its share to
`SLICE_SHARE_BYTES`; the newer entry modules hold their own shares, which are merged in
here.

It holds no entry and measures no file: `support.docs_images` holds the registry, and
`tests/docs/test_docs_images.py` weighs the committed files against these budgets.
"""

from support.docs_images_009a import SHARES_009A
from support.docs_images_020 import SHARES_020
from support.docs_images_021a import SHARES_021A
from support.docs_images_021b import SHARES_021B
from support.docs_images_021c import SHARES_021C
from support.docs_images_021d import SHARES_021D
from support.docs_images_027 import SHARES_027
from support.docs_images_028 import SHARES_028
from support.docs_images_029 import SHARES_029
from support.docs_images_030 import SHARES_030
from support.docs_images_031 import SHARES_031
from support.docs_images_038 import SHARES_038
from support.docs_images_041 import SHARES_041
from support.docs_images_release import SHARES_RELEASE

#: The most one file may weigh, by kind. The social preview stays under GitHub's 1 MB limit.
KIND_BUDGET_BYTES: dict[str, int] = {
    "thumbnail": 60_000,
    "page": 250_000,
    "hero": 400_000,
    "preview": 900_000,
}

#: The most one slice's images may weigh together.
SLICE_SHARE_BYTES: dict[str, int] = {
    "P7.4": 500_000,
    "P7.5": 500_000,
    "P7.6a": 400_000,
    "P7.6b": 400_000,
    "P7.6c": 400_000,
    "P7.7": 600_000,
    "P7.8": 300_000,
    "P7.9": 500_000,
    "P7.10": 500_000,
    "P7.V12b": 1_000_000,
    "P7.13": 2_700_000,
    "P7.14": 200_000,
    "P7.V10": 300_000,
    "P7.V12d": 150_000,
    "P7.V12c": 600_000,
    "P7.V12a": 300_000,
    "P7.V14": 100_000,
    "glyph-sheet": 250_000,
    **SHARES_009A,
    **SHARES_RELEASE,
    **SHARES_020,
    **SHARES_021A,
    **SHARES_021B,
    **SHARES_021C,
    **SHARES_021D,
    **SHARES_027,
    **SHARES_029,
    **SHARES_030,
    **SHARES_031,
    **SHARES_028,
    **SHARES_038,
    **SHARES_041,
}

#: The most all of `docs/images/` may weigh.
TOTAL_BUDGET_BYTES = 7_000_000
