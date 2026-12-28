#!/usr/bin/env python3
"""Open the reference from a clean temporary copy over file:// and http://."""
from __future__ import annotations

import functools
import http.server
import shutil
import socket
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        return


def assert_page(browser, url: str, label: str, viewport: dict[str, int]) -> None:
    page = browser.new_page(viewport=viewport)
    errors: list[str] = []
    requests: list[str] = []
    page.on(
        "console",
        lambda message: errors.append(f"{message.type}: {message.text}")
        if message.type in ("error", "warning")
        else None,
    )
    page.on("pageerror", lambda error: errors.append(f"pageerror: {error}"))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(url, wait_until="load")
    page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
    title = page.title()
    assert title == "候鸟的四季 · 苔湾湿地月度观测", title
    assert page.locator(".view-layer[data-view='bars'] .bar").count() == 48
    page.locator('button[data-view="lines"]').click()
    page.wait_for_timeout(880)
    assert page.locator(".view-layer[data-view='lines']").get_attribute("class") == "view-layer is-active"
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 月度记录"
    page.locator('button[data-view="share"]').click()
    page.wait_for_timeout(880)
    assert page.locator(".view-layer[data-view='share'] .share-part").count() == 4
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 群落构成"
    page.locator("#chartShell").focus()
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(80)
    assert "年 2 月" in page.locator("#chartTooltip .tt-month").inner_text()
    assert page.locator("#dataTable tbody tr").count() == 24
    if label == "file":
        assert all(url.startswith("file://") for url in requests), requests
    else:
        assert all(url.startswith("http://127.0.0.1:") for url in requests), requests
    assert not errors, errors
    print(f"{label}: PASS  requests={len(requests)}  console_errors=0")
    page.close()


def main() -> None:
    if not REFERENCE.is_dir():
        raise SystemExit("reference directory is missing")
    with tempfile.TemporaryDirectory(prefix="wetland-clean-") as temp:
        temp_root = Path(temp)
        copied = temp_root / "reference"
        shutil.copytree(REFERENCE, copied)
        print("copied reference to a temporary directory")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                assert_page(
                    browser,
                    (copied / "index.html").as_uri(),
                    "file",
                    {"width": 1440, "height": 900},
                )

                handler = functools.partial(QuietHandler, directory=str(temp_root))
                server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                port = server.server_address[1]
                assert_page(
                    browser,
                    f"http://127.0.0.1:{port}/reference/index.html",
                    "http",
                    {"width": 390, "height": 844},
                )
                server.shutdown()
                server.server_close()
            finally:
                browser.close()
    print("CLEAN RUN PASS")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"CLEAN RUN FAIL: {type(error).__name__}: {error}", file=sys.stderr)
        raise
