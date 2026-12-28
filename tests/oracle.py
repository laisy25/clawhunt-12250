#!/usr/bin/env python3
"""Independent oracle for the 苔湾湿地 task.

This module only reads input/observations.csv and computes expected values and
geometry. It never imports reference application code. Standard library only.
"""
from __future__ import annotations

import csv
import hashlib
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "input" / "observations.csv"
GUILDS = ["waders", "waterfowl", "songbirds", "raptors"]
GUILD_LABELS = {
    "waders": "涉禽",
    "waterfowl": "游禽",
    "songbirds": "鸣禽",
    "raptors": "猛禽",
}
YEARS = [2023, 2024]
COUNT_MAX = 3000
SHARE_MAX = 100


def csv_sha256() -> str:
    return hashlib.sha256(CSV_PATH.read_bytes()).hexdigest()


def load_rows() -> list[dict[str, object]]:
    with CSV_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["year", "month", "guild", "count"]:
            raise AssertionError(f"unexpected CSV columns: {reader.fieldnames!r}")
        rows = [
            {
                "year": int(record["year"]),
                "month": int(record["month"]),
                "guild": record["guild"],
                "count": int(record["count"]),
            }
            for record in reader
        ]
    return rows


ROWS = load_rows()
COUNTS: dict[int, dict[str, list[int]]] = {}
for year in YEARS:
    COUNTS[year] = {guild: [0] * 12 for guild in GUILDS}
for row in ROWS:
    COUNTS[int(row["year"])][str(row["guild"])][int(row["month"]) - 1] = int(row["count"])


def month_total(year: int, month_index: int) -> int:
    return sum(COUNTS[year][guild][month_index] for guild in GUILDS)


def month_share(year: int, month_index: int, guild: str) -> float:
    total = month_total(year, month_index)
    if not total:
        return 0.0
    return COUNTS[year][guild][month_index] / total * 100


def year_total(year: int) -> int:
    return sum(month_total(year, month) for month in range(12))


def year_peak(year: int) -> tuple[int, int]:
    values = [(month_total(year, month), month) for month in range(12)]
    return max(values)


def bar_y(count: float, top: float, plot_h: float, maximum: float = COUNT_MAX) -> float:
    return top + plot_h * (1 - count / maximum)


def share_y(share: float, top: float, plot_h: float, maximum: float = SHARE_MAX) -> float:
    return top + plot_h * (1 - share / maximum)


def bar_height(count: float, top: float, plot_h: float, baseline: float) -> float:
    return max(0.0, baseline - bar_y(count, top, plot_h))


def validate_input() -> dict[str, object]:
    assert len(ROWS) == 96, len(ROWS)
    assert len({(row["year"], row["month"]) for row in ROWS}) == 24
    assert {row["guild"] for row in ROWS} == set(GUILDS)
    for row in ROWS:
        assert row["year"] in YEARS
        assert 1 <= int(row["month"]) <= 12
        assert isinstance(row["count"], int) and int(row["count"]) > 0
    for year in YEARS:
        for month in range(12):
            assert abs(sum(month_share(year, month, g) for g in GUILDS) - 100.0) < 1e-9
            rounded = sum(round(month_share(year, month, g), 1) for g in GUILDS)
            assert 99.8 <= rounded <= 100.2, (year, month + 1, rounded)
    return {
        "rows": len(ROWS),
        "groups": 24,
        "guilds": GUILDS,
        "csv_sha256": csv_sha256(),
        "year_totals": {str(year): year_total(year) for year in YEARS},
        "year_peaks": {str(year): {"month": year_peak(year)[1] + 1, "total": year_peak(year)[0]} for year in YEARS},
        "anchors": {
            "2024-05 total": month_total(2024, 4),
            "2024-05 waders": COUNTS[2024]["waders"][4],
            "2024-07 songbirds share": round(month_share(2024, 6, "songbirds"), 1),
            "2024-10 waders share": round(month_share(2024, 9, "waders"), 1),
            "2023-01 waterfowl share": round(month_share(2023, 0, "waterfowl"), 1),
        },
    }


def oracle_lines() -> list[str]:
    data = validate_input()
    lines = [
        "苔湾湿地 · independent oracle",
        f"rows={data['rows']} groups={data['groups']} csv_sha256={data['csv_sha256']}",
        f"year_totals={data['year_totals']}",
        f"year_peaks={data['year_peaks']}",
        f"anchors={data['anchors']}",
        "",
        "year  month  waders  waterfowl  songbirds  raptors  total  shares(waders/waterfowl/songbirds/raptors)",
    ]
    for year in YEARS:
        for month in range(12):
            values = [COUNTS[year][guild][month] for guild in GUILDS]
            shares = [f"{month_share(year, month, guild):.1f}" for guild in GUILDS]
            lines.append(
                f"{year}  {month + 1:02d}  "
                + "  ".join(f"{value:>6}" for value in values)
                + f"  {month_total(year, month):>5}  "
                + "/".join(shares)
            )
    return lines


if __name__ == "__main__":
    print("\n".join(oracle_lines()))
