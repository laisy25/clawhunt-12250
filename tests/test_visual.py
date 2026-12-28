from __future__ import annotations

import re

import pytest

from tests import oracle


def read_layout(page):
    return page.evaluate(
        """() => {
          const s = document.querySelector('#chart');
          return {
            left: Number(s.dataset.plotLeft),
            top: Number(s.dataset.plotTop),
            plotW: Number(s.dataset.plotWidth),
            plotH: Number(s.dataset.plotHeight),
            band: Number(s.dataset.band),
            barWidth: Number(s.dataset.barWidth),
            barGap: Number(s.dataset.barGap),
            countMax: Number(s.dataset.countMax),
            shareMax: Number(s.dataset.shareMax),
            viewBox: s.getAttribute('viewBox'),
            view: s.dataset.view,
            year: s.dataset.year,
          };
        }"""
    )


def active_layer(page):
    return page.evaluate(
        """() => [...document.querySelectorAll('.view-layer')]
          .filter(e => e.style.opacity !== '0' && e.classList.contains('is-active'))
          .map(e => e.dataset.view)"""
    )


def layer_states(page):
    return page.evaluate(
        """() => [...document.querySelectorAll('.view-layer')].map(e => ({
          view: e.dataset.view,
          cls: e.className.baseVal,
          opacity: Number(getComputedStyle(e).opacity),
          children: e.children.length,
        }))"""
    )


def wait_view(page, view):
    page.locator(f'button[data-view="{view}"]').click()
    page.wait_for_timeout(880)


def wait_year(page, year):
    page.locator(f'button[data-year="{year}"]').click()
    page.wait_for_timeout(650)


def test_initial_state_has_a_clear_default_page(page):
    assert page.title() == "候鸟的四季 · 苔湾湿地月度观测"
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 月度记录"
    assert page.locator("#chartTitle").get_attribute("id") == "chartTitle"
    assert page.locator("#chartShell").get_attribute("data-view") == "bars"
    assert page.locator("#chartShell").get_attribute("data-year") == "2024"
    assert page.locator("button[data-view='bars']").get_attribute("aria-pressed") == "true"
    assert page.locator("button[data-year='2024']").get_attribute("aria-pressed") == "true"
    assert len(active_layer(page)) == 1 and active_layer(page) == ["bars"]
    assert layer_states(page)[0]["children"] == 48
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "true"
    assert page.locator("#monthHighlight").get_attribute("class") == "month-highlight"
    assert page.locator("#chartLive").inner_text() == ""
    assert page.locator("#chart").get_attribute("aria-hidden") == "true"


def test_bar_geometry_matches_independent_oracle(page):
    layout = read_layout(page)
    baseline = layout["top"] + layout["plotH"]
    bars = page.evaluate(
        """() => [...document.querySelectorAll('.view-layer[data-view="bars"] .bar')]
          .map(e => ({
            month: Number(e.dataset.month), guild: e.dataset.guild,
            value: Number(e.dataset.value), y: Number(e.getAttribute('y')),
            height: Number(e.getAttribute('height')),
            x: Number(e.getAttribute('x')), width: Number(e.getAttribute('width')),
          }))"""
    )
    assert len(bars) == 48
    for bar in bars:
        expected = oracle.COUNTS[2024][bar["guild"]][bar["month"] - 1]
        assert bar["value"] == expected
        expected_y = oracle.bar_y(expected, layout["top"], layout["plotH"])
        expected_h = oracle.bar_height(expected, layout["top"], layout["plotH"], baseline)
        assert abs(bar["y"] - expected_y) <= 0.75, bar
        assert abs(bar["height"] - expected_h) <= 0.75, bar
        assert bar["width"] > 0
        assert bar["x"] >= layout["left"] - 0.75
        assert bar["x"] + bar["width"] <= layout["left"] + layout["plotW"] + 0.75


def test_line_paths_pass_through_every_monthly_point(page):
    wait_view(page, "lines")
    layout = read_layout(page)
    paths = page.evaluate(
        """() => [...document.querySelectorAll('.view-layer[data-view="lines"] .line-path')]
          .map(e => ({guild: e.dataset.guild, d: e.getAttribute('d')}))"""
    )
    assert len(paths) == 4
    for path in paths:
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", path["d"])]
        assert len(nums) == 24, path
        pairs = list(zip(nums[::2], nums[1::2]))
        for month, (x, y) in enumerate(pairs):
            value = oracle.COUNTS[2024][path["guild"]][month]
            assert abs(x - (layout["left"] + (month + 0.5) * layout["band"])) <= 0.75
            assert abs(y - oracle.bar_y(value, layout["top"], layout["plotH"])) <= 0.75
    assert page.locator(".view-layer[data-view='lines'] .line-point").count() == 48


