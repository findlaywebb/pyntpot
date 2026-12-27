"""What the agent skills in .claude/skills/ name is there: `pyntpot` paths, files, and what their scripts import.

A skill is read in place of the code, so a name that has gone sends an agent the wrong way in silence. Three
claims are checked in every Markdown file and script of every skill: a backticked dotted `pyntpot.…` path
resolves; a backticked path to a file of the repository, or of a skill, is one; and each name a script
imports from `pyntpot` is in the package it names. A bare name, such as `wash`, is not checked, so a skill
gives a name its module path where it first matters. A path with a `<placeholder>` in it is passed over.

It runs no script, and it does not judge what a skill says.
"""

import ast
import importlib
import re
from pathlib import Path

from support import REPO_ROOT
from support.site_pages import prose, resolve_dotted

SKILLS = REPO_ROOT / ".claude" / "skills"
_DOTTED = re.compile(r"`(?P<path>pyntpot(?:\.\w+)+)(?:\([^`]*\))?`")
_FILE = re.compile(r"`(?P<path>[\w.-]+/[\w./-]*\w\.(?:md|py|svg|toml|npz|json))`")
_OWN = ("scripts/", "reference/")


def _pages() -> list[Path]:
    """Return every Markdown file of every skill."""
    return sorted(SKILLS.rglob("*.md"))


def _is_file(named: str, page: Path) -> bool:
    """Whether a path a page names is a file: of its own skill, of another, or of the repository."""
    own = SKILLS / page.relative_to(SKILLS).parts[0]
    roots = [own] if named.startswith(_OWN) else [SKILLS, REPO_ROOT]
    return any((root / named).is_file() for root in roots)


def _missing_imports(code: str) -> list[str]:
    """Return each name that a script's `from pyntpot... import` lines ask for and do not get."""
    missing: list[str] = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "pyntpot":
            module = str(node.module)
            exported = importlib.import_module(module).__all__
            missing.extend(f"{module}.{one.name}" for one in node.names if one.name not in exported)
    return missing


def test_every_dotted_name_in_a_skill_resolves() -> None:
    """Each backticked `pyntpot.…` path in a skill names a module, or something a module has."""
    checked, wrong = 0, []
    for page in _pages():
        for found in _DOTTED.finditer(prose(page.read_text())):
            checked += 1
            try:
                resolve_dotted(found["path"])
            except (LookupError, ImportError) as exc:
                wrong.append(f"{page.relative_to(SKILLS)}: {exc}")
    assert checked, "no skill names a dotted pyntpot path"
    assert not wrong, "\n".join(wrong)


def test_every_file_a_skill_names_is_there() -> None:
    """Each backticked path to a file in a skill is a file of that skill, of another or of the repository."""
    checked, wrong = 0, []
    for page in _pages():
        for found in _FILE.finditer(prose(page.read_text())):
            checked += 1
            if not _is_file(found["path"], page):
                wrong.append(f"{page.relative_to(SKILLS)}: no file {found['path']}")
    assert checked, "no skill names a file"
    assert not wrong, "\n".join(wrong)


def test_every_name_a_skills_script_imports_is_public() -> None:
    """Each name a skill's script imports from `pyntpot` is in the `__all__` of the package it names."""
    scripts = sorted(SKILLS.rglob("*.py"))
    assert scripts, "no skill has a script"
    wrong = [
        f"{script.relative_to(SKILLS)}: {name}"
        for script in scripts
        for name in _missing_imports(script.read_text())
    ]
    assert not wrong, "\n".join(wrong)


def test_a_name_that_is_gone_is_found() -> None:
    """The checks fail for a name `pyntpot.ink` does not have, and for a file that is not there."""
    assert _missing_imports("from pyntpot.ink import wash, no_such_wash") == [
        "pyntpot.ink.no_such_wash"
    ]
    assert not _is_file("scripts/none.py", SKILLS / "tune-the-paint" / "SKILL.md")
