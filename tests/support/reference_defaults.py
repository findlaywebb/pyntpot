"""A griffe extension: a default the reference cannot explain is rendered as its value.

The reference site renders a parameter default as the source writes it. That reads well
for a literal (`budget: int = 100`) and for a public name the reference documents
(`registry: PigmentRegistry = PIGMENT_REGISTRY`), and badly for a name the reference has
no entry for (`endpoints = DEFAULT_ENDPOINTS`) or a factory (`(lambda: {...})()`).
`ReferenceDefaults` rewrites each such default as the `repr` of the value the installed
package really holds, so the source stays the one place a default is written.

Key names:

- `ReferenceDefaults`: the extension. `mkdocs.yml` names this file under the Python
  handler's `extensions`, after griffe's own `dataclasses`, which writes the `__init__` of
  each dataclass this one then reads.
- `is_opaque`: whether a default reaches a name the reference does not document.
- `opaque_defaults`: every such default left in a loaded package, for the gate.

A default is opaque when its expression holds a lambda, or a name defined in the loaded
package that no package `__init__` of it exports. Standard-library and third-party names
(`time.sleep`) are left as written.

It imports the package it documents to read the real values, so that package must be
installed where the site is built. It does not touch annotations, attribute values or
docstrings, and it is loaded by path, so it imports nothing from `support`.
"""

import dataclasses
import importlib
import inspect
from collections.abc import Iterator
from typing import override

import griffe


def _exported(package: griffe.Module) -> frozenset[str]:
    """Return the canonical path of every name a package `__init__` under `package` exports."""
    found: set[str] = set()
    pending = [package]
    while pending:
        module = pending.pop()
        pending.extend(m for m in module.modules.values() if not m.is_alias)
        if not module.is_init_module:
            continue
        for name in module.exports or []:
            member = module.members.get(str(name))
            if member is None:
                continue
            try:
                found.add(member.canonical_path)
            except (griffe.AliasResolutionError, griffe.CyclicAliasError):
                found.add(member.path)
    return frozenset(found)


def is_opaque(default: str | griffe.Expr | None, root: str, exported: frozenset[str]) -> bool:
    """Return whether a default holds a lambda or a name of `root` that is not exported.

    Args:
        default: The default as griffe holds it; a `str` is text already and never opaque.
        root: The documented package's name, such as `pyntpot`.
        exported: The canonical paths the package's `__init__` files export.
    """
    if not isinstance(default, griffe.Expr):
        return False
    if isinstance(default, griffe.ExprLambda):
        return True
    if isinstance(default, griffe.ExprName):
        path = default.canonical_path
        return path.startswith(f"{root}.") and path not in exported
    return any(is_opaque(part, root, exported) for part in default.iterate(flat=False))


def _functions(module: griffe.Module) -> Iterator[griffe.Function]:
    """Yield every function and method defined under a module, aliases skipped."""
    pending: list[griffe.Object] = [module]
    while pending:
        scope = pending.pop()
        for member in scope.members.values():
            if member.is_alias:
                continue
            if isinstance(member, griffe.Function):
                yield member
            elif isinstance(member, griffe.Module | griffe.Class):
                pending.append(member)


def _runtime(obj: griffe.Object) -> object:
    """Return the installed object a griffe object describes."""
    found: object = importlib.import_module(obj.module.path)
    for part in obj.path[len(obj.module.path) + 1 :].split("."):
        found = getattr(found, part)
    return found


def _value(function: griffe.Function, name: str) -> object:
    """Return the value the installed package gives one parameter by default.

    Raises:
        LookupError: When the installed callable has no such default.
    """
    owner = function.parent
    if function.name == "__init__" and isinstance(owner, griffe.Class):
        cls = _runtime(owner)
        fields = dataclasses.fields(cls) if dataclasses.is_dataclass(cls) else ()
        for field in fields:
            if field.name == name and field.default_factory is not dataclasses.MISSING:
                return field.default_factory()
    default = inspect.signature(_runtime(function)).parameters[name].default  # ty: ignore[invalid-argument-type]
    if default is inspect.Parameter.empty:
        raise LookupError(f"{function.path}: {name} has no default where it is installed")
    return default


def opaque_defaults(package: griffe.Module) -> list[str]:
    """Return `path(parameter=default)` for every opaque default under a loaded package, sorted."""
    exported = _exported(package)
    return sorted(
        f"{function.path}({parameter.name}={parameter.default})"
        for function in _functions(package)
        for parameter in function.parameters
        if is_opaque(parameter.default, package.name, exported)
    )


class ReferenceDefaults(griffe.Extension):
    """Rewrite every opaque parameter default of a loaded package as its real value."""

    @override
    def on_package(self, *, pkg: griffe.Module, **kwargs: object) -> None:
        """Rewrite the defaults once the whole package is loaded, so every name resolves.

        Args:
            pkg: The loaded package.
            **kwargs: The rest of griffe's hook arguments; unused.
        """
        del kwargs
        exported = _exported(pkg)
        for function in _functions(pkg):
            for parameter in function.parameters:
                if is_opaque(parameter.default, pkg.name, exported):
                    parameter.default = repr(_value(function, parameter.name))