def test_share_bands_are_exact_stacks_and_cover_the_plot(page):
    wait_view(page, "share")
    layout = read_layout(page)
    paths = page.evaluate(
        """() => [...document.querySelectorAll('.view-layer[data-view="share"] .share-part')]
          .map(e => ({guild: e.dataset.guild, d: e.getAttribute('d')}))"""
    )
    assert len(paths) == 4
    for path in paths:
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", path["d"])]
        assert len(nums) == 48, path
        pairs = list(zip(nums[::2], nums[1::2]))
        guild_index = oracle.GUILDS.index(path["guild"])
        for month in range(12):
            count = oracle.COUNTS[2024][path["guild"]][month]
            lower = sum(oracle.COUNTS[2024][g][month] for g in oracle.GUILDS[:guild_index])
            total = oracle.month_total(2024, month)
            upper_share = (lower + count) / total * 100
            lower_share = lower / total * 100
            expected_x = layout["left"] + (month + 0.5) * layout["band"]
            top_pair = pairs[month]
            bottom_pair = pairs[12 + (11 - month)]
            assert abs(top_pair[0] - expected_x) <= 0.75
            assert abs(bottom_pair[0] - expected_x) <= 0.75
            assert abs(top_pair[1] - oracle.share_y(upper_share, layout["top"], layout["plotH"])) <= 0.9
            assert abs(bottom_pair[1] - oracle.share_y(lower_share, layout["top"], layout["plotH"])) <= 0.9
    # The top of the stack is 100% and the bottom is 0%.
    assert abs(oracle.share_y(100, layout["top"], layout["plotH"]) - layout["top"]) < 0.01
    assert abs(oracle.share_y(0, layout["top"], layout["plotH"]) - (layout["top"] + layout["plotH"])) < 0.01


def test_y_axes_show_the_two_documented_domains(page):
    abs_labels = page.locator("#axisLabelsAbsolute .axis-text").all_text_contents()
    assert abs_labels == ["0", "500", "1,000", "1,500", "2,000", "2,500", "3,000"]
    assert page.locator("#axisLabelsAbsolute").get_attribute("class") == "axis-labels is-active"
    assert page.locator("#axisLabelsShare").get_attribute("class") == "axis-labels"
    wait_view(page, "share")
    share_labels = page.locator("#axisLabelsShare .axis-text").all_text_contents()
    assert share_labels == ["0%", "25%", "50%", "75%", "100%"]
    assert page.locator("#axisLabelsShare").get_attribute("class") == "axis-labels is-active"
    assert page.locator("#axisLabelsAbsolute").get_attribute("class") == "axis-labels"


def test_view_switching_updates_titles_states_and_layers(page):
    wait_view(page, "lines")
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 月度记录"
    assert page.locator("button[data-view='lines']").get_attribute("aria-pressed") == "true"
    assert active_layer(page) == ["lines"]
    assert layer_states(page)[0]["children"] == 48
    wait_view(page, "share")
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 群落构成"
    assert page.locator("#chartSubtitle").inner_text() == "四类群的占比；每个月合计为 100%。"
    assert active_layer(page) == ["share"]
    wait_view(page, "bars")
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 月度记录"
    assert active_layer(page) == ["bars"]


def test_view_transition_has_visible_intermediate_frames(page):
    page.locator("button[data-view='lines']").click()
    page.wait_for_timeout(120)
    states = {state["view"]: state for state in layer_states(page)}
    assert 0.03 < states["bars"]["opacity"] < 0.97, states
    assert 0.03 < states["lines"]["opacity"] < 0.97, states
    assert "is-drawing" in states["lines"]["cls"]
    page.wait_for_timeout(800)
    states = {state["view"]: state for state in layer_states(page)}
    assert "is-active" in states["lines"]["cls"] and "is-drawing" not in states["lines"]["cls"]
    assert "is-leaving" not in states["bars"]["cls"]
    assert states["bars"]["opacity"] == 0


