#!/usr/bin/env python3
"""Apply six semantic defects to a temporary reference copy and prove that
the corresponding checks reject them. Not a replacement for the full suite.
"""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"


def layout(page):
    return page.evaluate(
        """() => {
          const s = document.querySelector('#chart');
          return {top:Number(s.dataset.plotTop), plotH:Number(s.dataset.plotHeight)};
        }"""
    )


def layer_states(page):
    return page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('.view-layer')].map(e => [
          e.dataset.view, {cls:e.className.baseVal, opacity:Number(getComputedStyle(e).opacity)}
        ]))"""
    )


def open_reference(browser, root: Path, reduced: bool = False):
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        reduced_motion="reduce" if reduced else None,
    )
    page = context.new_page()
    errors: list[str] = []
    page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto((root / "index.html").resolve().as_uri(), wait_until="load")
    page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
    return context, page, errors


def check_bar_geometry(browser, root):
    context, page, errors = open_reference(browser, root)
    try:
        geo = layout(page)
        baseline = geo["top"] + geo["plotH"]
        bar = page.locator('.view-layer[data-view="bars"] .bar[data-month="5"][data-guild="waders"]')
        value = float(bar.get_attribute("data-value"))
        y = float(bar.get_attribute("y"))
        height = float(bar.get_attribute("height"))
        expected_y = geo["top"] + geo["plotH"] * (1 - 1104 / 3000)
        expected_height = baseline - expected_y
        assert value == 1104, value
        assert abs(y - expected_y) <= 0.75, (y, expected_y)
        assert abs(height - expected_height) <= 0.75, (height, expected_height)
        assert page.locator(".view-layer[data-view='bars'] .bar").count() == 48
        assert not errors, errors
    finally:
        context.close()


def check_line_series(browser, root):
    context, page, errors = open_reference(browser, root)
    try:
        page.locator('button[data-view="lines"]').click()
        page.wait_for_timeout(900)
        assert page.locator(".view-layer[data-view='lines'] .line-path").count() == 4
        assert not errors, errors
    finally:
        context.close()


def check_share_top(browser, root):
    context, page, errors = open_reference(browser, root)
    try:
        page.locator('button[data-view="share"]').click()
        page.wait_for_timeout(900)
        geo = layout(page)
        d = page.locator('.view-layer[data-view="share"] .share-part[data-guild="raptors"]').get_attribute("d")
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
        top_y = nums[1]
        assert abs(top_y - geo["top"]) <= 0.9, (top_y, geo)
        assert not errors, errors
    finally:
        context.close()


def check_transition_frames(browser, root):
    context, page, errors = open_reference(browser, root)
    try:
        page.locator('button[data-view="lines"]').click()
        page.wait_for_timeout(120)
        states = layer_states(page)
        assert 0.03 < states["bars"]["opacity"] < 0.97, states
        assert 0.03 < states["lines"]["opacity"] < 0.97, states
        assert not errors, errors
    finally:
        context.close()


def check_reduced(browser, root):
    context, page, errors = open_reference(browser, root, reduced=True)
    try:
        page.locator('button[data-view="share"]').click()
        page.wait_for_timeout(60)
        states = layer_states(page)
        assert states["share"]["opacity"] == 1, states
        assert "is-drawing" not in states["share"]["cls"], states
        assert not errors, errors
    finally:
        context.close()


def check_table_rows(browser, root):
    context, page, errors = open_reference(browser, root)
    try:
        page.locator("#dataDetails summary").click()
        page.wait_for_timeout(100)
        assert page.locator("#dataTable tbody tr").count() == 24
        assert not errors, errors
    finally:
        context.close()


def patch(root: Path, relative: str, old: str, new: str) -> None:
    path = root / relative
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"mutation anchor not found in {relative}: {old[:80]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def mutations():
    return [
        (
            "Q2 · bar y-mapping wrong",
            "draw bars at 0.9x the value while keeping data-value untouched",
            lambda root: patch(
                root,
                "app.js",
                "const y = yForCount(value);",
                "const y = yForCount(value * 0.9);",
            ),
            check_bar_geometry,
        ),
        (
            "Q3 · one series missing",
            "draw only the first three guilds in the line view",
            lambda root: patch(
                root,
                "app.js",
                "const pointRadius = layout.mobile ? 2.2 : 2.8;\n    for (const guild of SERIES) {",
                "const pointRadius = layout.mobile ? 2.2 : 2.8;\n    for (const guild of SERIES.slice(0, 3)) {",
            ),
            check_line_series,
        ),
        (
            "Q4 · share normalization wrong",
            "multiply shares by 50 instead of 100",
            lambda root: patch(
                root,
                "app.js",
                "const share = total ? (counts[guild][month] / total) * 100 : 0;",
                "const share = total ? (counts[guild][month] / total) * 50 : 0;",
            ),
            check_share_top,
        ),
        (
            "V4/Q6 · view transition removed",
            "set --view-ms to 0ms",
            lambda root: patch(root, "styles.css", "--view-ms: 720ms;", "--view-ms: 0ms;"),
            check_transition_frames,
        ),
        (
            "F5 · reduced motion ignored",
            "make isReduced() always false",
            lambda root: patch(root, "app.js", "return reduceQuery.matches;", "return false;"),
            check_reduced,
        ),
        (
            "F7 · data table has only one year",
            "build only 2023 rows",
            lambda root: patch(
                root,
                "app.js",
                "function buildTable() {\n    tableBody.replaceChildren();\n    for (const year of YEARS) {",
                "function buildTable() {\n    tableBody.replaceChildren();\n    for (const year of [2023]) {",
            ),
            check_table_rows,
        ),
    ]


def main() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            with tempfile.TemporaryDirectory(prefix="wetland-mutants-") as temp:
                base = Path(temp) / "base"
                shutil.copytree(REFERENCE, base)
                print("baseline checks")
                for name, description, mutate, check in mutations():
                    try:
                        check(browser, base)
                    except Exception as error:
                        print(f"  BASELINE FAIL {name}: {error}")
                        raise SystemExit(1)
                    print(f"  baseline pass: {name}")
                print("")
                print("mutants")
                caught = 0
                for index, (name, description, mutate, check) in enumerate(mutations(), 1):
                    target = Path(temp) / f"m{index}"
                    shutil.copytree(REFERENCE, target)
                    mutate(target)
                    try:
                        check(browser, target)
                    except Exception as error:
                        caught += 1
                        print(f"  CAUGHT  {name}: {description} ({type(error).__name__})")
                    else:
                        print(f"  MISSED  {name}: {description}")
                print("")
                print(f"mutants caught: {caught}/{len(mutations())}")
                if caught != 6:
                    raise SystemExit(1)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
