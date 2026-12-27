"""What the SVG reader refuses: anything it would misdraw, and anything hostile."""

import pytest

from pyntpot.ink import read_svg

from support.svg import ROOT, drawing, read_body, read_text

LINE = 'd="M 0 0 h 10"'
NAMESPACE = 'xmlns="http://www.w3.org/2000/svg"'
PUBLIC = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://127.0.0.1:9/svg11.dtd">'


def refusal(tmp_path, text):
    """The message a file is refused with, without the file's path."""
    with pytest.raises(ValueError) as caught:
        read_text(tmp_path, text)
    return str(caught.value).removeprefix(f"{tmp_path / 'drawing.svg'}, ")


class TestUnsupported:
    """A feature that would be misdrawn is an error that names it."""

    @pytest.mark.parametrize(
        ("body", "found"),
        [
            ("<text>Tarn</text>", "<text> inside <svg> is not supported"),
            ("<g><use href='#a'/></g>", "<use> refers to '#a', which is not in the file"),
            (
                "<use xlink:href='b.svg#a' xmlns:xlink='http://www.w3.org/1999/xlink'/>",
                "<use> refers to 'b.svg#a', which is not in the file",
            ),
            (
                "<filter id='a'/><use href='#a'/>",
                "<use> of a <filter> is not supported",
            ),
            (
                "<symbol id='a' viewBox='0 0 1 1' preserveAspectRatio='none'/><use href='#a'/>",
                "preserveAspectRatio on a <symbol> is not supported",
            ),
            (
                "<symbol id='a' viewBox='0 0 1 1'/><use href='#a' width='-1'/>",
                "a <symbol> is used -1 by 100",
            ),
            ("<image href='a.png'/>", "<image> inside <svg> is not supported"),
            ("<svg/>", "<svg> inside <svg> is not supported"),
            (f"<path {LINE}><animate/></path>", "<animate> inside <path> is not supported"),
            (f"<path {LINE}><path {LINE}/></path>", "<path> inside <path> is not supported"),
            ("<g systemLanguage='cy'/>", "systemLanguage is not supported"),
            ("<g transform-origin='5 5'/>", "transform-origin is not supported: '5 5'"),
            ("<g clip-path='url(#a)'/>", "clip-path is not supported: 'url(#a)'"),
            ("<g style='mask:url(#a)'/>", "mask is not supported: 'url(#a)'"),
            ("<g opacity='half'/>", "'half' is not a number"),
            ("<g opacity='1 1'/>", "opacity is not a number: '1 1'"),
            (
                "<g style='transform:scale(2)'/>",
                "transform is not read from a style; give it as an attribute",
            ),
            (
                f"<path {LINE} style='fill:url(http://127.0.0.1:9/a)'/>",
                "fill is not a colour or a gradient in the file: 'url(http://127.0.0.1:9/a)'",
            ),
            ("<g style='fill'/>", "'fill' is not a style declaration"),
            ("<g style='/*fill:red*/'/>", "a style with a comment or an escape is not read"),
            ("<g style='f\\69ll:red'/>", "a style with a comment or an escape is not read"),
            (f"<path {LINE} fill='url(#a)'/>", "fill refers to #a, which is not in the file"),
            (
                f"<pattern id='a'/><path {LINE} fill='url(#a)'/>",
                "a fill of <pattern> is not supported",
            ),
            (
                f"<path {LINE} stroke='url(#a)'/>",
                "a gradient on a stroke is not supported: 'url(#a)'",
            ),
            ("<g style='fill:red!important'/>", "!important is not read: 'fill:red!important'"),
            (f"<path {LINE} fill='bluish'/>", "fill is not a colour this reads: 'bluish'"),
            (f"<path {LINE} fill-opacity='x'/>", "'x' is not a number"),
            (
                f"<path {LINE} stroke='red' stroke-dasharray='4 -1'/>",
                "stroke-dasharray holds a negative length: '4 -1'",
            ),
            (
                f"<path {LINE} stroke='red' stroke-dasharray='4%'/>",
                "'4%' is not a length in plain numbers or px",
            ),
            (
                f"<path {LINE} stroke='red' stroke-linecap='flat'/>",
                "stroke-linecap is not a value SVG has: 'flat'",
            ),
            (
                f"<path {LINE} stroke='red' stroke-dasharray='4' pathLength='9'/>",
                "pathLength on a dashed line is not supported",
            ),
            (f"<path {LINE} stroke-width='-1'/>", "stroke-width is negative: -1"),
            (f"<path {LINE} stroke-width='1mm'/>", "'1mm' is not a length in plain numbers or px"),
            (f"<path {LINE} fill-rule='odd'/>", "fill-rule is not a value SVG has: 'odd'"),
            (f"<path {LINE} visibility='no'/>", "visibility is not a value SVG has: 'no'"),
            ("<path d='M 0 0 L 5 x 5'/>", "path command L: 'x 5' is not a number"),
            ("<circle r='-2'/>", "r is negative: -2"),
            ("<rect width='5' height='5' rx='-1'/>", "rx is negative: -1"),
            ("<polygon points='1 2 3'/>", "points holds 3 numbers, not pairs"),
        ],
    )
    def test_inside_the_drawing(self, tmp_path, body, found):
        """Each unsupported or malformed part is refused with its own message."""
        assert refusal(tmp_path, drawing(body)) == f"line 1: {found}"

    def test_a_linked_stylesheet_is_refused(self, tmp_path):
        """A stylesheet named before the drawing would change its colours."""
        text = drawing("", before='<?xml-stylesheet href="a.css"?>')
        found = "a stylesheet outside the file is not read; put it in a <style>"
        assert refusal(tmp_path, text) == f"line 1: {found}"

    def test_another_instruction_is_ignored(self, tmp_path):
        """Any other processing instruction changes nothing."""
        assert read_text(tmp_path, drawing("", before="<?editor zoom='2'?>")) == []

    @pytest.mark.parametrize(
        ("root", "found"),
        [
            ('viewBox="0 0 9 9"', "the file's root is <svg>, not an <svg> in the SVG namespace"),
            (NAMESPACE, "the drawing has no viewBox, and no width and height to use for one"),
            (
                f'{NAMESPACE} width="9"',
                "the drawing has no viewBox, and no width and height to use for one",
            ),
            (f'{NAMESPACE} width="9" height="9mm"', "'9mm' is not a length in plain numbers or px"),
            (f'{NAMESPACE} viewBox="0 0 9"', "viewBox takes 4 numbers, not 3"),
            (f'{NAMESPACE} viewBox="0 0 0 9"', "the drawing's box is 0 by 9, which holds nothing"),
            (f'{NAMESPACE} viewBox="0 0 9 0"', "the drawing's box is 9 by 0, which holds nothing"),
            (
                f'{NAMESPACE} viewBox="0 0 -9 9"',
                "the drawing's box is -9 by 9, which holds nothing",
            ),
            (f'{ROOT} transform="scale(2)"', "a transform on the <svg> element is not supported"),
            (f'{ROOT} filter="url(#a)"', "filter is not supported: 'url(#a)'"),
        ],
    )
    def test_the_root(self, tmp_path, root, found):
        """A root without a usable box, or with an effect on the whole drawing, is refused."""
        assert refusal(tmp_path, drawing("", root)) == f"line 1: {found}"

    def test_a_root_that_is_not_svg(self, tmp_path):
        """Another kind of document in the SVG namespace is not a drawing."""
        found = "the file's root is <g>, not an <svg> in the SVG namespace"
        assert refusal(tmp_path, f"<g {NAMESPACE}/>") == f"line 1: {found}"

    def test_the_message_names_the_file_and_the_line(self, tmp_path):
        """The error starts with the path and the line the bad element is on."""
        path = tmp_path / "wall.svg"
        path.write_text(drawing("\n<g>\n<text/></g>"))
        with pytest.raises(ValueError) as caught:
            read_svg(path, w=9, h=9)
        assert str(caught.value) == f"{path}, line 3: <text> inside <g> is not supported"


