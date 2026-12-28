#!/usr/bin/env python3
"""Stable fingerprints for the 苔湾湿地 task package.

Outputs SHA-256 for the task brief, CSV, design inputs, key code and the
combined brief+CSV identity. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = [
    "brief.md",
    "input/observations.csv",
    "input/design-tokens.json",
    "input/wireframe.svg",
    "reference/index.html",
    "reference/styles.css",
    "reference/data.js",
    "reference/app.js",
    "rubric.md",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprints(root: Path) -> dict[str, str]:
    result = {}
    for relative in FILES:
        path = root / relative
        if not path.is_file():
            raise SystemExit(f"missing file: {relative}")
        result[relative] = sha256(path)
    combined = hashlib.sha256(
        (root / "brief.md").read_bytes() + (root / "input" / "observations.csv").read_bytes()
    ).hexdigest()
    result["brief.md+input/observations.csv"] = combined
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    root = Path(args.root).resolve()
    values = fingerprints(root)
    if args.json:
        print(json.dumps(values, ensure_ascii=False, indent=2, sort_keys=True))
        return
    for name, value in values.items():
        print(f"{value}  {name}")


if __name__ == "__main__":
    main()
