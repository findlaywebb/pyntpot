"""An SVG file's bytes as a tree of elements, each with the line of the file it stands on.

Key names: `parsed`, from bytes to a `Tree`; `Element`, one of its elements.

The file is untrusted. The parser is the standard library's expat, driven directly so that a
document type can be refused before it declares anything: an internal subset, the only place
an entity can be declared, is refused, and an external one is never opened. Nothing is
fetched and no other file is read.

It knows nothing of what an element means: `SvgReader` walks the tree.

Invariants: what is not XML, or could mean more than it shows, raises `ValueError`, its message
starting with the line; nesting of any depth is read without Python's own stack.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from xml.parsers import expat

SVG = "http://www.w3.org/2000/svg"
"""The namespace of every element that is drawn."""

#: A reference to an entity XML does not define itself.
_ENTITY = re.compile(rb"&(?!#|(?:amp|lt|gt|quot|apos);)")


@dataclass(eq=False, repr=False)
class Element:
    """One element as the file has it.

    Attributes:
        space: Its namespace, empty when it has none.
        name: Its name in that namespace.
        attributes: Its attributes by name; one in a namespace is `namespace}name`.
        line: The line its tag starts on.
        children: The elements inside it, in order.
        text: What is written in it, kept for a `style` element only.
    """

    space: str
    name: str
    attributes: Mapping[str, str]
    line: int
    children: list["Element"] = field(default_factory=list)
    text: str = ""


@dataclass(frozen=True, eq=False, repr=False)
class Tree:
    """A whole file.

    Attributes:
        root: Its outermost element.
        named: Each element that has an `id`, by it; the first, where two have the same.
        styles: Its `style` elements, in order, wherever they stand.
    """

    root: Element
    named: dict[str, Element]
    styles: list[Element]


def parsed(data: bytes) -> Tree:
    """Read a whole file.

    Args:
        data: The file's bytes.

    Returns:
        Its elements.

    Raises:
        ValueError: When the file is not XML, declares anything in its document type, names a
            stylesheet outside itself, or refers to an entity it does not define.
    """
    builder = _Builder()
    try:
        return builder.read(data)
    except ValueError as exc:
        raise ValueError(f"line {builder.line}: {exc}") from exc


class _Builder:
    """The XML parser's handlers and the stack of open elements."""

    def __init__(self) -> None:
        """Nothing read yet."""
        self._open: list[Element] = []
        self._roots: list[Element] = []
        self._named: dict[str, Element] = {}
        self._styles: list[Element] = []
        self._written: list[str] = []
        self._has_doctype = False
        self._in_comments = 0
        self._parser = expat.ParserCreate(namespace_separator="}")
        self._parser.StartDoctypeDeclHandler = self._doctype
        self._parser.ProcessingInstructionHandler = self._instruction
        self._parser.CommentHandler = self._comment
        self._parser.StartElementHandler = self._start
        self._parser.EndElementHandler = self._end
        self._parser.CharacterDataHandler = self._write

    @property
    def line(self) -> int:
        """The line of the file the parser has reached."""
        return self._parser.CurrentLineNumber

    def read(self, data: bytes) -> Tree:
        """The whole of a file."""
        try:
            self._parser.Parse(data, True)  # noqa: FBT003 - expat takes the flag by position
        except (expat.ExpatError, LookupError) as exc:
            raise ValueError(f"not XML that can be read: {exc}") from exc
        # Under a document type expat drops an undefined entity from an attribute and says
        # nothing. Without its zero bytes, UTF-16 shows a reference as the others do. In a comment
        # there are none, whatever it looks like.
        found = len(_ENTITY.findall(data.replace(b"\0", b""))) if self._has_doctype else 0
        if found > self._in_comments:
            raise ValueError("a reference to an entity the file does not define")
        return Tree(self._roots[0], self._named, self._styles)

    def _doctype(self, _name: str, _system: str | None, _public: str | None, subset: int) -> None:
        """Refuse a document type that declares anything."""
        if subset:
            raise ValueError("a document type with declarations of its own is not read")
        self._has_doctype = True

    def _comment(self, text: str) -> None:
        """Count what looks like a reference and is not one."""
        self._in_comments += len(_ENTITY.findall(text.encode()))

    def _instruction(self, target: str, _data: str) -> None:
        """Refuse a stylesheet named outside the drawing."""
        if target == "xml-stylesheet":
            raise ValueError("a stylesheet outside the file is not read; put it in a <style>")

    def _start(self, tag: str, given: dict[str, str]) -> None:
        """Open an element inside the innermost one."""
        space, _, name = tag.rpartition("}")
        element = Element(space, name, given, self.line)
        (self._open[-1].children if self._open else self._roots).append(element)
        self._open.append(element)
        if "id" in given:
            self._named.setdefault(given["id"], element)
        if (space, name) == (SVG, "style"):
            self._styles.append(element)

    def _end(self, _tag: str) -> None:
        """Close the innermost element."""
        element = self._open.pop()
        if element in self._styles[-1:]:
            element.text = "".join(self._written)
            self._written.clear()

    def _write(self, text: str) -> None:
        """Keep what is written in a `style` element."""
        if self._open[-1] in self._styles[-1:]:
            self._written.append(text)