class TestUntrusted:
    """A hostile file is refused, and nothing outside it is opened."""

    BOMB = (
        '<!DOCTYPE svg [<!ENTITY a "M 0 0 h 9 ">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;"><!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;">]>'
    )

    @pytest.mark.parametrize(
        ("doctype", "body"),
        [
            (BOMB, '<path d="&c;"/>'),
            ('<!DOCTYPE svg [<!ENTITY a SYSTEM "secret.txt">]>', "<title>&a;</title>"),
            ('<!DOCTYPE svg [<!ENTITY % a SYSTEM "secret.txt"> %a;]>', ""),
            ('<!DOCTYPE svg [<!ATTLIST path fill CDATA "red">]>', ""),
            ("<!DOCTYPE svg []>", ""),
        ],
        ids=["expansion", "external", "parameter", "default attribute", "empty subset"],
    )
    def test_a_document_type_that_declares_is_refused(self, tmp_path, doctype, body):
        """No declaration is read, so no entity is expanded or opened."""
        (tmp_path / "secret.txt").write_text("secret")
        message = refusal(tmp_path, drawing(body, before=doctype))
        assert message == "line 1: a document type with declarations of its own is not read"

    def test_a_public_document_type_is_not_fetched(self, tmp_path):
        """The document type older editors write is accepted; its address, which nothing answers, is not tried."""
        assert len(read_text(tmp_path, drawing(f"<path {LINE}/>", before=PUBLIC))) == 1

    @pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
    @pytest.mark.parametrize("before", [PUBLIC, ""], ids=["document type", "none"])
    def test_an_undefined_entity_is_refused(self, tmp_path, before, encoding):
        """A reference to nothing is an error, never dropped from the path data."""
        text = drawing('<path d="M 0 0 h 1&x;0"/>', before=before).encode(encoding)
        found = {
            PUBLIC: "line 1: a reference to an entity the file does not define",
            "": "line 1: not XML that can be read: undefined entity",
        }
        assert refusal(tmp_path, text).startswith(found[before])

    @pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
    @pytest.mark.parametrize("before", [PUBLIC, ""], ids=["document type", "none"])
    def test_xmls_own_references_are_read(self, tmp_path, before, encoding):
        """The five entities XML defines, and numbered characters, are not declarations."""
        body = f"<title>&amp;&lt;&gt;&quot;&apos;</title><path id='&#65;&#x42;' {LINE}/>"
        text = drawing(body, before=before).encode(encoding)
        assert read_text(tmp_path, text)[0].name == "AB"

    @pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
    @pytest.mark.parametrize("before", [PUBLIC, ""], ids=["document type", "none"])
    def test_an_ampersand_in_a_comment_is_only_text(self, tmp_path, before, encoding):
        """However many there are, and one that is not in a comment is refused beside them."""
        body = f"<!-- wall &gate; R&D & --><!-- &amp; &b --><path {LINE}/>"
        assert len(read_text(tmp_path, drawing(body, before=before).encode(encoding))) == 1
        text = drawing(body + '<path d="M 0 0 h 1&x;0"/>', before=before).encode(encoding)
        assert "entity" in refusal(tmp_path, text)

    @pytest.mark.parametrize(
        "data",
        [
            b"",
            b"\x1f\x8b\x08\x00",
            b"<svg",
            b"plain text",
            b'<?xml version="1.0" encoding="no-such"?><svg/>',
            b'<?xml version="1.0" encoding="shift_jis"?><svg/>',
        ],
        ids=["empty", "compressed", "cut short", "text", "unknown encoding", "multi-byte encoding"],
    )
    def test_what_is_not_xml_is_refused(self, tmp_path, data):
        """Bytes that are not an XML file end in the reader's own error."""
        assert refusal(tmp_path, data).startswith("line 1: ")

    def test_deep_nesting_is_read(self, tmp_path):
        """Groups nested far past Python's own recursion limit still read."""
        deep = 50_000
        body = "<g>" * deep + f"<path {LINE}/>" + "</g>" * deep
        assert len(read_body(tmp_path, body)) == 1

    @pytest.mark.parametrize(
        ("body", "found"),
        [
            (
                '<path d="M 0 0 C 0 1e15 1e15 0 0 0"/>',
                "a curve needs more than 1000000 points at this tolerance",
            ),
            (
                '<path d="M 0 0 l 1e308 0 l 1e308 0"/>',
                "an outline has a point too far away to hold",
            ),
            (
                '<path transform="scale(1e10)" d="M 0 0 h 1e300"/>',
                "an outline has a point too far away to hold",
            ),
            (
                '<path transform="scale(1e10)" d="M 0 0 v -1e300"/>',
                "an outline has a point too far away to hold",
            ),
            (
                '<g transform="scale(1e200)"><path transform="scale(1e200)" d="M0 0h1"/></g>',
                "the transforms here scale the drawing past what a number holds",
            ),
            (
                '<path transform="matrix(1e308 0 1e308 0.1 0 0)" d="M 0 0 h 0.1"/>',
                "the transforms here scale the drawing past what a number holds",
            ),
        ],
        ids=["curve", "point", "across", "up", "transform", "stretch"],
    )
    def test_numbers_past_measure_are_refused(self, tmp_path, body, found):
        """A curve, a point or a transform too large to hold is an error."""
        assert refusal(tmp_path, drawing(body)) == f"line 1: {found}"

    def test_the_points_of_one_outline_are_limited(self, tmp_path):
        """Many curves that are each allowed are refused together."""
        d = "M 0 0" + "C 0 2e10 2e10 0 0 0" * 2
        found = "an outline needs more than 1000000 points at this tolerance"
        assert refusal(tmp_path, drawing(f'<path d="{d}"/>')) == f"line 1: {found}"

    def test_the_points_of_a_drawing_are_limited(self, tmp_path):
        """Many outlines that are each allowed are refused together."""
        body = '<path d="M 0 0 C 0 2e10 2e10 0 0 0"/>' * 2
        found = "the drawing needs more than 1000000 points at this tolerance"
        assert refusal(tmp_path, drawing(body)) == f"line 1: {found}"
