"""Every hung page of the gallery by its address, and the files that go out beside them.

`hung_pages` is all that the site's build asks for: the first page, a page a room, a page a picture and
the index in its two orders. It takes the place of what MkDocs makes of `docs/pictures/*.md` at the same
addresses, and adds the rest (`tests/gallery_hook.py`). `copied_files` says which painted files and which
files of the repository the pages lead to and MkDocs does not know of.

It reads the scripts, the committed pictures and the painted folders, and writes nothing.
"""

from collections.abc import Mapping
from pathlib import Path

from support import REPO_ROOT
from support.hung_frame import BY_ROOM, FRONT, PAINTED_WITH, Gallery, picture_address, room_address
from support.hung_index import by_room_page, painted_with_page
from support.hung_picture import Behind, picture_page
from support.hung_rooms import front_page, room_page
from support.painted import (
    FEWEST_STAGES,
    PAINTED_DIR,
    FullSize,
    read_full_size,
    stage_path,
)
from support.painted_with import painted_with
from support.pictures import GALLERY_DIR, PICTURES_DIR, picture_path
from support.readings import readings

#: The face the pages set their titles in, and its licence, by where each goes on the site.
FACE: Mapping[str, Path] = {
    "assets/OldStandard-Regular.ttf": REPO_ROOT
    / "src/pyntpot/letters/fonts/OldStandard-Regular.ttf",
    "assets/LICENSE-OldStandard.txt": REPO_ROOT / "LICENSE-FONT-OLD-STANDARD",
}


def _full_sizes(gallery: Gallery, painted: Path) -> dict[str, FullSize]:
    """Return the sheets that are painted at full size and are of the committed pictures, by script."""
    found = {
        picture.script: read_full_size(
            painted / picture.name, (GALLERY_DIR / picture_path(family, picture)).read_bytes()
        )
        for family in gallery.families
        for picture in family.pictures
    }
    return {script: full for script, full in found.items() if full}


def hung_pages(gallery: Gallery, painted: Path = PAINTED_DIR) -> dict[str, str]:
    """Return every page's HTML by its address.

    Args:
        gallery: The gallery.
        painted: Where the painted folders are; none need be there.
    """
    full = _full_sizes(gallery, painted)
    names = {
        picture.script: painted_with(picture.script)
        for family in gallery.families
        for picture in family.pictures
    }
    single = {
        picture_address(family, picture): picture_page(
            gallery,
            family,
            picture,
            Behind(
                (PICTURES_DIR / f"{picture.script}.py").read_text(encoding="utf-8"),
                names[picture.script],
                full.get(picture.script),
                readings(picture.script),
            ),
        )
        for family in gallery.families
        for picture in family.pictures
    }
    return {
        FRONT: front_page(gallery),
        **{room_address(family): room_page(gallery, family) for family in gallery.families},
        **single,
        BY_ROOM: by_room_page(gallery, names),
        PAINTED_WITH: painted_with_page(gallery, names),
    }


def copied_files(gallery: Gallery, painted: Path = PAINTED_DIR) -> dict[str, Path]:
    """Return the files the pages lead to that are not in `docs/`, by where each goes on the site."""
    full = _full_sizes(gallery, painted)
    files = dict(FACE)
    for family, picture in gallery.order():
        if held := full.get(picture.script):
            before = len(held.stages) - 1 if len(held.stages) >= FEWEST_STAGES else 0
            shown = [stage_path(number) for number in range(before)]
            files |= {
                f"{picture_address(family, picture)}{path}": painted / picture.name / path
                for path in (*held.tiles, *shown)
            }
    return files
