#!/usr/bin/env python3
"""Compare file-content hashes with other accessible task-package roots.

Usage:
    python tests/cross_check.py --out evidence/cross-check.txt ../other
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules", "research"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in path.relative_to(root).parts):
            continue
        found[str(path.relative_to(root)).replace("\\", "/")] = digest(path)
    return found


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out")
    parser.add_argument("others", nargs="*")
    args = parser.parse_args()
    current = files(ROOT)
    lines = [
        "cross-check",
        "current package: 苔湾湿地 task 12250",
        f"current files: {len(current)}",
        "",
    ]
    total_matches = 0
    for other_arg in args.others:
        other = Path(other_arg).resolve()
        if not other.is_dir():
            lines.append(f"SKIP missing package: {other.name}")
            continue
        other_files = files(other)
        by_digest: dict[str, list[str]] = {}
        for name, value in other_files.items():
            by_digest.setdefault(value, []).append(name)
        matches = []
        for name, value in current.items():
            if value in by_digest:
                matches.append((name, by_digest[value]))
        total_matches += len(matches)
        lines.append(f"other package: {other.name}")
        lines.append(f"other files: {len(other_files)}")
        lines.append(f"identical content files: {len(matches)}")
        for name, counterparts in matches:
            lines.append(f"  {name} == {', '.join(counterparts)}")
        lines.append("")
    lines.append(f"total identical content files across checked roots: {total_matches}")
    text = "\n".join(lines) + "\n"
    if args.out:
        output = Path(args.out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    if total_matches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
