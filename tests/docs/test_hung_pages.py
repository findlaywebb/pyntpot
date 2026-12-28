"""The hung gallery is whole: every picture hangs and has a page, every address is good, and nothing is dead."""

import html
import re
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from support.hung_frame import (
    FRONT,
    Gallery,
    document,
    link,
    parts,
    picture_address,
    read_gallery,
    room_address,
)
from support.hung_pages import copied_files, hung_pages
from support.hung_reader import Seen, absolute, stand_in_gallery
from support.hung_rooms import front_page, room_page
from support.painted import FullSize, write_stamp
from support.pictures import (
    Family,
    Picture,
    detail_path,
    lettering_path,
    picture_path,
    slug,
    thumbnail_path,
)
from support.site_pages import DOCS

_FULL = FullSize((1200, 900), ("paper_plate", "wash", "ink_lines", "inscribe"))

#: What the theme puts on the site by itself.
_OF_THE_THEME = {"", "assets/images/favicon.png"}


@pytest.fixture(scope="module")
def gallery() -> Gallery:
    """The repository's gallery."""
    return stand_in_gallery()


@pytest.fixture(scope="module")
def pages(gallery: Gallery, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Seen]:
    """Every hung page by its address, with no painted folder there."""
    made = hung_pages(gallery, tmp_path_factory.mktemp("painted"))
    return {address: Seen(page) for address, page in made.items()}


def _figures(page: Seen) -> list[str]:
    """Return the ids of a page's figures that have one."""
    return [ident for each in page.named("figure") if (ident := each.get("id")) is not None]


class TestEveryPicture:
    """A picture is where a visitor looks for it."""

    def test_it_hangs_whole_once_in_its_room(
        self, gallery: Gallery, pages: dict[str, Seen]
    ) -> None:
        """A room's figures have its pictures' ids, each once."""
        for family in gallery.families:
            hung = _figures(pages[room_address(family)])
            assert sorted(hung) == sorted(picture.anchor for picture in family.pictures)

    def test_it_has_a_page_that_names_it(self, gallery: Gallery, pages: dict[str, Seen]) -> None:
        """The page's one heading of the first level is on every page, and its picture is described."""
        for family in gallery.families:
            for picture in family.pictures:
                page = pages[picture_address(family, picture)]
                assert picture.alt in [each["alt"] for each in page.named("img")]
                assert picture.title in "".join(page.text)

    def test_the_first_page_says_how_many_more_there_are(
        self, gallery: Gallery, pages: dict[str, Seen]
    ) -> None:
        """What is not on a room's first walls is counted, and the count leads to the room."""
        text = "".join(pages[FRONT].text)
        for family in gallery.families:
            shown = {
                hung.picture.script
                for wall in gallery.walls(family)[: family.front]
                for hung in wall
                if hung.spot is None
            }
            assert (f"more in {family.title}" in text) == (len(shown) < len(family.pictures))


