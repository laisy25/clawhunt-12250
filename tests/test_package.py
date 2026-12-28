from __future__ import annotations

import json
import re
from pathlib import Path

from tests import oracle

ROOT = Path(__file__).resolve().parents[1]


def test_four_parts_and_operational_docs_exist():
    required = [
        "README.md",
        "brief.md",
        "rubric.md",
        "SOURCES.md",
        "LICENSE",
        "LICENSE-DOCS.md",
        "identify.py",
        "input/observations.csv",
        "input/generate.py",
        "input/README.md",
        "input/design-tokens.json",
        "input/wireframe.svg",
        "reference/index.html",
        "reference/styles.css",
        "reference/data.js",
        "reference/app.js",
        "reference/README.md",
        "tests/oracle.py",
        "tests/test_package.py",
        "tests/test_visual.py",
        "tests/mutants.py",
        "tests/cross_check.py",
        "scripts/clean_run.py",
        "evidence/tests.txt",
        "evidence/oracle.txt",
        "evidence/wide.png",
        "evidence/mobile.png",
        "evidence/transition-strip.png",
        "evidence/mutants.txt",
        "evidence/clean-run.txt",
        "evidence/identify.txt",
        "evidence/cross-check.txt",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    assert missing == []


def test_input_contract_and_anchors():
    data = oracle.validate_input()
    assert data["rows"] == 96
    assert data["groups"] == 24
    assert data["guilds"] == ["waders", "waterfowl", "songbirds", "raptors"]
    assert data["year_totals"] == {"2023": 22015, "2024": 22993}
    assert data["year_peaks"] == {
        "2023": {"month": 5, "total": 2318},
        "2024": {"month": 5, "total": 2484},
    }
    assert data["anchors"] == {
        "2024-05 total": 2484,
        "2024-05 waders": 1104,
        "2024-07 songbirds share": 61.2,
        "2024-10 waders share": 40.3,
        "2023-01 waterfowl share": 81.0,
    }
    assert data["csv_sha256"] == "21525426f2c2460a06799b79a2baaa39c54913e42cab29c71f057a331d3e8b93"


def test_rounded_share_sums_stay_within_the_documented_boundary():
    for year in oracle.YEARS:
        for month in range(12):
            rounded = sum(round(oracle.month_share(year, month, g), 1) for g in oracle.GUILDS)
            assert 99.9 - 1e-9 <= rounded <= 100.1 + 1e-9, (year, month + 1, rounded)


def test_reference_data_js_matches_csv_row_for_row():
    text = (ROOT / "reference" / "data.js").read_text(encoding="utf-8")
    match = re.search(r"window\.WETLAND_DATA\s*=\s*(\{.*\})\s*;\s*$", text, re.S)
    assert match is not None
    payload = json.loads(match.group(1))
    assert payload["rows"] == oracle.ROWS
    assert payload["meta"]["years"] == [2023, 2024]
    assert payload["meta"]["guilds"] == oracle.GUILDS
    assert payload["meta"]["seed"] == 20250318


def test_reference_is_offline_and_does_not_use_storage_or_chart_libraries():
    files = [
        ROOT / "reference" / "index.html",
        ROOT / "reference" / "styles.css",
        ROOT / "reference" / "app.js",
        ROOT / "reference" / "data.js",
    ]
    text = "\n".join(path.read_text(encoding="utf-8") for path in files)
    forbidden = [
        "fetch(",
        "XMLHttpRequest",
        "localStorage",
        "sessionStorage",
        "document.cookie",
        "Chart.js",
        "chart.js",
        "d3.min",
        "d3.js",
        "@import",
    ]
    for marker in forbidden:
        assert marker not in text, marker
    assert not re.search(r"(?:src|href)=[\"']https?://", text)
    # The only URL-like string allowed in the reference is the SVG namespace.
    urls = set(re.findall(r"https?://[^\s\"'<>]+", text))
    assert urls == {"http://www.w3.org/2000/svg"}, urls


def test_tokens_satisfy_documented_contrast_floor():
    tokens = json.loads((ROOT / "input" / "design-tokens.json").read_text(encoding="utf-8"))
    colors = tokens["colors"]

    def luminance(hex_color: str) -> float:
        raw = hex_color.lstrip("#")
        values = [int(raw[i : i + 2], 16) / 255 for i in (0, 2, 4)]

        def channel(value: float) -> float:
            return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

        r, g, b = (channel(value) for value in values)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def contrast(a: str, b: str) -> float:
        la, lb = sorted((luminance(a), luminance(b)), reverse=True)
        return (la + 0.05) / (lb + 0.05)

    paper = colors["paper"]
    raised = colors["paperRaised"]
    for guild, entry in colors["series"].items():
        assert contrast(entry["hex"], paper) >= 4.5, guild
    assert contrast(colors["ink"], paper) >= 4.5
    assert contrast(colors["muted"], paper) >= 4.5
    assert contrast(colors["focus"], paper) >= 4.5
    assert contrast(colors["ink"], raised) >= 4.5
    assert contrast(colors["muted"], raised) >= 4.5


def test_rubric_has_exactly_the_28_signed_items():
    text = (ROOT / "rubric.md").read_text(encoding="utf-8")
    found = re.findall(r"^\|\s*([VFQS])(\d+)\s*\|", text, re.M)
    expected = (
        [("V", str(i)) for i in range(1, 8)]
        + [("F", str(i)) for i in range(1, 11)]
        + [("Q", str(i)) for i in range(1, 9)]
        + [("S", str(i)) for i in range(1, 4)]
    )
    assert found == expected
    assert "视觉" in text and "功能" in text and "定量" in text and "来源" in text
    assert "反例" in text


def test_sources_and_license_cover_training_evaluation_and_modification():
    sources = (ROOT / "SOURCES.md").read_text(encoding="utf-8")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    docs = (ROOT / "LICENSE-DOCS.md").read_text(encoding="utf-8")
    for phrase in ["AI 辅助", "无真实", "训练", "评测", "改写", "虚构"]:
        assert phrase in sources, phrase
    assert "MIT License" in license_text
    assert "CC BY 4.0" in docs
    assert "训练" in docs and "改写" in docs
    assert "真实委托" in sources and "不宣称" in sources


def test_wireframe_is_labelled_as_wireframe_not_final():
    text = (ROOT / "input" / "wireframe.svg").read_text(encoding="utf-8")
    assert "WIREFRAME" in text
    assert "非成品" in text
    assert "1440" in text and "390" in text
