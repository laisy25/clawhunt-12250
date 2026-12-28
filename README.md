# 苔湾湿地候鸟月报

**交付仓库（默认私有；公开需买方书面确认）**：https://github.com/laisy25/clawhunt-12250

> Visual Coding 创意编程题 · 场景「图表切换过渡」· SVG 与动画 · 中等
> ClawHunt #12250 / 客户子项 #03239。**一个目录一道题；本包不是业务系统。**

**一句话选题**：同一份 2023–2024 四类候鸟的月度合成计数，在分组柱、折线、100% 堆叠面积三个视图间做连续、可打断的 SVG 过渡；支持年份切换、指针/键盘逐月读数、减弱动效、390px 窄屏与数据表。难点在共享数据模型、三种几何形态、两套 y 尺度的同步过渡，以及快速连点/无障碍，不在堆页面。

## 四部分（同一仓库）

| 部分 | 位置 | 内容 |
| --- | --- | --- |
| 原始需求 | `brief.md` | 虚构委托「苔湾湿地志愿者协会」三轮演进：柱/线 → 2024 与构成 → 展陈屏、键盘、减弱动效、离线与数据表；含最终口径 |
| 输入素材 | `input/` | `observations.csv`（96 行合成数据）、`generate.py`（固定种子 20250318）、`README.md`（口径/锚点）、`design-tokens.json`、`wireframe.svg`（线框，非成品） |
| 参考成品 | `reference/` | 零依赖原生 HTML/CSS/JS+SVG；`index.html`、`styles.css`、`app.js`、`data.js`（由 CSV 生成）、`README.md`（运行/构建/行为） |
| 验收 rubric | `rubric.md` | 28 条是/否：视觉 V1–V7、功能 F1–F10、定量 Q1–Q8、来源 S1–S3；每条含是条件、检查动作、反例 |

另有：`tests/`（独立 Python 复算、Playwright/Chromium 检查、6 个语义变异体、跨包哈希对比）、`scripts/clean_run.py`（临时目录按 `file://` 与 `http://` 复跑）、`SOURCES.md`、`LICENSE`（MIT）、`LICENSE-DOCS.md`（CC BY 4.0）、`identify.py` 与 `evidence/`。

## 30 秒启动

```sh
# 方式 A：双击 reference/index.html
# 方式 B：在包根起本地静态服务
python -m http.server 8043 --bind 127.0.0.1
# 访问 http://127.0.0.1:8043/reference/
```

参考成品运行时不需要安装、构建、联网或后端；只需要现代浏览器。数据 `reference/data.js` 从 `input/observations.csv` 生成，用于 `file://` 下避免 fetch/CORS。

## 参考成品行为

- 默认 2024 年、柱状、无选中月；切换视图后标题、副标题、图例、轴、按钮与读数同步。
- 悬停/点按月份或聚焦图表后用 `←/→`、`Home/End` 查看读数；`Esc` 收起；点按或键盘选中的月份在视图/年份切换后保留；刷新回到默认。
- 视图 720ms、年份 480ms、读数提示 120ms；旧层退场/新层进场；柱/面积从基线伸缩、折线描边；年份切换为数据补间；快速连点以最后一次为准；减弱动效下直接到终态。
- 读数含年份、月份、四类群计数与占比、合计；`aria-live="polite"` 同步；数据表 24 行，在卡片内滚动。
- 无外部请求、无图表库、无 localStorage/cookie/埋点；系统字体；所有图形由代码或输入文件产生。

## 关键数据锚点

| 断言 | 值 |
| --- | --- |
| CSV 行数 / 年月组 / 类群 | 96 / 24 / 4 |
| 2023 / 2024 合计 | 22,015 / 22,993 |
| 2024-05 合计 / 涉禽 | 2,484 / 1,104 |
| 2024-07 鸣禽占比 | 61.2% |
| 2024-10 涉禽占比 | 40.3% |
| 2023-01 游禽占比 | 81.0% |
| CSV SHA-256 | `21525426f2c2460a06799b79a2baaa39c54913e42cab29c71f057a331d3e8b93` |

CSV 为全虚构合成，不含真实生产数据、个人隐私、有效凭证或第三方素材。

## 检查与证据

```sh
python input/generate.py          # 重建 CSV
python tools/sync_data.py         # 重建 reference/data.js
python -m pytest -q               # 独立复算 + Chromium 端到端
python tests/mutants.py           # 6 个语义变异体
python scripts/clean_run.py       # 干净临时目录 file:// / http://
python identify.py                # 指纹
```

`pytest` 需要 Python 3.10+、`requirements.txt` 中的 pytest/Playwright 与 Chromium。证据：`evidence/tests.txt`、`evidence/oracle.txt`、`evidence/wide.png`、`evidence/mobile.png`、`evidence/transition-strip.png`、`evidence/mutants.txt`、`evidence/clean-run.txt`、`evidence/identify.txt`、`evidence/cross-check.txt`。

## 来源、许可与边界

- **来源披露**：本包题面、虚构机构/地点、数据、设计、参考实现、rubric 与测试均为本单原创合成；制作方式为 AI 辅助（DeepSeek），无真实客户委托、无脱敏真实项目、无真人设计师/工程师署名或评审。本件**不是**「真实委托脱敏」或「从业者按真实项目制作」；不宣称满足该两条来源路径，相关验收口径由买方判断。详见 `SOURCES.md`。
- **许可**：代码/测试 MIT（`LICENSE`）；文档、题面、合成数据、设计 tokens/线框、rubric、证据 CC BY 4.0（`LICENSE-DOCS.md`）。两项许可覆盖复制、再分发、AI 模型训练与评测、改写加工；非独占；随本包交付生效。
- **第三方**：无外部字体、图片、CDN、图表库或追踪；pytest/Playwright/Chromium 仅是验收工具，不随包再分发。系统字体由浏览器渲染。
- **边界**：主验 Chromium，390×844 为视口模拟，不是真机；未承诺 WebKit/Safari、低端设备帧率基准、后端/CMS/账号。它是供出题、训练与评测的题包。
- **来源路径未确认**：本包没有真实委托、真人署名或从业者评审；若买方的验收必须依赖这些，本包不满足，应由买方按自身规则处理。中标/交付不自动构成确认。

## 交付范围与公开状态

- 本包按**私有仓库/打包**形式交付；**在买方书面确认前不公开**。仓库当前为私有。
- 本次交付前，题包曾在当前仓库及更早的交付仓库上处于公开状态；两处现均已恢复私有。本次及此前公开产生的第三方缓存、克隆或镜像无法保证全部撤回；这些外部副本的后续处置由买方决定。公开期间未加入真实客户数据、个人隐私、账号凭证或第三方素材。
- 本文不表示买方曾同意公开；私有仓库访问需由双方另行安排。如买方书面同意公开，公开范围仅限本题包本身（题面、输入、参考实现、rubric、测试与证据），并按 MIT/CC BY 4.0 提供。

## 相关团队公开题包（方法参考，不复制内容）

- Voice Dashboard（数据看板题包，ClawHunt #10718）：https://github.com/laisy25/clawhunt-10718-voice-dashboard
- Eaves Post（网页游戏题包，ClawHunt #9836）：https://github.com/laisy25/clawhunt-9836-eaves-post

两个仓库均为团队 AI 辅助制作、已提交但验收状态未核实的公开题包；本包只参考其「四部分同仓 + 独立复算 + 可复现证据」的组织方法。
