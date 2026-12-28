from __future__ import annotations

import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REFERENCE_URL = (ROOT / "reference" / "index.html").resolve().as_uri()


@pytest.fixture(scope="session")
def driver():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(driver):
    browser = driver.chromium.launch()
    yield browser
    browser.close()


@pytest.fixture
def make_page(browser):
    contexts = []

    def factory(viewport=None, reduced_motion=None):
        context = browser.new_context(
            viewport=viewport or {"width": 1440, "height": 900},
            reduced_motion=reduced_motion,
        )
        page = context.new_page()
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
        page.goto(REFERENCE_URL, wait_until="load")
        page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
        page.test_errors = errors
        page.test_requests = requests
        contexts.append(context)
        return page

    yield factory
    for context in contexts:
        context.close()


@pytest.fixture
def page(make_page):
    return make_page()
