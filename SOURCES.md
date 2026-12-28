# 来源、制作方式与授权

本包是 ClawHunt #12250（子项 #03239）的一道「图表切换过渡 · Visual Coding SVG 与动画 · 中等」题。以下说明覆盖题面、输入、参考实现、验收表、测试与证据。

## 1. 作品与场景来源

- **题目、场景、虚构机构、地点、人设与三轮委托**：全部为本单原创编写。场景「苔湾湿地志愿者协会」、地点「苔湾湿地」、监测项目与年份数据均为虚构，不对应真实保护区、客户、项目或调查。
- **需求叙事**：以真实项目中常见的「先做柱/线，再补年份与构成，最后补展览屏、键盘、无障碍与离线」三轮演进方式组织；这是为出题而写的合成委托，不是对真实委托的脱敏。
- **来源路径说明**：本件不是「真实委托脱敏」，也不是「由设计师、前端工程师等从业者按真实项目制作」。本件不宣称满足该两条来源路径；是否接受这种来源，由买方按其验收口径判断。中标或交付本身不构成对该路径的确认或豁免。
- **参考成品与测试**：原生 HTML/CSS/JavaScript + SVG，参考实现、独立 oracle、Playwright 检查、变异体与截图均为本单原创制作；没有复制其他订单的代码、数据或题面。

## 2. 数据来源

- `input/observations.csv` 是 96 行合成数据（2 年 × 12 月 × 4 个类群），由 `input/generate.py` 使用 Python 标准库与固定种子 `20250318` 生成。无真实数据、无真实生产记录、无个人信息、无账号、无凭证、无第三方数据。
- 2023 合计 22,015，2024 合计 22,993；2024-05 合计 2,484；2024-10 涉禽占比 40.3%；2024-07 鸣禽占比 61.2%；2023-01 游禽占比 81.0%。这些都是为本题设计的可复算锚点。
- CSV 当前 SHA-256：`21525426f2c2460a06799b79a2baaa39c54913e42cab29c71f057a331d3e8b93`。`tools/sync_data.py` 从 CSV 生成 `reference/data.js`；`tests/test_visual.py` 验证两者逐行一致；`identify.py` 固化题面、CSV 与联合指纹。
- 数据可视为可训练、可评测、可改写的合成数据集；许可见下。

## 3. 设计素材

- `input/design-tokens.json` 的颜色、字体分工、轴域与运动参数，`input/wireframe.svg` 的桌面/手机线框，均为本单原创。
- 参考实现只使用系统字体栈，不携带字体文件；所有图形由代码绘制；没有外部图片、图标集、地图、纹理、音视频或 CDN 资源。
- 图表视觉只使用 tokens 中的色值，参考实现不引入第三方图表/动画库（无 D3、Chart.js 等）。

## 4. 制作方式与人员披露

- 本包由 AI 辅助制作（DeepSeek Harness），开发过程使用自动化测试、截图与独立复算。没有真实客户委托，没有脱敏的真实项目，没有真人设计师/前端工程师署名、评审或背书；验收 rubric 也不声称由相关从业者设计。
- 本包不冒充真实项目案例、个人履历或客户验收结果；不编造作者、机构、资质、授权或豁免。
- 若买方需要真人从业者评审、真实项目来源或真人署名，本包不提供这些内容；应由买方另行安排，不应视为已包含。

## 5. 许可与权利范围

- **代码**（`reference/`、`tests/`、`tools/`、`scripts/`、`identify.py`、`input/generate.py`、`tests/mutants.py`）：MIT License，见 `LICENSE`。
- **文档、题面、数据、设计 tokens、线框、rubric、证据**：Creative Commons Attribution 4.0 International（CC BY 4.0），见 `LICENSE-DOCS.md`。
- `input/generate.py`、`tools/`、`tests/`、`scripts/` 与参考实现属于代码，只按 MIT 许可，不重复列入 CC BY 文档范围。
- 两项许可均允许复制、再分发、AI 模型训练与评测、改写加工及基于加工结果继续使用；要求保留版权/许可声明与适当署名（代码保留 MIT 声明，文档/数据保留 CC BY 署名）。许可为非独占。
- 本包在正式交付时按上述许可提供；不要求买方另行取得口头或书面豁免。代码、文档、数据中不包含需要第三方授权的素材。
- **测试工具**：pytest、Playwright、Chromium 等仅在验收/测试环境使用，不随本包再分发；其自身许可由各自项目提供。参考成品运行时不需要这些工具。
- **不包含**：与本题目无关的制作记录、其他订单内容、任何真实客户或个人信息、账号凭证、第三方购买素材。

## 6. 可追溯与复核

| 对象 | 追溯方式 |
| --- | --- |
| 数据 | `input/generate.py` 固定种子；`input/README.md` 口径；CSV SHA-256；`tests/oracle.py` 独立复算 |
| 参考数据 | `tools/sync_data.py` 从 CSV 重建 `reference/data.js`；`tests/test_package.py` 逐行比对 |
| 题面 | `brief.md` 三轮演进与最终口径；`identify.py` 输出 SHA-256 |
| 设计 | `input/design-tokens.json`、`input/wireframe.svg`；参考实现使用 tokens |
| 验收 | `rubric.md` 28 条；`tests/test_visual.py` / `tests/test_package.py`；`tests/oracle.py` |
| 证据 | `evidence/tests.txt`、`oracle.txt`、`wide.png`、`mobile.png`、`transition-strip.png`、`mutants.txt`、`clean-run.txt`、`identify.txt`、`cross-check.txt` |
| 去重 | `identify.py` 的 brief/CSV/联合指纹；`tests/cross_check.py` 对可访问题包逐文件哈希 |

`tests/cross_check.py` 的比对范围只包括命令中传入且本机可访问的题包目录；结果记录在 `evidence/cross-check.txt`。未访问的题包不会被写成已核对。

## 7. 已知边界

- 主要验证环境为 Chromium 151（Playwright）；390×844 是视口模拟，不是实体手机。未承诺 WebKit/Safari、真机、低端设备帧率基准。
- 不包含真实调查、后端、CMS、账号、数据上传或长期存储。
- 这是供出题/训练/评测使用的题包，不是可直接上线的业务应用；数据与机构均为虚构。

## 8. 引用

题面、数据与参考实现为本单原创。团队公开历史题包只作为方法论参考，不复制其场景、数据或代码：Voice Dashboard（ClawHunt #10718）和 Eaves Post（ClawHunt #9836）。它们的验收状态与可引用范围以各自公开仓库为准。

## 9. 交付范围与公开状态

本题包以公开仓库交付，可直接浏览或下载，无需向平台申请访问。公开由仓库所有者明确要求；未取得买方对公开的书面确认，本说明不表示买方作出确认或豁免。公开内容限于题面、合成输入、参考实现、评分表、测试及验证证据。代码与测试采用 MIT 许可，文档与数据采用 CC BY 4.0 许可。
