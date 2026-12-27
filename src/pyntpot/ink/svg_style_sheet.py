"""The style sheets inside an SVG file: which rules an element comes under, and what they set.

Key name: `StyleSheets`, read from the text of a file's `style` elements.

A selector is a tag, `*`, `.class`, `#id` or some of these run together, and a rule may have several,
parted by commas. The more a selector names the more it counts, ids before classes before tags, and
of two that count alike the later stands. What would need more than the element itself to decide is
refused: descendants and other combinators, pseudo-classes, attribute tests, `@` rules and
`!important`.

It reads no file and follows no `@import`.

Invariants: a rule that is not understood raises `ValueError`; none is left out in silence.
"""

import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from pyntpot.ink.svg_look import declarations

#: The most rules a file may have, each selector of a list counted, and how often they may be tested.
_MOST_RULES, _MOST_TESTS = 10_000, 1_000_000
_NAME = r"(?!\d)[\w-]+"
_SELECTOR = re.compile(rf"(\*|{_NAME})?((?:[.#]{_NAME})*)")
_PART = re.compile(rf"([.#])({_NAME})")
#: How much of a bad selector an error quotes.
_QUOTED = 40


@dataclass(frozen=True)
class _Rule:
    """One selector and what it sets.

    Attributes:
        tag: The tag it asks for, empty for any.
        ids: The ids it asks for. More than one that differ is a rule for nothing.
        classes: The classes it asks for.
        weight: How much it counts: ids, classes and tags named, then its place in the file.
        sets: What it sets, by property.
    """

    tag: str
    ids: frozenset[str]
    classes: frozenset[str]
    weight: tuple[int, int, int, int]
    sets: Mapping[str, str]


class StyleSheets:
    """Every rule of a file."""

    def __init__(self) -> None:
        """No rules yet."""
        self._rules: defaultdict[str, list[_Rule]] = defaultdict(list)
        self._classes: set[str] = set()
        self._count = self._tests = 0
        self._found: dict[tuple[str, str, frozenset[str]], dict[str, str]] = {}

    def add(self, text: str, attributes: Mapping[str, str]) -> None:
        """Read one style sheet after those before it.

        Args:
            text: What is written in the `style` element.
            attributes: The element's attributes.

        Raises:
            ValueError: When it is not CSS, is for some screens and not others, holds anything but
                plain rules, or brings the file's rules to too many.
        """
        if attributes.get("type", "text/css").strip().lower() != "text/css":
            raise ValueError(f"a <style> of type {attributes['type']!r} is not read")
        if attributes.get("media", "all").strip().lower() not in {"", "all"}:
            raise ValueError(f"a <style> for media {attributes['media']!r} is not read")
        text = _without_comments(text)
        if "@" in text:
            raise ValueError("an @ rule in a <style> is not read")
        *blocks, rest = text.split("}")
        if rest.strip():
            raise ValueError(f"{rest.strip()[:_QUOTED]!r} in a <style> is not a rule")
        for block in blocks:
            selectors, brace, body = block.partition("{")
            if not brace or "{" in body:
                raise ValueError(f"{block.strip()[:_QUOTED]!r} in a <style> is not a rule")
            sets = declarations(body)
            for selector in selectors.split(","):
                self._keep(selector.strip(), sets)

    def _keep(self, selector: str, sets: Mapping[str, str]) -> None:
        """Keep a rule under the one thing it asks for that fewest elements have."""
        found = _SELECTOR.fullmatch(selector)
        if not selector or found is None:
            raise ValueError(
                f"the selector {selector[:_QUOTED]!r} is not read: "
                "a rule is for a tag, a .class, an #id or these run together"
            )
        self._count += 1
        if self._count > _MOST_RULES:
            raise ValueError(f"the file has more than {_MOST_RULES} style rules")
        tag = "" if found[1] in {None, "*"} else found[1]
        parts = _PART.findall(found[2])
        ids = [name for mark, name in parts if mark == "#"]
        classes = [name for mark, name in parts if mark == "."]
        weight = (len(ids), len(classes), int(bool(tag)), self._count)
        key = f"#{ids[0]}" if ids else f".{classes[0]}" if classes else tag
        self._rules[key].append(_Rule(tag, frozenset(ids), frozenset(classes), weight, sets))
        self._classes.update(classes)
        self._found.clear()

    def set_on(self, name: str, attributes: Mapping[str, str]) -> dict[str, str]:
        """What the rules set on one element.

        Args:
            name: The element's tag.
            attributes: Its attributes.

        Returns:
            Each property set, by the rule that counts most. It is not to be changed: elements that no
            rule tells apart are given the same one.

        Raises:
            ValueError: When the file's rules have been tested too often.
        """
        if not self._count:
            return {}
        ident = attributes.get("id", "")
        ident = ident if f"#{ident}" in self._rules else ""
        has = self._classes.intersection(attributes.get("class", "").split())
        kind = name, ident, frozenset(has)
        if kind not in self._found:
            self._found[kind] = self._tested(*kind)
        return self._found[kind]

    def _tested(self, name: str, ident: str, has: frozenset[str]) -> dict[str, str]:
        """What the rules set on the elements of one tag, one id and these classes."""
        keys = [name, "", *(f".{one}" for one in has), f"#{ident}"]
        rules = [rule for key in keys for rule in self._rules.get(key, ())]
        self._tests += len(rules)
        if self._tests > _MOST_TESTS:
            raise ValueError(f"the style rules are tested more than {_MOST_TESTS} times")
        out: dict[str, str] = {}
        for rule in sorted(rules, key=lambda one: one.weight):
            if rule.tag in {"", name} and rule.ids <= {ident} and rule.classes <= has:
                out |= rule.sets
        return out


def _without_comments(text: str) -> str:
    """A style sheet with each comment a space."""
    kept, at = [], 0
    while (start := text.find("/*", at)) >= 0:
        end = text.find("*/", start + 2)
        if end < 0:
            raise ValueError("a comment in a <style> has no end")
        kept.append(text[at:start])
        at = end + 2
    return " ".join([*kept, text[at:]])
