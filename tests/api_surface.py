"""Extract the public API of the importable ``mcpq`` package as JSON-serialisable data.

usage (with the old mcpq importable):
    python -m tests.api_surface > tests/snapshots/api_v2.0.2.json
"""

from __future__ import annotations

import importlib
import inspect
import json
import pkgutil
import re
import sys
from typing import Any


def _repr(value: Any) -> str:
    """repr without memory addresses (sentinel objects), so the result is reproducible."""
    return re.sub(r" at 0x[0-9a-f]+", "", repr(value))


def _signature(obj: Any) -> list[list[str]] | None:
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return None
    return [
        [p.name, p.kind.name, "" if p.default is inspect.Parameter.empty else _repr(p.default)]
        for p in sig.parameters.values()
    ]


def _member(obj: Any) -> dict[str, Any]:
    if isinstance(obj, property):
        return {"kind": "property", "settable": obj.fset is not None}
    if inspect.isclass(obj):
        return {"kind": "class"}
    if callable(obj):
        return {"kind": "callable", "signature": _signature(obj)}
    # type names of typing constructs differ between Python versions (Union vs UnionType)
    plain = type(obj) in (bool, int, float, str, bytes, tuple, list, dict, type(None))
    return {"kind": "value", "type": type(obj).__name__ if plain else "other"}


def _class_members(cls: type) -> dict[str, Any]:
    members: dict[str, Any] = {}
    for klass in reversed(cls.__mro__[:-1]):  # without object, subclasses override
        if not klass.__module__.startswith("mcpq"):
            continue  # builtins/stdlib (str, UserList, ...) differ between Python versions
        for name, value in vars(klass).items():
            if name.startswith("_") and name != "__init__":
                continue
            if isinstance(value, (staticmethod, classmethod)):
                value = value.__func__
            members[name] = _member(value)
    return members


def _instance_members(obj: Any, cls: type) -> dict[str, Any]:
    """Public attributes that only exist on instances (e.g. set in ``__init__``)."""
    return {
        name: _member(getattr(obj, name))
        for name in vars(obj)
        if not name.startswith("_") and not hasattr(cls, name)
    }


def public_modules() -> list[str]:
    import mcpq

    names = ["mcpq"]
    for info in pkgutil.walk_packages(mcpq.__path__, "mcpq."):
        if not any(part.startswith("_") for part in info.name.split(".")):
            names.append(info.name)
    return sorted(names)


def extract() -> dict[str, Any]:
    from mcpq import Minecraft

    api: dict[str, Any] = {}
    for module_name in public_modules():
        module = importlib.import_module(module_name)
        exported = getattr(module, "__all__", None)
        names = (
            exported
            if exported is not None
            else [n for n in vars(module) if not n.startswith("_")]
        )
        entries: dict[str, Any] = {}
        for name in sorted(names):
            obj = getattr(module, name)
            if inspect.ismodule(obj):
                entries[name] = {"kind": "module"}
                continue
            # skip names merely imported from elsewhere (typing helpers, stdlib)
            home = getattr(obj, "__module__", None) or module_name
            imported = inspect.isclass(obj) or inspect.isfunction(obj) or inspect.isbuiltin(obj)
            imported = imported or type(obj).__module__ in (
                "typing",
                "typing_extensions",
                "__future__",
            )
            if exported is None and imported and not home.startswith("mcpq"):
                continue
            entry = _member(obj)
            if inspect.isclass(obj):
                entry["members"] = _class_members(obj)
            entries[name] = entry
        api[module_name] = {"all": exported is not None, "names": entries}
    # attributes only set on instances (deprecated aliases in Minecraft.__init__)
    mc = Minecraft("localhost", 1)
    api["mcpq"]["names"]["Minecraft"]["instance_members"] = _instance_members(mc, Minecraft)
    mc._cleanup()
    return api


if __name__ == "__main__":
    json.dump(extract(), sys.stdout, indent=1, sort_keys=True, ensure_ascii=False)
    sys.stdout.write("\n")