def test_year_switch_tweens_bars_between_the_two_years(page):
    layout = read_layout(page)
    selector = '.view-layer[data-view="bars"] .bar[data-month="5"][data-guild="waders"]'
    initial = float(page.locator(selector).get_attribute("height"))
    page.locator('button[data-year="2023"]').click()
    page.wait_for_timeout(100)
    mid = float(page.locator(selector).get_attribute("height"))
    page.wait_for_timeout(600)
    final = float(page.locator(selector).get_attribute("height"))
    expected_initial = oracle.bar_height(1104, layout["top"], layout["plotH"], layout["top"] + layout["plotH"])
    expected_final = oracle.bar_height(1032, layout["top"], layout["plotH"], layout["top"] + layout["plotH"])
    assert abs(initial - expected_initial) <= 0.75
    assert abs(final - expected_final) <= 0.75
    assert min(initial, final) - 0.75 <= mid <= max(initial, final) + 0.75
    assert abs(mid - final) > 1.0, (initial, mid, final)
    assert page.locator("#chartTitle").inner_text() == "2023 年 · 月度记录"
    assert page.locator("button[data-year='2023']").get_attribute("aria-pressed") == "true"


def test_pointer_readout_has_count_total_share_and_stays_in_viewport(page):
    page.locator('#monthHit [data-month="5"]').hover()
    page.wait_for_timeout(150)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "false"
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 5 月"
    assert page.locator("#chartTooltip .tt-total").inner_text() == "合计 2,484 只"
    assert page.locator("#chartTooltip .tt-name").all_inner_texts() == ["涉禽", "游禽", "鸣禽", "猛禽"]
    assert page.locator("#chartTooltip .tt-value").all_inner_texts() == ["1,104", "238", "1,037", "105"]
    assert page.locator("#chartTooltip .tt-share").all_inner_texts() == ["44.4%", "9.6%", "41.7%", "4.2%"]
    box = page.evaluate(
        """() => {
          const r = document.querySelector('#chartTooltip').getBoundingClientRect();
          return {left: r.left, top: r.top, right: r.right, bottom: r.bottom,
                  vw: innerWidth, vh: innerHeight};
        }"""
    )
    assert box["left"] >= 0 and box["top"] >= 0
    assert box["right"] <= box["vw"] and box["bottom"] <= box["vh"]
    assert page.locator("#monthHighlight").get_attribute("class") == "month-highlight is-visible"


def test_every_month_pointer_readout_matches_the_oracle(page):
    for year in (2024, 2023):
        wait_year(page, year)
        for month in range(1, 13):
            page.locator(f'#monthHit [data-month="{month}"]').hover()
            page.wait_for_timeout(15)
            total_text = page.locator("#chartTooltip .tt-total").inner_text()
            total = int(total_text.replace("合计", "").replace("只", "").replace(",", "").strip())
            values = [
                int(text.replace(",", ""))
                for text in page.locator("#chartTooltip .tt-value").all_inner_texts()
            ]
            shares = [
                float(text.replace("%", ""))
                for text in page.locator("#chartTooltip .tt-share").all_inner_texts()
            ]
            assert total == oracle.month_total(year, month - 1)
            for guild, value, share in zip(oracle.GUILDS, values, shares):
                assert value == oracle.COUNTS[year][guild][month - 1]
                assert abs(share - round(oracle.month_share(year, month - 1, guild), 1)) <= 0.05
            assert abs(sum(shares) - 100.0) <= 0.11, (year, month, shares)


def test_keyboard_focus_arrows_home_end_and_escape(page):
    page.locator("#chartShell").focus()
    page.wait_for_timeout(100)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "false"
    assert page.locator("#chartLive").inner_text().startswith("2024 年 1 月")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 2 月"
    page.keyboard.press("End")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 12 月"
    page.keyboard.press("Home")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 1 月"
    page.keyboard.press("Escape")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "true"
    assert page.locator("#chartLive").inner_text() == "读数已收起。"
    page.keyboard.press("ArrowLeft")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 12 月"


