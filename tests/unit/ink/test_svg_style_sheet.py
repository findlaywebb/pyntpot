"""The rules of a `style` element: which reach a shape, which of them stands, and which are refused."""

import pytest

from support.svg import read_body

SQUARE = 'd="M 0 0 h 10 v 10 z"'
SHAPE = f'<g class="wing"><path id="one" class="spot dark" fill="gray" {SQUARE}/></g>'


def fill_under(tmp_path, css, shape=SHAPE, around="<style>{}</style>"):
    """The fill a shape comes to under a style sheet."""
    (found,) = read_body(tmp_path, around.format(css) + shape)
    return found.fill


class TestWhichStands:
    """Rules count by what they name, then by their order."""

    @pytest.mark.parametrize(
        ("css", "fill"),
        [
            ("circle{fill:red}", "#808080"),
            ("*{fill:red}", "#ff0000"),
            ("path{fill:red} *{fill:blue}", "#ff0000"),
            (".spot{fill:red} path{fill:blue}", "#ff0000"),
            (".spot{fill:red} .dark{fill:blue}", "#0000ff"),
            (".dark.spot{fill:red} .dark{fill:blue}", "#ff0000"),
            ("path.spot{fill:red} .spot{fill:blue}", "#ff0000"),
            ("#one{fill:red} path.dark.spot{fill:blue}", "#ff0000"),
            ("#two, .spot, circle{fill:red}", "#ff0000"),
            (".spots{fill:red} #one.wing{fill:red} path#two{fill:red}", "#808080"),
            (".spot{fill:red;stroke:blue} .dark{stroke:lime}", "#ff0000"),
            (".spot{fill:red}.spot{}", "#ff0000"),
            ("/* } */ .spot /**/ { fill /* a */ : red }", "#ff0000"),
            (".spot{font-family:serif;-webkit-thing:1}", "#808080"),
            ("<![CDATA[.spot{fill:red}]]>", "#ff0000"),
            ("", "#808080"),
        ],
    )
    def test_the_rule_that_counts_most(self, tmp_path, css, fill):
        """Each sheet leaves the square in its pinned colour."""
        assert fill_under(tmp_path, css) == fill

    def test_a_style_attribute_is_over_every_rule(self, tmp_path):
        """`style` is nearer than an id's rule, and an attribute is farther than any."""
        shape = f'<path id="one" fill="gray" style="fill:lime" {SQUARE}/>'
        assert fill_under(tmp_path, "#one{fill:red}", shape) == "#00ff00"

    @pytest.mark.parametrize(
        "around",
        [
            "<style>{}</style>",
            "<defs><style>{}</style></defs>",
            "<g display='none'><style>{}</style></g>",
        ],
        ids=["first", "in defs", "hidden"],
    )
    def test_a_sheet_reaches_the_drawing_from_anywhere(self, tmp_path, around):
        """Where the `style` element stands makes no difference, even last in the file."""
        assert fill_under(tmp_path, ".spot{fill:red}", around=around) == "#ff0000"
        (found,) = read_body(tmp_path, SHAPE + around.format(".spot{fill:red}"))
        assert found.fill == "#ff0000"

    def test_a_later_sheet_is_after_an_earlier_one(self, tmp_path):
        """Two `style` elements are read as one, the first first."""
        (found,) = read_body(
            tmp_path, f"<style>.spot{{fill:red}}</style>{SHAPE}<style>.dark{{fill:blue}}</style>"
        )
        assert found.fill == "#0000ff"

    def test_what_a_rule_sets_on_a_group_is_inherited(self, tmp_path):
        """A stroke given to the wing's class is the spot's."""
        (found,) = read_body(tmp_path, f"<style>.wing{{stroke:red;stroke-width:3}}</style>{SHAPE}")
        assert (found.stroke, found.stroke_width) == ("#ff0000", 3)


class TestRefused:
    """What would need more than an element's own tag, class and id, or is not CSS at all."""

    @pytest.mark.parametrize(
        ("css", "found"),
        [
            ("g path{fill:red}", "the selector 'g path' is not read: "),
            ("g&gt;path{fill:red}", "the selector 'g>path' is not read: "),
            ("path:hover{fill:red}", "the selector 'path:hover' is not read: "),
            ("path[id]{fill:red}", "the selector 'path[id]' is not read: "),
            (".1st{fill:red}", "the selector '.1st' is not read: "),
            (".a,{fill:red}", "the selector '' is not read: "),
            ("{fill:red}", "the selector '' is not read: "),
            ("@import url(a.css);", "an @ rule in a <style> is not read"),
            ("@media print{path{fill:red}}", "an @ rule in a <style> is not read"),
            (".a{.b{fill:red}}", "'.a{.b{fill:red' in a <style> is not a rule"),
            (".a{fill:red}}", "'' in a <style> is not a rule"),
            (".a{fill:red", "'.a{fill:red' in a <style> is not a rule"),
            (".a{fill}", "'fill' is not a style declaration"),
            (".a{fill:red !important}", "!important is not read: 'fill:red !important'"),
            (".a{r:5}", "r is not read from a style; give it as an attribute"),
            (".a{f\\69ll:red}", "a style with a comment or an escape is not read"),
            ("/* .a{fill:red}", "a comment in a <style> has no end"),
        ],
    )
    def test_a_sheet_that_is_not_plain_rules(self, tmp_path, css, found):
        """The message gives the line of the `style` element and what is wrong."""
        with pytest.raises(ValueError) as caught:
            read_body(tmp_path, f"\n<style>{css}</style>\n{SHAPE}")
        assert f"drawing.svg, line 2: {found}" in str(caught.value)

    @pytest.mark.parametrize(
        ("attributes", "found"),
        [
            ('type="text/x-sass"', "a <style> of type 'text/x-sass' is not read"),
            ('media="print"', "a <style> for media 'print' is not read"),
        ],
    )
    def test_a_sheet_that_is_not_for_every_reader(self, tmp_path, attributes, found):
        """A sheet in another language, or for paper alone, is refused."""
        with pytest.raises(ValueError, match=found):
            read_body(tmp_path, f"<style {attributes}>path{{fill:red}}</style>")
        ordinary = '<style type="text/css" media="all">path{fill:red}</style>'
        assert read_body(tmp_path, ordinary + SHAPE)[0].fill == "#ff0000"

    def test_the_rules_of_a_file_are_limited(self, tmp_path):
        """Ten thousand are read, over two sheets, and one more is refused."""
        half = ",".join(["path"] * 5000) + "{fill:red}"
        sheets = f"<style>{half}</style><style>{half}</style>"
        assert read_body(tmp_path, sheets + SHAPE)[0].fill == "#ff0000"
        with pytest.raises(ValueError, match="more than 10000 style rules"):
            read_body(tmp_path, sheets + "<style>path{}</style>")
