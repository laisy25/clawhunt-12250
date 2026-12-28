#!/usr/bin/env python3
"""Generate the synthetic Moss Bay Wetland monthly peak counts.

All numbers are invented for a fictional site. Deterministic: no system
randomness is used. Standard library only.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

SEED = 20250318
GUILDS = [
    ("waders", "Waders", "涉禽"),
    ("waterfowl", "Waterfowl", "游禽"),
    ("songbirds", "Songbirds", "鸣禽"),
    ("raptors", "Raptors", "猛禽"),
]


def gauss(x: float, mu: float, sigma: float, amplitude: float) -> float:
    return amplitude * math.exp(-0.5 * ((x - mu) / sigma) ** 2)


def cyclic_gauss(x: float, mu: float, sigma: float, amplitude: float) -> float:
    distance = min(abs(x - mu), 12 - abs(x - mu))
    return gauss(distance, 0.0, sigma, amplitude)


def base_values(guild: str, month: int) -> float:
    if guild == "waders":
        return 160 + gauss(month, 4.4, 1.15, 980) + gauss(month, 9.3, 1.25, 760)
    if guild == "waterfowl":
        return 180 + cyclic_gauss(month, 1.0, 1.75, 1180) + gauss(month, 11.0, 1.4, 220)
    if guild == "songbirds":
        return 120 + gauss(month, 6.0, 1.45, 860) + gauss(month, 4.6, 1.2, 150)
    if guild == "raptors":
        return 34 + gauss(month, 10.2, 1.35, 390) + gauss(month, 3.8, 1.1, 90)
    raise ValueError(guild)


YEAR_FACTOR = {
    "waders": {2023: 1.00, 2024: 1.08},
    "waterfowl": {2023: 1.00, 2024: 0.94},
    "songbirds": {2023: 1.00, 2024: 1.15},
    "raptors": {2023: 1.00, 2024: 1.22},
}


def build() -> list[dict[str, object]]:
    rng = random.Random(SEED)
    rows: list[dict[str, object]] = []
    for year in (2023, 2024):
        for month in range(1, 13):
            for guild, _, _ in GUILDS:
                value = base_values(guild, month) * YEAR_FACTOR[guild][year]
                value *= rng.uniform(0.94, 1.06)
                rows.append(
                    {
                        "year": year,
                        "month": month,
                        "guild": guild,
                        "count": int(round(value)),
                    }
                )
    return rows


def write_csv(rows: list[dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["year", "month", "guild", "count"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    rows = build()
    target = Path(__file__).resolve().parents[1] / "input" / "observations.csv"
    write_csv(rows, target)
    print(f"wrote {len(rows)} rows to {target}")
    for year in (2023, 2024):
        print(year)
        for month in range(1, 13):
            values = {
                row["guild"]: row["count"]
                for row in rows
                if row["year"] == year and row["month"] == month
            }
            total = sum(values.values())
            shares = {
                key: round(100 * value / total, 1) for key, value in values.items()
            }
            print(
                month,
                values,
                "total=", total,
                "shares=", shares,
            )
