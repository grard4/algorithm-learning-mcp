# 渲染、检查与交付

运行环境：Python 3.11+，原生 Graphviz `dot` 优先，Windows 另查标准安装目录。`--wasm` 强制使用随附 Viz.js；无原生引擎时自动使用这个后端。备用渲染与 `--html` 需 Node.js 18+。`--png` 需原生引擎。生成后的 HTML 可直接离线打开。

| 文件 | 检查 |
|---|---|
| `graph.json`、`graph.dot`、`graph.svg` | 完整点边、箭头、中文、权值、重边。脚本检查 SVG 结构和 ID，不证明视觉无重叠 |
| `result.svg`、`result.dot` | 结果和可修改源码。灰蓝为背景，深青粗线或填色为已选，橙色为当前对象。SCC 点色和割边另按专题说明 |
| `step-*.svg`、`steps.txt`、`run.json` | 对照步骤、状态、来源和警告。静态帧共用基图坐标；重新排版 DOT 或另渲染 PNG 时几何可能不同 |
| `index.html` | 单文件，支持查找、拖动、复位、键盘左右、播放、按步前后跳和主图 PNG。导出前清除临时搜索选中 |
| `condensation.*`、`residual.*` | 派生图另交；残量静态图单独布局，交互页并列同点位 |

中文优先使用原生 Graphviz 和本机中文字体。备用后端可能警告字体测宽，若未能核实显示需说明。源文件和图以相对路径配套保存；过密时拆成标明范围的局部视图。没有原生引擎也没有 Node 时先说明依赖，不能将未渲染的 DOT 当成图片。要求 `.drawio` 或 TikZ 时交给可用的专用工具，另验重边和端点；不要假称此脚本直接支持这些格式。

依赖随 `assets/` 固定：NetworkX 3.5 原始 wheel（许可在包内）、Cytoscape.js 3.34.2、Viz.js 3.32.0（包括 Graphviz 和 Expat），以及 [cheneeheng 的原始边表转换器](https://github.com/cheneeheng/agent-skills/blob/9ea1e4b17a61dfc47e91265b39354b1bb42456f1/plugins/ceh-web-frontend/skills/visualize-graph-cytoscape/scripts/to-elements.js)。保留各自许可。只使用显式点表和 `fromEdgeList`，不调用其矩阵入口。
