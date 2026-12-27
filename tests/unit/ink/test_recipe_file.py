"""A recipe read from a TOML file: the same as Python's, and nothing in it passed over."""

import dataclasses
from pathlib import Path

import numpy as np
import pytest

from pyntpot.ink import (
    Handling,
    Looseness,
    Recipe,
    Variation,
    paint_by_recipe,
    read_recipe,
)
from pyntpot.ink.recipe_file import _HANDLING, _RECIPE

from support.recipes import GREEN, RED, H, W, box, line

TEXT = """
warp_px = 3
warp_cell_px = 90.0
share_edges = true

[part."*"]
width = 0.8
loose_line = { sway_px = 1.5, tremor_px = 0.4, again = 0.5 }
loose_colour = { sway_px = 2 }

[part.".petal"]
pigment = { quinacridone_rose = [0.9, 0.2], raw_sienna = 0.3 }
body = [0.8, 0.4]
toward_deg = 90
vary = { turn_deg = 9.0, scale = 0.1 }

[part."#stem"]
ink = "sap_green"
brush = "ruling"
"""
RECIPE = Recipe(
    parts={
        "*": Handling(
            width=0.8,
            loose_line=Looseness(sway_px=1.5, tremor_px=0.4, again=0.5),
            loose_colour=Looseness(sway_px=2),
        ),
        ".petal": Handling(
            pigment={"quinacridone_rose": (0.9, 0.2), "raw_sienna": 0.3},
            body=(0.8, 0.4),
            toward_deg=90,
            vary=Variation(turn_deg=9.0, scale=0.1),
        ),
        "#stem": Handling(ink="sap_green", brush="ruling"),
    },
    warp_px=3,
    warp_cell_px=90.0,
    share_edges=True,
)


def read(directory: Path, text: str) -> Recipe:
    """A recipe from a file that says this."""
    path = directory / "paint.toml"
    path.write_text(text, encoding="utf-8")
    return read_recipe(path)


def test_it_paints_what_the_same_recipe_in_python_paints(tmp_path: Path) -> None:
    """Every kind of value there is, and the same bytes."""
    stem = dataclasses.replace(line(55.0, 4.0), name="stem")
    shapes = [
        stem,
        box(40, 30, 100, 80, fill=GREEN, stroke=RED, stroke_width=2, classes=("petal",)),
    ]
    pictures = [
        paint_by_recipe(shapes, recipe, w=W, h=H, seed=2)
        for recipe in (read(tmp_path, TEXT), RECIPE, Recipe())
    ]
    assert np.array_equal(pictures[0], pictures[1])
    assert not np.array_equal(pictures[0], pictures[2])


def test_the_parts_apply_in_the_order_they_are_written(tmp_path: Path) -> None:
    """A later one wins, so the order in the file is the order in the recipe."""
    recipe = read(tmp_path, '[part.".z"]\nwidth = 1\n[part."*"]\nwidth = 2\n[part.".a"]\nwidth = 3')
    assert list(recipe.parts) == [".z", "*", ".a"]


def test_a_file_can_say_all_that_a_recipe_can() -> None:
    """Every field of `Recipe` and `Handling` has a key of its name, a new one too."""
    assert set(_HANDLING) == {field.name for field in dataclasses.fields(Handling)}
    assert set(_RECIPE) - {"part"} == {field.name for field in dataclasses.fields(Recipe)} - {
        "parts"
    }


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("warp_px = ", "not a TOML file"),
        ("a = " + "[" * 5000 + "]" * 5000, "nested too deeply"),
        ("[parts]", "there is no 'parts'; did you mean part?"),
        ("warp_px = true", "warp_px: it is a number, got True"),
        ("share_edges = 1", "share_edges: it is true or false, got 1"),
        ("part = 4", "part: it is a table, got 4"),
        ('[part.".leaf"]\nwidht = 2', "\".leaf\": there is no 'widht'; did you mean width?"),
        ('[part.".leaf"]\nink = 2', '".leaf": ink: it is a name in quotation marks, got 2'),
        ('[part.".leaf"]\nink = "blu"', '".leaf": no pigment'),
        ('[part.".leaf"]\nbody = [1, 2, 3]', "body: it is two numbers in brackets"),
        ('[part.".leaf"]\nbody = 4', '".leaf": body is a strength of 0 to 1'),
        ('[part.".leaf"]\nspacing_px = 4', "spacing_px: it is two numbers in brackets, got 4"),
        ('[part.".leaf"]\npigment = {indigo = "x"}', "pigment: it is a number, got 'x'"),
        ('[part.".leaf"]\nvary = {turn = 4}', "vary: there is no 'turn'; did you mean turn_deg?"),
        ('[part.".leaf"]\nloose_line = {sway_px = -4}', "loose_line: sway_px is a number of 0"),
        ("[part.leaf]", "leaf"),
    ],
    ids=[
        "not toml",
        "deep",
        "top key",
        "a truth for a number",
        "a number for a truth",
        "no table",
        "part key",
        "a number for a name",
        "no such pigment",
        "three",
        "too strong",
        "one for two",
        "a mix",
        "a record's key",
        "a record's value",
        "no selector",
    ],
)
def test_what_is_wrong_is_named(tmp_path: Path, text: str, said: str) -> None:
    """The file, the part and the fault are in the message."""
    with pytest.raises(ValueError) as caught:
        read(tmp_path, text)
    assert "paint.toml: " in str(caught.value)
    assert said in str(caught.value)


def test_a_missing_file_is_missing(tmp_path: Path) -> None:
    """It is the operating system's own error."""
    with pytest.raises(FileNotFoundError):
        read_recipe(tmp_path / "paint.toml")