def test_hover_preview_clears_but_clicked_month_is_pinned(page):
    page.locator('#monthHit [data-month="5"]').hover()
    page.wait_for_timeout(120)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "false"
    page.mouse.move(20, 20)
    page.wait_for_timeout(150)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "true"

    page.locator('#monthHit [data-month="5"]').click()
    page.wait_for_timeout(120)
    page.locator('button[data-year="2023"]').click()
    page.wait_for_timeout(700)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "false"
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2023 年 5 月"
    wait_view(page, "share")
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "false"
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2023 年 5 月"
    page.locator("#chartShell").focus()
    page.keyboard.press("Escape")
    page.wait_for_timeout(80)
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "true"


def test_rapid_view_switching_ends_on_the_last_choice(page):
    for view in ["lines", "share", "bars", "share", "lines", "bars", "share"]:
        page.locator(f'button[data-view="{view}"]').click()
    page.wait_for_timeout(940)
    assert active_layer(page) == ["share"]
    assert page.locator("#chartTitle").inner_text() == "2024 年 · 群落构成"
    assert page.locator("button[data-view='share']").get_attribute("aria-pressed") == "true"
    states = layer_states(page)
    assert all("is-drawing" not in s["cls"] and "is-leaving" not in s["cls"] for s in states)
    assert [s["opacity"] for s in states] == [0.0, 0.0, 1.0]
    assert layer_states(page)[0]["children"] == 48


def test_rapid_year_switching_ends_on_the_last_choice(page):
    for year in [2023, 2024, 2023, 2024, 2023]:
        page.locator(f'button[data-year="{year}"]').click()
    page.wait_for_timeout(700)
    assert page.locator("#chartTitle").inner_text() == "2023 年 · 月度记录"
    assert page.locator("button[data-year='2023']").get_attribute("aria-pressed") == "true"
    assert page.locator("#chartShell").get_attribute("data-year") == "2023"
    expected = oracle.COUNTS[2023]["waders"][4]
    value = page.locator('.view-layer[data-view="bars"] .bar[data-month="5"][data-guild="waders"]').get_attribute("data-value")
    assert float(value) == expected


def test_reduced_motion_switches_instantly(page, browser):
    reduced = browser.new_context(
        viewport={"width": 1440, "height": 900}, reduced_motion="reduce"
    )
    try:
        reduced_page = reduced.new_page()
        reduced_page.goto(page.url, wait_until="load")
        reduced_page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
        reduced_page.locator('button[data-view="share"]').click()
        reduced_page.wait_for_timeout(60)
        states = {s["view"]: s for s in layer_states(reduced_page)}
        assert states["share"]["opacity"] == 1
        assert states["share"]["children"] == 4
        assert "is-drawing" not in states["share"]["cls"]
        assert states["bars"]["opacity"] == 0
        assert reduced_page.locator("#chartTitle").inner_text() == "2024 年 · 群落构成"
        reduced_page.locator('button[data-year="2023"]').click()
        reduced_page.wait_for_timeout(60)
        assert reduced_page.locator("#chartTitle").inner_text() == "2023 年 · 群落构成"
        assert reduced_page.locator('.view-layer[data-view="share"] .share-part').count() == 4
        assert reduced_page.locator("#chartShell").get_attribute("data-year") == "2023"
    finally:
        reduced.close()


