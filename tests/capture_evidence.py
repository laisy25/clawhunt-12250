#!/usr/bin/env python3
"""Capture the screenshots and transition filmstrip in evidence/."""
from __future__ import annotations

import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"
EVIDENCE = ROOT / "evidence"
URL = (REFERENCE / "index.html").resolve().as_uri()


def open_page(browser, viewport):
    context = browser.new_context(viewport=viewport, device_scale_factor=1)
    page = context.new_page()
    page.goto(URL, wait_until="load")
    page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
    return context, page


def font(size: int):
    for name in ["msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc", "segoeui.ttf", "arial.ttf"]:
        path = Path("C:/Windows/Fonts") / name
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def make_strip(frames: list[Path], labels: list[str], target: Path) -> None:
    images = [Image.open(path).convert("RGB") for path in frames]
    width = 520
    resized = []
    for image in images:
        factor = width / image.width
        resized.append(image.resize((width, max(1, round(image.height * factor))), Image.Resampling.LANCZOS))
    gap = 18
    top = 54
    bottom = 28
    strip_w = width * len(resized) + gap * (len(resized) + 1)
    strip_h = top + max(image.height for image in resized) + bottom
    canvas = Image.new("RGB", (strip_w, strip_h), "#EFE9DC")
    draw = ImageDraw.Draw(canvas)
    draw.text((gap, 14), "苔湾湿地 · 柱状 → 折线 视图切换采样（真实截图，非合成）", fill="#1E2B25", font=font(20))
    for index, (image, label) in enumerate(zip(resized, labels)):
        x = gap + index * (width + gap)
        y = top
        canvas.paste(image, (x, y))
        draw.rectangle([x, y, x + width, y + image.height], outline="#9E9583", width=1)
        draw.text((x + 4, y - 24), label, fill="#5D6A62", font=font(14))
    canvas.save(target, optimize=True)


def main() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            context, page = open_page(browser, {"width": 1440, "height": 900})
            page.screenshot(path=str(EVIDENCE / "wide.png"), full_page=True)
            page.locator('#monthHit [data-month="5"]').hover()
            page.wait_for_timeout(180)
            page.screenshot(path=str(EVIDENCE / "wide-readout.png"), full_page=True)
            page.mouse.move(10, 10)
            page.wait_for_timeout(150)
            page.locator('button[data-view="lines"]').click()
            page.wait_for_timeout(900)
            page.screenshot(path=str(EVIDENCE / "lines.png"), full_page=True)
            page.locator('button[data-view="share"]').click()
            page.wait_for_timeout(900)
            page.screenshot(path=str(EVIDENCE / "share.png"), full_page=True)
            page.locator("#dataDetails summary").click()
            page.wait_for_timeout(120)
            page.screenshot(path=str(EVIDENCE / "table-open.png"), full_page=True)
            context.close()

            context, page = open_page(browser, {"width": 390, "height": 844})
            page.screenshot(path=str(EVIDENCE / "mobile.png"), full_page=True)
            page.locator('#monthHit [data-month="7"]').hover()
            page.wait_for_timeout(180)
            page.screenshot(path=str(EVIDENCE / "mobile-readout.png"), full_page=True)
            page.locator("#dataDetails summary").click()
            page.wait_for_timeout(120)
            page.screenshot(path=str(EVIDENCE / "mobile-table.png"), full_page=True)
            context.close()

            with tempfile.TemporaryDirectory(prefix="wetland-strip-") as temp:
                temp_path = Path(temp)
                context, page = open_page(browser, {"width": 1440, "height": 900})
                frames = []
                labels = ["切换前 · 柱状"]
                frames.append(temp_path / "frame-0.png")
                page.locator(".chart-card").screenshot(path=str(frames[0]))
                page.locator('button[data-view="lines"]').click()
                for index, wait_ms in enumerate([100, 160, 160, 160, 220], start=1):
                    page.wait_for_timeout(wait_ms)
                    frame = temp_path / f"frame-{index}.png"
                    page.locator(".chart-card").screenshot(path=str(frame))
                    frames.append(frame)
                labels.extend(["切换后约 100ms", "切换后约 260ms", "切换后约 420ms", "切换后约 580ms", "切换后约 800ms"])
                context.close()
                make_strip(frames, labels, EVIDENCE / "transition-strip.png")
        finally:
            browser.close()
    print("evidence captured")


if __name__ == "__main__":
    main()
