#!/usr/bin/env python3
"""Validate ``viva_catalog/plugins.json`` — the PR gate for the plugin catalog.

The plugin catalog is a sibling to ``modules.json``: it lists workbench
**plugins** (code extensions enabled via ``plugins: [<name>]`` in
``workspace.yaml``), which install and enable differently from modules.

Checks that keep the catalog sane without being heavy-handed:
  - the file is a JSON list of objects
  - every entry has non-empty string ``name``, ``display_name``,
    ``description``, ``repo``, ``package``, ``entry_point`` and ``status``
  - ``name`` values are unique
  - ``repo`` is a GitHub URL
  - ``entry_point`` is ``module.path:ClassName``
  - ``status`` is one of active / experimental / deprecated
  - optional list fields (``adds``, ``requires``, ``tags``) are lists;
    optional ``pip`` is a string

Exits non-zero (printing every problem) so a bad PR fails CI. Pure stdlib.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PLUGINS = Path(__file__).resolve().parent.parent / "viva_catalog" / "plugins.json"
_GH = re.compile(r"^(https://github\.com/|git@github\.com:)[\w.-]+/[\w.-]+", re.I)
_ENTRY = re.compile(r"^[\w.]+:[\w.]+$")
_REQUIRED_STR = ("name", "display_name", "description", "repo", "package", "entry_point", "status")
_STATUSES = {"active", "experimental", "deprecated"}


def validate(path: Path = PLUGINS) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return [f"{path.name}: not valid JSON — {e}"]

    plugins = data.get("plugins") if isinstance(data, dict) else data
    if not isinstance(plugins, list):
        return [f"{path.name}: expected a JSON list of plugin objects"]

    seen: dict[str, int] = {}
    for i, p in enumerate(plugins):
        where = f"entry[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{where}: must be an object")
            continue
        name = p.get("name")
        where = f"{where} ({name!r})"
        for k in _REQUIRED_STR:
            v = p.get(k)
            if not (isinstance(v, str) and v.strip()):
                errors.append(f"{where}: missing/empty '{k}'")
        if isinstance(name, str) and name.strip():
            if name in seen:
                errors.append(f"{where}: duplicate 'name' (also entry[{seen[name]}])")
            seen[name] = i
        repo = p.get("repo") or ""
        if isinstance(repo, str) and repo and not _GH.match(repo):
            errors.append(f"{where}: 'repo' must be a GitHub URL (got {repo!r})")
        entry = p.get("entry_point") or ""
        if isinstance(entry, str) and entry and not _ENTRY.match(entry):
            errors.append(f"{where}: 'entry_point' must be 'module.path:ClassName' (got {entry!r})")
        status = p.get("status")
        if isinstance(status, str) and status and status not in _STATUSES:
            errors.append(f"{where}: 'status' must be one of {sorted(_STATUSES)} (got {status!r})")
        for k in ("adds", "requires", "tags"):
            if k in p and not isinstance(p[k], list):
                errors.append(f"{where}: '{k}' must be a list")
        if "pip" in p and not isinstance(p["pip"], str):
            errors.append(f"{where}: 'pip' must be a string")
    return errors


def main() -> int:
    errs = validate()
    if errs:
        print(f"✗ {PLUGINS.name} has {len(errs)} problem(s):", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    n = len(json.loads(PLUGINS.read_text()))
    print(f"✓ {PLUGINS.name} valid — {n} plugins")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
