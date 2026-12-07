"""The theme files against the schema: every key is a schema path, and each file names its schema."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from pyntpot.maps.theme_schema import theme_schema

from support import REPO_ROOT
from support.theme_files import theme_file_at
from support.theme_schema import SITE_SCHEMA

#: Where theme files live: the packaged themes and the example themes.
THEME_DIRS = (
    REPO_ROOT / "src" / "pyntpot" / "maps" / "themes",
    REPO_ROOT / "examples" / "themes",
)

#: What a theme file's first line starts with, before its schema's path or address.
DIRECTIVE = "# yaml-language-server: $schema="


def _theme_files() -> list[Path]:
    """Every YAML theme file among the packaged themes and the example themes, sorted."""
    return sorted(path for directory in THEME_DIRS for path in directory.glob("*.yaml"))


def _object_branch(node: Mapping[str, Any]) -> Mapping[str, Any]:
    """The `"type": "object"` branch of an `anyOf` node, or `node` itself when it has none."""
    for branch in node.get("anyOf", ()):
        if branch.get("type") == "object":
            return branch
    return node


def keys_outside_the_schema(
    value: object, node: Mapping[str, Any], path: tuple[str, ...] = ()
) -> list[str]:
    """Name every key path of `value` the schema `node` has no property for, or whose enum refuses it."""
    if isinstance(value, Mapping):
        node = _object_branch(node)
        found: list[str] = []
        for key, item in value.items():
            here = (*path, str(key))
            properties = node.get("properties", {})
            entries = node.get("additionalProperties")
            names = node.get("propertyNames", {}).get("enum")
            if key in properties:
                found.extend(keys_outside_the_schema(item, properties[key], here))
            elif isinstance(entries, Mapping) and (names is None or key in names):
                found.extend(keys_outside_the_schema(item, entries, here))
            else:
                found.append(".".join(here))
        return found
    if "enum" in node and value not in node["enum"]:
        return [".".join(path)]
    return []


def test_every_theme_key_is_a_schema_path() -> None:
    """Every key path of every theme file is a schema property path, and every enum value is in its enum."""
    schema = theme_schema()
    for path in _theme_files():
        theme = theme_file_at(path)
        assert theme.problems == (), path.name
        assert keys_outside_the_schema(theme.table, schema) == [], path.name


def test_the_theme_files_name_a_schema() -> None:
    """Every theme file's first line is a schema directive naming a file that exists or the site's schema."""
    for path in _theme_files():
        first = path.read_text(encoding="utf-8").partition("\n")[0]
        assert first.startswith(DIRECTIVE), path.name
        target = first.removeprefix(DIRECTIVE)
        assert target == SITE_SCHEMA or (path.parent / target).is_file(), path.name


class TestTheWalkerFindsAKeyOutsideTheSchema:
    """The theme-file walker reports an unknown key and an enum value the schema refuses."""

    def test_unknown_group_key(self) -> None:
        """A key no group has is reported at its path."""
        table = {"paper": {"paper_hue": "#ffffff"}}
        assert keys_outside_the_schema(table, theme_schema()) == ["paper.paper_hue"]

    def test_unknown_entry_key(self) -> None:
        """A dict field's entry outside its vocabulary is reported at its path."""
        table = {"cover": {"pigments": {"heather": "#7b5c8a"}}}
        assert keys_outside_the_schema(table, theme_schema()) == ["cover.pigments.heather"]

    def test_enum_value(self) -> None:
        """A value outside its field's enum is reported at its path."""
        table = {"route_ink": {"blend": "screen"}}
        assert keys_outside_the_schema(table, theme_schema()) == ["route_ink.blend"]

    def test_known_keys(self) -> None:
        """Known keys, a vocabulary entry and an enum value in its enum report nothing."""
        table = {"extends": "default", "route_ink": {"blend": "multiply"}}
        assert keys_outside_the_schema(table, theme_schema()) == []