def test_390px_layout_has_no_page_overflow_and_keeps_labels_readable(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(500)
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    assert page.evaluate("innerWidth") == 390
    layout = read_layout(page)
    assert layout["left"] < layout["plotW"]
    assert layout["viewBox"].startswith("0 0 324 430")
    boxes = page.evaluate(
        """() => [...document.querySelectorAll('#axisX .month-label')].map(e => {
          const r = e.getBoundingClientRect(); return {l:r.left, r:r.right, text:e.textContent};
        })"""
    )
    assert len(boxes) == 12
    for previous, current in zip(boxes, boxes[1:]):
        assert previous["r"] <= current["l"] + 0.5, (previous, current)
    assert all(box["l"] >= 0 and box["r"] <= 390 for box in boxes)
    # The chart's visual width is its layout width, and the bar mapping still holds.
    bars = page.evaluate(
        """() => [...document.querySelectorAll('.view-layer[data-view="bars"] .bar')].slice(0, 4)
          .map(e => ({m:Number(e.dataset.month), g:e.dataset.guild, v:Number(e.dataset.value),
                      y:Number(e.getAttribute('y')), h:Number(e.getAttribute('height'))}))"""
    )
    for bar in bars:
        assert abs(bar["y"] - oracle.bar_y(bar["v"], layout["top"], layout["plotH"])) <= 0.75


def test_table_is_complete_and_matches_csv(page):
    page.locator("#dataDetails summary").click()
    page.wait_for_timeout(100)
    rows = page.evaluate(
        """() => [...document.querySelectorAll('#dataTable tbody tr')].map(tr =>
          [...tr.children].map(td => td.textContent.trim()))"""
    )
    assert len(rows) == 24
    for row in rows:
        year, month = (int(part) for part in row[0].split("-"))
        values = [int(str(value).replace(",", "")) for value in row[1:5]]
        total = int(str(row[5]).replace(",", ""))
        expected = [oracle.COUNTS[year][guild][month - 1] for guild in oracle.GUILDS]
        assert values == expected, row
        assert total == sum(expected), row
    assert page.locator("#dataTable caption").inner_text() == "月度记录数（只）· 2023–2024 · 虚构合成"
    assert page.locator("#dataTable thead th").all_inner_texts() == ["年月", "涉禽", "游禽", "鸣禽", "猛禽", "合计"]
    assert page.locator("#dataTable tbody tr:first-child th").get_attribute("scope") == "row"


def test_table_open_at_390_does_not_overflow_the_page(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(400)
    page.locator("#dataDetails summary").click()
    page.wait_for_timeout(120)
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    assert page.locator("#dataTable tbody tr").count() == 24
    wrap = page.evaluate(
        """() => { const e = document.querySelector('.table-wrap');
          return {client:e.clientWidth, scroll:e.scrollWidth}; }"""
    )
    assert wrap["scroll"] >= wrap["client"]


def test_tooltip_at_390_stays_inside_the_viewport(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(400)
    page.locator('#monthHit [data-month="12"]').hover()
    page.wait_for_timeout(150)
    box = page.evaluate(
        """() => { const r = document.querySelector('#chartTooltip').getBoundingClientRect();
          return {l:r.left, t:r.top, r:r.right, b:r.bottom, vw:innerWidth, vh:innerHeight}; }"""
    )
    assert box["l"] >= 0 and box["t"] >= 0
    assert box["r"] <= box["vw"] and box["b"] <= box["vh"]
    assert page.locator("#chartTooltip .tt-month").inner_text() == "2024 年 12 月"


def test_accessibility_contract(page):
    assert page.locator("#chartShell").get_attribute("role") == "group"
    assert page.locator("#chartShell").get_attribute("tabindex") == "0"
    assert page.locator("#chartShell").get_attribute("aria-labelledby") == "chartTitle"
    assert page.locator("#chartShell").get_attribute("aria-describedby") == "chartInstructions"
    for selector in ["button[data-view='bars']", "button[data-view='lines']", "button[data-view='share']", "button[data-year='2023']", "button[data-year='2024']"]:
        assert page.locator(selector).get_attribute("aria-pressed") is not None
    assert page.locator("#chartLive").get_attribute("role") == "status"
    assert page.locator("#chartLive").get_attribute("aria-live") == "polite"
    assert page.locator("#chartLive").get_attribute("aria-atomic") == "true"
    assert page.locator("#chart").get_attribute("aria-hidden") == "true"
    assert page.locator("#chartTooltip").get_attribute("aria-hidden") == "true"
    assert page.locator("#dataDetails summary").count() == 1
    assert page.locator("#dataTable tbody tr").count() == 24
    assert page.locator(".legend li").count() == 4
    assert page.locator(".legend").get_attribute("aria-label") == "类群图例"


def test_keyboard_focus_has_a_visible_ring(page):
    page.locator('button[data-year="2024"]').focus()
    page.keyboard.press("Tab")
    page.wait_for_timeout(80)
    active = page.evaluate("document.activeElement && document.activeElement.id")
    assert active == "chartShell"
    style = page.evaluate(
        """() => { const s = getComputedStyle(document.querySelector('#chartShell'));
          return {style:s.outlineStyle, width:s.outlineWidth, color:s.outlineColor}; }"""
    )
    assert style["style"] == "solid"
    assert float(style["width"].replace("px", "")) >= 2


def test_no_external_requests_and_no_console_errors(page):
    page.reload(wait_until="load")
    page.wait_for_function("document.documentElement.dataset.appReady === 'true'")
    assert all(url.startswith("file://") for url in page.test_requests)
    assert page.test_errors == []
