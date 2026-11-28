#!/usr/bin/env python3
"""PR gate for ``viva_catalog/method_tags.yaml`` — the curated simulation-method
classification the coverage page (/catalog/methods) renders from.

Hard-fails on a structural or vocabulary error (an axis value outside its
controlled list, a malformed gap, a bad ``home``). Cross-checks tagged engine
names and ``non_engines`` against the committed ``ecosystem-index.json`` and only
WARNS on a mismatch, because a newly-added engine may be tagged before the daily
index rebuild has picked its repo up.

Usage:  python scripts/validate_method_tags.py
Needs:  PyYAML.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "viva_catalog"
TAGS = PKG / "method_tags.yaml"
INDEX = PKG / "ecosystem-index.json"
AXES = ("formalism", "scale", "space", "stoch")
SEVERITIES = {"missing", "thin", "partial", "opportunity"}


def main() -> int:
    errors: list[str] = []
    warns: list[str] = []
    data = yaml.safe_load(TAGS.read_text(encoding="utf-8")) or {}

    axes = data.get("axes") or {}
    engines = data.get("engines") or {}
    gaps = data.get("gaps") or {}
    non_engines = data.get("non_engines") or []

    for ax in AXES:
        if ax not in axes or not axes[ax].get("order"):
            errors.append(f"axes.{ax}.order is missing or empty")
    vocab = {ax: set((axes.get(ax) or {}).get("order") or []) for ax in AXES}
    # every ordered value must have a label
    for ax in AXES:
        labels = (axes.get(ax) or {}).get("labels") or {}
        for v in vocab[ax]:
            if v not in labels:
                errors.append(f"axes.{ax}: value {v!r} has no label")

    if not engines:
        errors.append("engines block is empty")
    for name, m in engines.items():
        if not isinstance(m, dict):
            errors.append(f"engine {name!r} is not a mapping"); continue
        for ax in AXES:
            vals = m.get(ax)
            if not vals:
                errors.append(f"{name}.{ax} is missing or empty"); continue
            for v in vals:
                if v not in vocab[ax]:
                    errors.append(f"{name}.{ax}: {v!r} not in the {ax} vocabulary")
        if m.get("home") not in (None, "workspace"):
            errors.append(f"{name}.home={m['home']!r} (only 'workspace' or unset allowed)")

    for lens, items in gaps.items():
        for i, g in enumerate(items or []):
            if g.get("severity") not in SEVERITIES:
                errors.append(f"gaps.{lens}[{i}] severity {g.get('severity')!r} invalid")
            if not g.get("name") or not g.get("note"):
                errors.append(f"gaps.{lens}[{i}] missing name or note")

    overlap = set(engines) & set(non_engines)
    if overlap:
        errors.append(f"these names are in BOTH engines and non_engines: {sorted(overlap)}")

    # Cross-check against the committed ledger (warn only — it may lag a new engine).
    if INDEX.exists():
        ledger = {r["name"] for r in json.loads(INDEX.read_text())["repos"]}
        for name in list(engines) + list(non_engines):
            if name not in ledger:
                warns.append(f"{name!r} is tagged but not in the committed ecosystem-index.json "
                             "(fine if its repo was just added / not yet rebuilt; a typo otherwise)")

    for w in warns:
        print(f"WARN: {w}", file=sys.stderr)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"\nmethod_tags.yaml: {len(errors)} error(s)", file=sys.stderr)
        return 1
    print(f"method_tags.yaml OK — {len(engines)} engines, "
          f"{sum(len(v or []) for v in gaps.values())} gaps, {len(warns)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
