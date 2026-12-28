# 参考成品

本目录是「苔湾湿地候鸟月报」的参考实现：一张零依赖、可离线打开、可交互的 SVG 图表。它同时是原始需求实现与验收对照，不是业务系统。

## 运行

不需要构建、不需要 `npm install`、不需要联网。

```sh
# 方式 A：在文件管理器中双击 index.html，或从包根起静态服务：
python -m http.server 8043 --bind 127.0.0.1
# 浏览器访问 http://127.0.0.1:8043/reference/
```

`reference/` 需要与 `input/observations.csv` 的数值保持一致；`data.js` 是由 `tools/sync_data.py` 从 CSV 生成的内联数据，用于在 `file://` 下避免 fetch/CORS。若更换数据，请先运行：

```sh
python input/generate.py
python tools/sync_data.py
```

## 操作

- 顶部：`柱状 / 折线 / 构成` 三视图；`2023 / 2024` 年份。
- 图表：悬停或点按月份显示读数；聚焦图表后 `←/→` 逐月、`Home/End` 到首末、`Esc` 收起。点按或键盘选中的月份会在视图/年份切换后保留。
- 读数：年份、月份、四类群计数与占比、合计；`aria-live="polite"` 同步播报。
- 数据表：底部展开，24 行（两年 × 12 个月），在卡片内滚动。
- 默认：2024 年、柱状、无选中月份；刷新回默认。

## 设计与实现要点

- 共享数据模型：同一套 `countsByYear` 驱动三个视图；绝对数视图使用固定 0–3000 y 轴，构成视图使用固定 0–100% y 轴。
- 柱：分组、自基线生长；线：路径与节点；构成：四段 100% 堆叠带。
- 视图切换：旧层退场、新层进场；柱/面积从基线伸缩，折线描边；y 轴标签在两组之间顺序切换，避免标签重叠；年份切换用逐帧数据补间。
- 打断：新点击取消旧过渡并以最后一次为准；过渡结束清理类与定时器；最后状态在 900ms 内稳定。
- 减弱动效：`prefers-reduced-motion: reduce` 下直接到终态；JS 与 CSS 双重遵守。
- 响应式：`ResizeObserver` 按容器宽度重新计算 viewBox、边距、柱宽与月份标签；390px 是重排而不是等比缩小。
- 无外部请求：没有字体文件、图片、CDN、埋点、图表库、`fetch`、本地存储或 cookie。

## 文件

- `index.html`：语义结构、控件、图表壳、数据表入口。
- `styles.css`：tokens、响应式、过渡/动画、焦点、reduced-motion。
- `data.js`：`tools/sync_data.py` 从 CSV 生成；不要手改。
- `app.js`：数据、布局、轴、图形、过渡、读数、键盘、表格。

## 检查

日常回归（需要 pytest、Playwright 与 Chromium；它们是测试工具，不随参考包再分发）：

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -q
```

完整证据与结果见包根 `evidence/`。参考实现运行时只需要现代浏览器（主验 Chromium）；没有 WebKit/Safari 与真机矩阵。数据为虚构合成，不含真实调查、个人数据或第三方素材。