class TestEveryPage:
    """What holds of each page, whatever is on it."""

    def test_an_address_leads_somewhere(self, gallery: Gallery, pages: dict[str, Seen]) -> None:
        """Each `href` and `src` is a page or a file of the site, with the id it names, or a link to another site."""
        there = {*pages, *copied_files(gallery), *_OF_THE_THEME}
        for address, page in pages.items():
            for tag, target in page.leads():
                if target.startswith("https:"):
                    assert tag == "a", (address, target)
                    continue
                path, ident = absolute(target, address)
                if path.startswith("reference/"):
                    source = DOCS / f"{path.rstrip('/')}.md"
                    assert not ident or f"::: {ident}" in source.read_text(encoding="utf-8")
                    continue
                assert path in there or (DOCS / path).is_file(), (address, target)
                if re.fullmatch(r"at-\d+-\d+", ident):
                    # A spot on the sheet, for the script to open the close view at, and no id.
                    assert "plate" in pages[path].ids(), target
                    continue
                assert not ident or path not in pages or ident in pages[path].ids(), target

    def test_it_can_be_read_without_its_pictures(self, pages: dict[str, Seen]) -> None:
        """It has one heading of the first level, a description of each picture, and no id twice."""
        for address, page in pages.items():
            assert len(page.named("h1")) == 1, address
            assert all("alt" in each for each in page.named("img")), address
            assert len(page.ids()) == len(set(page.ids())), address

    def test_nothing_moves_as_it_loads(self, pages: dict[str, Seen]) -> None:
        """Each image says its width and height."""
        for address, page in pages.items():
            shown = page.named("img")
            assert all(each.get("width") and each.get("height") for each in shown), address

    def test_only_what_is_seen_first_is_asked_for_at_once(
        self, gallery: Gallery, pages: dict[str, Seen]
    ) -> None:
        """The first wall and the first name go before the rest, on the first page and in each room, and the rest wait."""
        opening = gallery.families[0]
        for address, family in [(FRONT, opening)] + [
            (room_address(f), f) for f in gallery.families
        ]:
            shown = pages[address].named("img")
            at_once = [each["src"] for each in shown if each.get("loading") != "lazy"]
            wall = [each for each in gallery.walls(family)[0] if each.spot is None]
            expected = [picture_path(family, each.picture) for each in wall]
            expected.append(lettering_path(family))
            led = [absolute(str(each), address)[0].removeprefix(FRONT) for each in at_once]
            assert sorted(led) == sorted(expected), address
            assert all(each["fetchpriority"] == "high" for each in shown if each["src"] in at_once)

    def test_a_picture_that_has_not_come_yet_has_its_tone(
        self, gallery: Gallery, pages: dict[str, Seen]
    ) -> None:
        """The place of every picture and detail has a colour of its own, and a room's lettered name has none."""
        names = {lettering_path(family) for family in gallery.families}
        for address, page in pages.items():
            for each in page.named("img"):
                path = absolute(str(each["src"]), address)[0].removeprefix(FRONT)
                toned = re.fullmatch(r"--tone:#[0-9a-f]{6}", each.get("style") or "")
                assert bool(toned) == (path not in names), (address, path)

    def test_it_has_no_control_that_only_the_script_can_work(self, pages: dict[str, Seen]) -> None:
        """With no script running there is no dead button, box or slider."""
        for address, page in pages.items():
            assert not page.named("button", "input", "select", "textarea", "form"), address

    def test_the_bar_leads_out_and_round(self, gallery: Gallery, pages: dict[str, Seen]) -> None:
        """Every page has the ways to the site's home, the gallery's first page and each room."""
        rooms = {room_address(family) for family in gallery.families}
        for address, page in pages.items():
            led = {absolute(target, address)[0] for tag, target in page.leads() if tag == "a"}
            assert {"", FRONT, *rooms} <= led, address


def test_a_tone_is_the_mean_colour_of_the_small_picture(tmp_path: Path) -> None:
    """Half of one colour and half of another come to the colour between them, for the picture, its detail and itself."""
    family = Family(
        name="marks",
        title="Marks",
        place=1,
        intro="Marks.",
        pictures=(Picture(script="dot", title="Dot", alt="A dot", how="One wash."),),
    )
    dot = family.pictures[0]
    small = Image.new("RGB", (40, 20), (200, 100, 0))
    small.paste((100, 200, 40), (20, 0, 40, 20))
    path = tmp_path / thumbnail_path(family, dot)
    path.parent.mkdir(parents=True)
    small.save(path, lossless=True)
    tones = read_gallery([family], {}, tmp_path).tones
    assert tones == {
        picture_path(family, dot): "#969614",
        thumbnail_path(family, dot): "#969614",
        detail_path(family, dot): "#969614",
    }


