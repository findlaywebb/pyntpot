"""Finding the parts of a drawing by what they are called.

Key names: `select`, the things of a drawing that a selector picks, each as its own list of shapes;
`Selector`, what it is picked by; `matches`, whether one shape is.

A selector is `".leaf"` for a class, `"#stem"` for an id, `"*"` for every shape, or several of these
with commas between them; or a function that says yes or no to a shape. There are no
descendants, no pseudo-classes and no element names: a `Shape` does not know what element it was.

Invariants: a shape is in one thing at most; the things, and the shapes in them, keep the order of the
drawing.
"""

from collections.abc import Callable, Sequence

from pyntpot.ink.shapes import Group, Shape

Selector = str | Callable[[Shape], bool]
"""What picks shapes: `".class"`, `"#id"`, `"*"`, several with commas, or a test of a shape."""

_FEWEST = 2


def select(shapes: Sequence[Shape], selector: Selector) -> list[list[Shape]]:
    """The things of a drawing that a selector picks, each as the shapes that make it up.

    Where the class or id belongs to a group, the whole group is one thing, so that `vary` can turn a
    leaf with its veins. Otherwise a thing is one shape.

    Args:
        shapes: The drawing.
        selector: What to pick by. `"*"` picks each shape by itself, whatever groups there are.

    Returns:
        A list for each thing, in the order of the drawing.

    Raises:
        ValueError: When the selector is not one it knows.
    """
    return [[shapes[i] for i in thing] for thing in things_picked(shapes, selector)]


def things_picked(shapes: Sequence[Shape], selector: Selector) -> list[list[int]]:
    """`select`, giving where each shape stands in the drawing."""
    test = None if isinstance(selector, str) else selector
    names = selector_parts(selector) if isinstance(selector, str) else []
    things: dict[Group | int, list[int]] = {}
    for i, shape in enumerate(shapes):
        group = next((one for one in shape.groups if _named(one, names)), None)
        if group is not None:
            things.setdefault(group, []).append(i)
        elif test(shape) if test else "*" in names or _named(shape, names):
            things[i] = [i]
    return list(things.values())


def matches(shape: Shape, selector: Selector) -> bool:
    """Whether a selector picks a shape, by itself or by a group it is in.

    Args:
        shape: The shape.
        selector: What to pick by.

    Returns:
        Whether it is picked.

    Raises:
        ValueError: When the selector is not one it knows.
    """
    if not isinstance(selector, str):
        return selector(shape)
    names = selector_parts(selector)
    return "*" in names or any(_named(one, names) for one in (shape, *shape.groups))


def selector_parts(selector: str) -> list[str]:
    """The parts of a selector that commas divide, each checked.

    Args:
        selector: `".class"`, `"#id"`, `"*"`, or several.

    Returns:
        The parts, bare of spaces.

    Raises:
        ValueError: When one is anything else.
    """
    parts = [part.strip() for part in selector.split(",")]
    for part in parts:
        named = len(part) >= _FEWEST and part[0] in ".#" and not set(part[1:]) & set(" .#>+~:[]*")
        if part != "*" and not named:
            hint = f"; is it '.{part}' or '#{part}'?" if part.isidentifier() else ""
            raise ValueError(f"a selector is '.class', '#id' or '*', got {part!r}{hint}")
    return parts


def _named(one: Shape | Group, names: Sequence[str]) -> bool:
    """Whether a shape or a group has one of these classes or ids."""
    return any(
        name[1:] in one.classes if name[0] == "." else name[0] == "#" and name[1:] == one.name
        for name in names
    )
