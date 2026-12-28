/* 苔湾湿地 · 候鸟的四季
 * Zero-dependency SVG chart with three views, two years, interruptible
 * transitions, pointer/keyboard readout, reduced-motion support and a table.
 * No network requests, no chart library, no storage.
 */
(function () {
  'use strict';

  const DATA = window.WETLAND_DATA;
  if (!DATA || !Array.isArray(DATA.rows)) {
    throw new Error('WETLAND_DATA is missing');
  }

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const COLORS = {
    waders: '#B4452A',
    waterfowl: '#226A73',
    songbirds: '#7A5B1E',
    raptors: '#5A437A',
  };
  const SERIES = DATA.meta.guilds.slice();
  const LABELS = DATA.meta.labels;
  const YEARS = DATA.meta.years.slice();
  const TOTAL_MAX = 3000;
  const SHARE_MAX = 100;

  const svg = document.getElementById('chart');
  const chartShell = document.getElementById('chartShell');
  const chartCard = document.querySelector('.chart-card');
  const chartTitle = document.getElementById('chartTitle');
  const chartSubtitle = document.getElementById('chartSubtitle');
  const chartLive = document.getElementById('chartLive');
  const chartTooltip = document.getElementById('chartTooltip');
  const monthHighlight = document.getElementById('monthHighlight');
  const monthHit = document.getElementById('monthHit');
  const gridAbsolute = document.getElementById('gridAbsolute');
  const gridShare = document.getElementById('gridShare');
  const axisLabelsAbsolute = document.getElementById('axisLabelsAbsolute');
  const axisLabelsShare = document.getElementById('axisLabelsShare');
  const axisX = document.getElementById('axisX');
  const legend = document.getElementById('legend');
  const tableBody = document.querySelector('#dataTable tbody');
  const insight = document.getElementById('insight');

  const viewButtons = Array.from(document.querySelectorAll('button[data-view]'));
  const yearButtons = Array.from(document.querySelectorAll('button[data-year]'));
  const layers = {
    bars: svg.querySelector('.view-layer[data-view="bars"]'),
    lines: svg.querySelector('.view-layer[data-view="lines"]'),
    share: svg.querySelector('.view-layer[data-view="share"]'),
  };

  const state = {
    view: 'bars',
    year: 2024,
    activeMonth: null,
    pinned: false,
  };
  const motion = {
    viewTimer: null,
    axisTimer: null,
    yearRaf: null,
    yearAnim: null,
    resizeRaf: null,
    resizeObserver: null,
  };
  let layout = null;
  let ready = false;
  const reduceQuery = window.matchMedia('(prefers-reduced-motion: reduce)');

  const countsByYear = {};
  for (const year of YEARS) {
    countsByYear[year] = {};
    for (const guild of SERIES) {
      countsByYear[year][guild] = new Array(12).fill(0);
    }
  }
  for (const row of DATA.rows) {
    countsByYear[row.year][row.guild][row.month - 1] = row.count;
  }

  function el(name, attrs, parent) {
    const node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        if (value !== undefined && value !== null) {
          node.setAttribute(key, String(value));
        }
      }
    }
    if (parent) {
      parent.appendChild(node);
    }
    return node;
  }

  function htmlEl(name, className, text, parent) {
    const node = document.createElement(name);
    if (className) {
      node.className = className;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    if (parent) {
      parent.appendChild(node);
    }
    return node;
  }

  function formatInt(value) {
    const rounded = Math.round(Number(value));
    return String(rounded).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }

  function rawCounts(year) {
    return countsByYear[year];
  }

  function monthTotal(year, monthIndex) {
    const counts = countsByYear[year];
    let total = 0;
    for (const guild of SERIES) {
      total += counts[guild][monthIndex];
    }
    return total;
  }

  function monthShare(year, monthIndex, guild) {
    const total = monthTotal(year, monthIndex);
    return total ? (countsByYear[year][guild][monthIndex] / total) * 100 : 0;
  }

  function yearTotal(year) {
    let total = 0;
    for (let month = 0; month < 12; month += 1) {
      total += monthTotal(year, month);
    }
    return total;
  }

  function yearPeak(year) {
    let best = { month: 0, total: -1 };
    for (let month = 0; month < 12; month += 1) {
      const total = monthTotal(year, month);
      if (total > best.total) {
        best = { month, total };
      }
    }
    return best;
  }

  function interpolateCounts(from, to, t) {
    const out = {};
    for (const guild of SERIES) {
      out[guild] = from[guild].map((value, index) => value + (to[guild][index] - value) * t);
    }
    return out;
  }

  function easeOutCubic(t) {
    return 1 - Math.pow(1 - t, 3);
  }

  function isReduced() {
    return reduceQuery.matches;
  }

  function axisForView(view) {
    return view === 'share' ? 'share' : 'absolute';
  }

  /* ------------------------------------------------------------------ */
  /* Layout and axes                                                    */
  /* ------------------------------------------------------------------ */

  function measure() {
    const width = Math.max(240, Math.round(chartShell.clientWidth || 900));
    const mobile = width < 560;
    const height = mobile ? 430 : Math.min(580, Math.max(430, Math.round(width * 0.56)));
    const left = mobile ? 46 : 62;
    const right = mobile ? 10 : 20;
    const top = mobile ? 36 : 42;
    const bottom = 44;
    const plotW = width - left - right;
    const plotH = height - top - bottom;
    const band = plotW / 12;
    const barGap = mobile ? 1 : 2;
    const targetGroupW = band * (mobile ? 0.86 : 0.72);
    const barW = Math.max(1.5, (targetGroupW - 3 * barGap) / 4);
    const groupW = barW * 4 + 3 * barGap;
    const next = {
      width,
      height,
      left,
      right,
      top,
      bottom,
      plotW,
      plotH,
      band,
      barGap,
      barW,
      groupW,
      mobile,
      baseline: top + plotH,
    };
    const changed = !layout || layout.width !== width || layout.height !== height;
    layout = next;

    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.style.height = `${height}px`;
    svg.dataset.plotLeft = String(left);
    svg.dataset.plotTop = String(top);
    svg.dataset.plotWidth = String(plotW);
    svg.dataset.plotHeight = String(plotH);
    svg.dataset.band = String(band);
    svg.dataset.barWidth = String(barW);
    svg.dataset.barGap = String(barGap);
    svg.dataset.countMax = String(TOTAL_MAX);
    svg.dataset.shareMax = String(SHARE_MAX);
    return { changed, layout };
  }

  function xForMonth(monthIndex) {
    return layout.left + (monthIndex + 0.5) * layout.band;
  }

  function yForCount(value) {
    return layout.top + layout.plotH * (1 - value / TOTAL_MAX);
  }

  function yForShare(value) {
    return layout.top + layout.plotH * (1 - value / SHARE_MAX);
  }

  function ticksFor(max, step) {
    const out = [];
    for (let value = 0; value <= max + 0.0001; value += step) {
      out.push(value);
    }
    return out;
  }

  function drawGrid(group, ticks, yFn) {
    group.replaceChildren();
    for (const tick of ticks) {
      const y = yFn(tick);
      el('line', {
        x1: layout.left,
        x2: layout.left + layout.plotW,
        y1: y,
        y2: y,
        class: 'grid-line',
      }, group);
    }
  }

  function drawYLabels(group, ticks, yFn, formatter, title) {
    group.replaceChildren();
    el('text', {
      x: layout.left,
      y: layout.top - 16,
      class: 'axis-title',
      'text-anchor': 'start',
    }, group).textContent = title;
    for (const tick of ticks) {
      const y = yFn(tick);
      el('text', {
        x: layout.left - 10,
        y: y + 4,
        class: 'axis-text',
        'text-anchor': 'end',
      }, group).textContent = formatter(tick);
    }
  }

  function buildHitLayer() {
    monthHit.replaceChildren();
    for (let month = 0; month < 12; month += 1) {
      const rect = el('rect', {
        x: layout.left + month * layout.band,
        y: layout.top,
        width: layout.band,
        height: layout.plotH,
        class: 'hit',
      }, monthHit);
      rect.dataset.month = String(month + 1);
    }
  }

  function drawXAxis() {
    axisX.replaceChildren();
    for (let month = 0; month < 12; month += 1) {
      el('text', {
        x: xForMonth(month),
        y: layout.top + layout.plotH + 19,
        class: 'month-label',
        'text-anchor': 'middle',
      }, axisX).textContent = layout.mobile ? String(month + 1) : `${month + 1}月`;
    }
    el('text', {
      x: layout.left + layout.plotW,
      y: layout.top + layout.plotH + 35,
      class: 'axis-title',
      'text-anchor': 'end',
    }, axisX).textContent = '月份';
  }

  const axisGroups = {
    absolute: { grid: gridAbsolute, labels: axisLabelsAbsolute },
    share: { grid: gridShare, labels: axisLabelsShare },
  };

  function setAxisInstant(axis) {
    for (const [name, groups] of Object.entries(axisGroups)) {
      const active = name === axis;
      groups.grid.classList.toggle('is-active', active);
      groups.labels.classList.remove('is-delayed');
      groups.labels.classList.toggle('is-active', active);
    }
  }

  function buildAxes() {
    const countTicks = ticksFor(TOTAL_MAX, 500);
    const shareTicks = ticksFor(SHARE_MAX, 25);
    drawGrid(gridAbsolute, countTicks, yForCount);
    drawYLabels(axisLabelsAbsolute, countTicks, yForCount, formatInt, '记录数（只）');
    drawGrid(gridShare, shareTicks, yForShare);
    drawYLabels(axisLabelsShare, shareTicks, yForShare, (value) => `${value}%`, '占比（%）');
    drawXAxis();
    setAxisInstant(axisForView(state.view));
  }

  function setAxisForView(previousView, nextView, animate) {
    const previousAxis = axisForView(previousView);
    const nextAxis = axisForView(nextView);
    if (previousAxis === nextAxis) {
      return;
    }
    if (motion.axisTimer) {
      clearTimeout(motion.axisTimer);
      motion.axisTimer = null;
    }
    for (const groups of Object.values(axisGroups)) {
      groups.labels.classList.remove('is-delayed');
    }
    if (!animate || isReduced()) {
      setAxisInstant(nextAxis);
      return;
    }
    const previous = axisGroups[previousAxis];
    const next = axisGroups[nextAxis];
    previous.labels.classList.remove('is-active');
    previous.grid.classList.remove('is-active');
    next.labels.classList.add('is-delayed');
    next.labels.classList.add('is-active');
    next.grid.classList.add('is-active');
    motion.axisTimer = setTimeout(() => {
      motion.axisTimer = null;
      for (const groups of Object.values(axisGroups)) {
        groups.labels.classList.remove('is-delayed');
      }
    }, 340);
  }

  /* ------------------------------------------------------------------ */
  /* Marks                                                              */
  /* ------------------------------------------------------------------ */

  function buildBars(layer, counts) {
    layer.replaceChildren();
    for (let month = 0; month < 12; month += 1) {
      const groupLeft = layout.left + month * layout.band + (layout.band - layout.groupW) / 2;
      for (let seriesIndex = 0; seriesIndex < SERIES.length; seriesIndex += 1) {
        const guild = SERIES[seriesIndex];
        const value = counts[guild][month];
        const y = yForCount(value);
        const height = Math.max(0, layout.baseline - y);
        const rect = el('rect', {
          x: groupLeft + seriesIndex * (layout.barW + layout.barGap),
          y,
          width: layout.barW,
          height,
          rx: Math.min(1.6, layout.barW / 2),
          ry: Math.min(1.6, layout.barW / 2),
          fill: COLORS[guild],
          class: 'bar',
        }, layer);
        rect.dataset.month = String(month + 1);
        rect.dataset.guild = guild;
        rect.dataset.value = String(value);
      }
    }
    layer.dataset.year = String(state.year);
  }

  function buildLines(layer, counts) {
    layer.replaceChildren();
    const pointRadius = layout.mobile ? 2.2 : 2.8;
    for (const guild of SERIES) {
      const points = [];
      for (let month = 0; month < 12; month += 1) {
        points.push([xForMonth(month), yForCount(counts[guild][month])]);
      }
      const d = points
        .map((point, index) => `${index === 0 ? 'M' : 'L'}${point[0].toFixed(2)},${point[1].toFixed(2)}`)
        .join(' ');
      const path = el('path', {
        d,
        stroke: COLORS[guild],
        class: 'line-path',
      }, layer);
      path.dataset.guild = guild;
    }
    for (const guild of SERIES) {
      for (let month = 0; month < 12; month += 1) {
        const circle = el('circle', {
          cx: xForMonth(month),
          cy: yForCount(counts[guild][month]),
          r: pointRadius,
          fill: COLORS[guild],
          class: 'line-point',
        }, layer);
        circle.dataset.month = String(month + 1);
        circle.dataset.guild = guild;
      }
    }
    for (const path of layer.querySelectorAll('.line-path')) {
      const len = path.getTotalLength();
      path.style.setProperty('--len', String(len));
      path.style.strokeDasharray = String(len);
    }
    layer.dataset.year = String(state.year);
  }

  function buildShare(layer, counts) {
    layer.replaceChildren();
    layer.style.transformOrigin = `0px ${layout.baseline}px`;
    const shares = [];
    for (let month = 0; month < 12; month += 1) {
      let total = 0;
      for (const guild of SERIES) {
        total += counts[guild][month];
      }
      const monthShares = {};
      let cumulative = 0;
      for (const guild of SERIES) {
        const share = total ? (counts[guild][month] / total) * 100 : 0;
        monthShares[guild] = { lower: cumulative, upper: cumulative + share };
        cumulative += share;
      }
      shares.push(monthShares);
    }
    for (const guild of SERIES) {
      const top = [];
      const bottom = [];
      for (let month = 0; month < 12; month += 1) {
        top.push([xForMonth(month), yForShare(shares[month][guild].upper)]);
        bottom.push([xForMonth(month), yForShare(shares[month][guild].lower)]);
      }
      let d = '';
      for (let month = 0; month < 12; month += 1) {
        d += `${month === 0 ? 'M' : 'L'}${top[month][0].toFixed(2)},${top[month][1].toFixed(2)} `;
      }
      for (let month = 11; month >= 0; month -= 1) {
        d += `L${bottom[month][0].toFixed(2)},${bottom[month][1].toFixed(2)} `;
      }
      d += 'Z';
      const path = el('path', {
        d,
        fill: COLORS[guild],
        stroke: '#FBF8F0',
        'stroke-width': 1.2,
        class: 'share-part',
      }, layer);
      path.dataset.guild = guild;
    }
    layer.dataset.year = String(state.year);
  }

  function buildLayer(view, counts) {
    if (view === 'bars') {
      buildBars(layers.bars, counts);
    } else if (view === 'lines') {
      buildLines(layers.lines, counts);
    } else {
      buildShare(layers.share, counts);
    }
  }

  function buildAllLayers() {
    const counts = rawCounts(state.year);
    buildLayer('bars', counts);
    buildLayer('lines', counts);
    buildLayer('share', counts);
  }

  /* ------------------------------------------------------------------ */
  /* Table, legend, titles                                              */
  /* ------------------------------------------------------------------ */

  function buildLegend() {
    legend.replaceChildren();
    for (const guild of SERIES) {
      const item = htmlEl('li', null, undefined, legend);
      const swatch = htmlEl('span', 'swatch', undefined, item);
      swatch.style.setProperty('--swatch', COLORS[guild]);
      htmlEl('span', 'legend-label', LABELS[guild].zh, item);
      htmlEl('span', 'legend-en', LABELS[guild].en, item);
    }
  }

  function buildTable() {
    tableBody.replaceChildren();
    for (const year of YEARS) {
      for (let month = 0; month < 12; month += 1) {
        const row = document.createElement('tr');
        row.dataset.year = String(year);
        row.dataset.month = String(month + 1);
        const head = document.createElement('th');
        head.scope = 'row';
        head.textContent = `${year}-${String(month + 1).padStart(2, '0')}`;
        row.appendChild(head);
        let total = 0;
        for (const guild of SERIES) {
          const value = countsByYear[year][guild][month];
          total += value;
          const cell = document.createElement('td');
          cell.textContent = formatInt(value);
          row.appendChild(cell);
        }
        const totalCell = document.createElement('td');
        totalCell.textContent = formatInt(total);
        row.appendChild(totalCell);
        tableBody.appendChild(row);
      }
    }
  }

  function updateTitles() {
    const share = state.view === 'share';
    chartTitle.textContent = `${state.year} 年 · ${share ? '群落构成' : '月度记录'}`;
    chartSubtitle.textContent = share
      ? '四类群的占比；每个月合计为 100%。'
      : '四类群的月度记录数；合计与占比见读数。';
    const peak = yearPeak(state.year);
    insight.textContent = `${state.year} 年合计 ${formatInt(yearTotal(state.year))} 只；${peak.month + 1} 月记录最多（${formatInt(peak.total)} 只）。`;
    chartShell.dataset.view = state.view;
    chartShell.dataset.year = String(state.year);
    svg.dataset.view = state.view;
    svg.dataset.year = String(state.year);
    for (const button of viewButtons) {
      button.setAttribute('aria-pressed', String(button.dataset.view === state.view));
    }
    for (const button of yearButtons) {
      button.setAttribute('aria-pressed', String(Number(button.dataset.year) === state.year));
    }
  }

  /* ------------------------------------------------------------------ */
  /* Readout / tooltip                                                  */
  /* ------------------------------------------------------------------ */

  function readoutText(monthIndex) {
    const month = monthIndex + 1;
    const total = monthTotal(state.year, monthIndex);
    const parts = SERIES.map((guild) => {
      return `${LABELS[guild].zh} ${formatInt(countsByYear[state.year][guild][monthIndex])} 只，占 ${monthShare(state.year, monthIndex, guild).toFixed(1)}%`;
    });
    return `${state.year} 年 ${month} 月，合计 ${formatInt(total)} 只。${parts.join('；')}。`;
  }

  function buildTooltipContent(monthIndex) {
    const month = monthIndex + 1;
    const total = monthTotal(state.year, monthIndex);
    chartTooltip.replaceChildren();
    const head = htmlEl('div', 'tt-head', undefined, chartTooltip);
    htmlEl('span', 'tt-month', `${state.year} 年 ${month} 月`, head);
    htmlEl('span', 'tt-total', `合计 ${formatInt(total)} 只`, head);
    const list = htmlEl('ul', 'tt-list', undefined, chartTooltip);
    for (const guild of SERIES) {
      const item = htmlEl('li', null, undefined, list);
      const dot = htmlEl('span', 'tt-dot', undefined, item);
      dot.style.setProperty('--dot', COLORS[guild]);
      htmlEl('span', 'tt-name', LABELS[guild].zh, item);
      htmlEl('span', 'tt-value', formatInt(countsByYear[state.year][guild][monthIndex]), item);
      htmlEl('span', 'tt-share', `${monthShare(state.year, monthIndex, guild).toFixed(1)}%`, item);
    }
  }

  function positionTooltip(monthIndex) {
    const shellWidth = chartShell.clientWidth;
    const shellHeight = chartShell.clientHeight;
    const width = chartTooltip.offsetWidth || 214;
    const height = chartTooltip.offsetHeight || 160;
    const x = xForMonth(monthIndex);
    const left = Math.min(Math.max(8, x - width / 2), Math.max(8, shellWidth - width - 8));
    const top = Math.min(Math.max(8, layout.top + 10), Math.max(8, shellHeight - height - 8));
    chartTooltip.style.left = `${left}px`;
    chartTooltip.style.top = `${top}px`;
  }

  function showTooltip(monthIndex, options) {
    const opts = options || {};
    if (!layout || monthIndex === null) {
      return;
    }
    buildTooltipContent(monthIndex);
    chartTooltip.classList.add('is-visible');
    chartTooltip.setAttribute('aria-hidden', 'false');
    positionTooltip(monthIndex);
    if (opts.announce !== false) {
      chartLive.textContent = readoutText(monthIndex);
    }
  }

  function hideTooltip() {
    chartTooltip.classList.remove('is-visible');
    chartTooltip.setAttribute('aria-hidden', 'true');
  }

  function updateHighlight(monthIndex) {
    if (monthIndex === null) {
      monthHighlight.classList.remove('is-visible');
      return;
    }
    monthHighlight.setAttribute('x', String(layout.left + monthIndex * layout.band));
    monthHighlight.setAttribute('y', String(layout.top));
    monthHighlight.setAttribute('width', String(layout.band));
    monthHighlight.setAttribute('height', String(layout.plotH));
    monthHighlight.classList.add('is-visible');
  }

  function setActiveMonth(monthIndex, options) {
    const opts = options || {};
    if (monthIndex === null) {
      state.activeMonth = null;
      updateHighlight(null);
      hideTooltip();
      if (opts.announce !== false) {
        chartLive.textContent = '读数已收起。';
      }
      return;
    }
    state.activeMonth = monthIndex;
    updateHighlight(monthIndex);
    showTooltip(monthIndex, opts);
  }

  /* ------------------------------------------------------------------ */
  /* Motion                                                             */
  /* ------------------------------------------------------------------ */

  function snapToState() {
    if (!layout) {
      return;
    }
    svg.classList.add('is-snapping');
    for (const [view, layer] of Object.entries(layers)) {
      layer.classList.remove('is-active', 'is-drawing', 'is-leaving');
      if (view === state.view) {
        layer.classList.add('is-active');
      }
    }
    const axis = axisForView(state.view);
    for (const [name, groups] of Object.entries(axisGroups)) {
      groups.grid.classList.toggle('is-active', name === axis);
      groups.labels.classList.remove('is-delayed');
      groups.labels.classList.toggle('is-active', name === axis);
    }
    // Force a style flush while transitions/animations are disabled.
    void svg.getBoundingClientRect();
    svg.classList.remove('is-snapping');
  }

  function finishYearTween() {
    if (!motion.yearAnim) {
      return;
    }
    if (motion.yearRaf) {
      cancelAnimationFrame(motion.yearRaf);
      motion.yearRaf = null;
    }
    const hadTooltip = motion.yearAnim.hadTooltip;
    motion.yearAnim = null;
    svg.classList.remove('is-tweening');
    buildAllLayers();
    snapToState();
    if (hadTooltip && state.activeMonth !== null) {
      showTooltip(state.activeMonth);
    }
  }

  function finishMotion() {
    if (motion.viewTimer) {
      clearTimeout(motion.viewTimer);
      motion.viewTimer = null;
    }
    if (motion.axisTimer) {
      clearTimeout(motion.axisTimer);
      motion.axisTimer = null;
    }
    finishYearTween();
    snapToState();
  }

  function animateView(previousView, nextView) {
    const previous = layers[previousView];
    const target = layers[nextView];
    if (!previous || !target) {
      snapToState();
      return;
    }
    target.classList.remove('is-active', 'is-leaving');
    target.classList.add('is-drawing');
    void target.getBoundingClientRect();
    target.classList.add('is-active');
    previous.classList.remove('is-active', 'is-drawing');
    previous.classList.add('is-leaving');
    motion.viewTimer = setTimeout(() => {
      motion.viewTimer = null;
      if (motion.axisTimer) {
        clearTimeout(motion.axisTimer);
        motion.axisTimer = null;
      }
      snapToState();
    }, 780);
  }

  function setView(nextView) {
    if (!ready || nextView === state.view) {
      return;
    }
    finishMotion();
    const previousView = state.view;
    state.view = nextView;
    buildAllLayers();
    updateTitles();
    setAxisForView(previousView, nextView, !isReduced());
    if (isReduced()) {
      snapToState();
    } else {
      animateView(previousView, nextView);
    }
  }

  function setYear(nextYear) {
    if (!ready || nextYear === state.year) {
      return;
    }
    finishMotion();
    const previousYear = state.year;
    state.year = nextYear;
    updateTitles();
    if (isReduced()) {
      buildAllLayers();
      snapToState();
      if (state.activeMonth !== null) {
        showTooltip(state.activeMonth);
      }
      return;
    }
    const hadTooltip = state.activeMonth !== null;
    if (state.activeMonth !== null) {
      hideTooltip();
    }
    svg.classList.add('is-tweening');
    buildLayer(state.view, rawCounts(previousYear));
    const from = rawCounts(previousYear);
    const to = rawCounts(nextYear);
    const start = performance.now();
    motion.yearAnim = { hadTooltip, view: state.view };
    const tick = (now) => {
      if (!motion.yearAnim) {
        return;
      }
      const progress = Math.min(1, (now - start) / 480);
      const eased = easeOutCubic(progress);
      buildLayer(state.view, interpolateCounts(from, to, eased));
      if (progress < 1) {
        motion.yearRaf = requestAnimationFrame(tick);
      } else {
        motion.yearRaf = null;
        finishYearTween();
      }
    };
    motion.yearRaf = requestAnimationFrame(tick);
  }

  /* ------------------------------------------------------------------ */
  /* Events                                                             */
  /* ------------------------------------------------------------------ */

  function handlePointerMonth(event) {
    const target = event.target.closest('[data-month]');
    if (!target) {
      return;
    }
    setActiveMonth(Number(target.dataset.month) - 1);
  }

  function handlePointerLeave() {
    if (!state.pinned && state.activeMonth !== null) {
      setActiveMonth(null);
    }
  }

  function handleKeydown(event) {
    if (event.altKey || event.ctrlKey || event.metaKey) {
      return;
    }
    const keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End', 'Escape'];
    if (!keys.includes(event.key)) {
      return;
    }
    event.preventDefault();
    if (event.key === 'Escape') {
      state.pinned = false;
      setActiveMonth(null);
      return;
    }
    state.pinned = true;
    let next = state.activeMonth === null ? 0 : state.activeMonth;
    if (event.key === 'ArrowLeft') {
      next = (next + 11) % 12;
    } else if (event.key === 'ArrowRight') {
      next = (next + 1) % 12;
    } else if (event.key === 'Home') {
      next = 0;
    } else if (event.key === 'End') {
      next = 11;
    }
    setActiveMonth(next);
  }

  function handleFocus() {
    state.pinned = true;
    if (state.activeMonth === null) {
      setActiveMonth(0);
    }
  }

  function handleResize() {
    if (motion.resizeRaf) {
      return;
    }
    motion.resizeRaf = requestAnimationFrame(() => {
      motion.resizeRaf = null;
      if (!ready) {
        return;
      }
      const previous = layout;
      finishMotion();
      const measured = measure();
      if (!previous || measured.changed) {
        buildAxes();
        buildAllLayers();
        buildHitLayer();
        updateTitles();
        snapToState();
        if (state.activeMonth !== null) {
          showTooltip(state.activeMonth, { announce: false });
        }
      }
    });
  }

  function handleReducedMotionChange() {
    if (!ready) {
      return;
    }
    finishMotion();
    snapToState();
  }

  function init() {
    buildLegend();
    buildTable();
    measure();
    buildAxes();
    buildAllLayers();
    buildHitLayer();
    updateTitles();
    snapToState();
    for (const button of viewButtons) {
      button.addEventListener('click', () => setView(button.dataset.view));
    }
    for (const button of yearButtons) {
      button.addEventListener('click', () => setYear(Number(button.dataset.year)));
    }
    monthHit.addEventListener('pointerover', handlePointerMonth);
    monthHit.addEventListener('pointerdown', (event) => {
      state.pinned = true;
      handlePointerMonth(event);
      if (state.activeMonth !== null) {
        chartShell.focus({ preventScroll: true });
      }
    });
    chartShell.addEventListener('pointerleave', handlePointerLeave);
    chartShell.addEventListener('focus', handleFocus);
    chartShell.addEventListener('keydown', handleKeydown);
    if (typeof ResizeObserver !== 'undefined') {
      motion.resizeObserver = new ResizeObserver(handleResize);
      motion.resizeObserver.observe(chartShell);
    }
    reduceQuery.addEventListener('change', handleReducedMotionChange);
    ready = true;
    document.documentElement.dataset.appReady = 'true';
  }

  init();
})();