def test_every_address_of_the_old_pages_is_kept(pages: dict[str, Seen]) -> None:
    """Each heading of `docs/pictures/*.md` is an id on the hung page that has the page's address."""
    for source in (DOCS / "pictures").glob("*.md"):
        address = FRONT if source.stem == "index" else f"{FRONT}{source.stem}/"
        written = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", source.read_text(encoding="utf-8"))
        headings = re.findall(r"^#{1,2} (.+)$", written, re.MULTILINE)
        assert headings
        assert {slug(each) for each in headings} <= set(pages[address].ids()), source.name


class TestARoom:
    """A room is whole with little in its file, and without what is not there yet."""

    @pytest.fixture
    def small(self) -> tuple[Gallery, Family]:
        """A gallery of one room with three pictures, one of them wide."""
        family = Family(
            name="marks",
            title="Marks",
            place=1,
            intro="Marks.",
            pictures=tuple(
                Picture(script=script, title=script.title(), alt=f"The {script}", how="One wash.")
                for script in ("dot", "line", "band")
            ),
        )
        ratios = {"dot": 1.0, "line": 0.7, "band": 3.0}
        sizes = {
            picture_path(family, each): (round(1000 * ratios[each.script]), 1000)
            for each in family.pictures
        }
        return Gallery((family,), sizes, {"marks#marks": "<p>Marks.</p>"}), family

    def test_with_no_new_key_it_is_complete(self, small: tuple[Gallery, Family]) -> None:
        """Hung by rule, with its title in type and no labels."""
        gallery, family = small
        room = Seen(room_page(gallery, family))
        assert set(_figures(room)) == {"dot", "line", "band"}
        assert {"pair", "wide"} <= room.classes()
        assert len(room.named("img")) == 3
        assert "Marks" in "".join(room.text)

    def test_a_lettered_name_takes_the_place_of_the_type(
        self, small: tuple[Gallery, Family]
    ) -> None:
        """The lettering is an image that says the room's name, in the heading that keeps its id."""
        gallery, family = small
        gallery = replace(gallery, sizes={**gallery.sizes, lettering_path(family): (400, 100)})
        room = Seen(room_page(gallery, family))
        assert room.named("h1") == [{"id": "marks"}]
        assert room.named("img")[0]["alt"] == "Marks"

    def test_a_detail_leads_to_its_spot(self, small: tuple[Gallery, Family]) -> None:
        """A detail opens the close view where it was cut from."""
        gallery, family = small
        family = family.model_copy(update={"hang": [["dot@.86,.4", "dot"]]})
        sizes = {**gallery.sizes, detail_path(family, family.pictures[0]): (1080, 900)}
        room = Seen(room_page(Gallery((family,), sizes, gallery.words), family))
        assert "dot/#at-86-40" in [target for _, target in room.leads()]
        assert {"facing", "detail"} <= room.classes()

    def test_a_detail_is_no_picture_of_its_own(self, small: tuple[Gallery, Family]) -> None:
        """A picture with a detail is once among the pictures in the order they hang."""
        gallery, family = small
        family = family.model_copy(update={"hang": [["dot@.5,.4", "dot"]]})
        sizes = {**gallery.sizes, detail_path(family, family.pictures[0]): (1080, 900)}
        order = Gallery((family,), sizes, gallery.words).order()
        assert [picture.script for _, picture in order] == ["dot", "line", "band"]

    def test_with_all_its_pictures_on_the_first_page_none_are_left(
        self, small: tuple[Gallery, Family]
    ) -> None:
        """A small room has no count of how many more there are."""
        gallery, _ = small
        words = {**gallery.words, "index#paint-one-yourself": "<p>Copy a script.</p>"}
        assert " more in " not in front_page(replace(gallery, words=words))

    def test_a_detail_with_no_file_is_left_off_its_wall(
        self, small: tuple[Gallery, Family]
    ) -> None:
        """The picture beside it hangs alone, and a wall of nothing else is not there."""
        gallery, family = small
        family = family.model_copy(update={"hang": [["dot@.5,.4", "dot"], ["line@.5,.5"]]})
        gallery = Gallery((family,), gallery.sizes, gallery.words)
        assert [[hung.picture.script for hung in wall] for wall in gallery.walls(family)] == [
            ["dot"],
            ["line"],
            ["band"],
        ]
        assert "detail" not in Seen(room_page(gallery, family)).classes()

    def test_the_first_page_opens_with_a_picture(self, gallery: Gallery) -> None:
        """The first room's first wall stands before the room's name, and the other rooms' names before their walls."""
        page = front_page(gallery)
        first = gallery.walls(gallery.families[0])[0][0].picture
        assert page.index(html.escape(first.title)) < page.index("room-head")
        second = page[page.index(f'<section id="{slug(gallery.families[1].title)}"') :]
        assert second.index("room-head") < second.index("<figure")


def test_the_tiles_of_a_painted_sheet_go_out_with_its_page(
    gallery: Gallery, tmp_path: Path
) -> None:
    """What was painted from the committed picture is copied but for its last stage, and nothing older is."""
    (family, picture), (other_family, other) = gallery.order()[:2]
    committed = (DOCS / "pictures" / picture_path(family, picture)).read_bytes()
    write_stamp(tmp_path / picture.name, "now", committed, _FULL.size, _FULL.stages)
    write_stamp(tmp_path / other.name, "then", b"older", _FULL.size, _FULL.stages)
    files = copied_files(gallery, tmp_path)
    here = picture_address(family, picture)
    assert files[f"{here}tiles/2-1.webp"] == tmp_path / picture.name / "tiles/2-1.webp"
    assert f"{here}stages/02.webp" in files
    assert f"{here}stages/03.webp" not in files
    assert not [each for each in files if each.startswith(picture_address(other_family, other))]


class TestAddresses:
    """An address is written as the page that has it needs it."""

    @pytest.mark.parametrize(
        ("target", "here", "written"),
        [
            ("", "pictures/", "../"),
            ("pictures/", "pictures/", "./"),
            ("pictures/atlas/", "pictures/", "atlas/"),
            ("pictures/atlas/#africa", "pictures/atlas/", "#africa"),
            ("pictures/atlas/africa.webp", "pictures/atlas/africa/", "../africa.webp"),
        ],
        ids=["home", "itself", "a-page", "an-id-on-itself", "a-file"],
    )
    def test_it_is_relative(self, target: str, here: str, written: str) -> None:
        """So the site works in whatever folder it is served from."""
        assert link(target, here) == written

    def test_a_title_is_written_as_text(self, gallery: Gallery) -> None:
        """What has a mark of HTML in it is shown and not read as a tag."""
        page = document(gallery, FRONT, "A < B", "<p>x</p>", about='The "sky" & more')
        assert "<title>A &lt; B</title>" in page
        assert 'content="The &quot;sky&quot; &amp; more"' in page


def test_a_rendered_page_is_taken_apart_at_its_headings() -> None:
    """Each part is what follows a heading of the first or second level, up to the next one."""
    page = '<h1 id="a">A</h1>\n<p>one</p>\n<h2 id="b">B</h2><h3 id="c">C</h3><p>two</p>'
    assert parts(page) == {"a": "<p>one</p>", "b": '<h3 id="c">C</h3><p>two</p>'}


def test_what_is_for_a_reader_on_github_is_left_out() -> None:
    """A line that sends a reader of the Markdown to the site is not in a room's words, and the words after it are."""
    page = (
        '<h1 id="a">A</h1>\n<p class="on-github" data-search-exclude>Reading this on GitHub? It is on\n'
        '<a href="https://site/a/">the site</a> too.</p>\n<p>one <em>and</em></p>\n<h2 id="b">B</h2><p>two</p>'
    )
    assert parts(page) == {"a": "<p>one <em>and</em></p>", "b": "<p>two</p>"}
