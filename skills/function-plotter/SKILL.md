---
name: function-plotter
description: 绘制函数图像、同一坐标系多条曲线、交点、零点、极值、切线、渐近线、分段函数、隐函数、参数方程、极坐标、圆锥曲线、向量场、等高线和三维曲面。适合静态或交互画板，不用于制作视频。
---

# 函数与曲面绘图

1. 读 [函数与解析几何](references/function-types.md)，确认括号、单位、定义域、开闭端、奇点与所需标注。先算后画；范围既覆盖关键点又留出标签空间。
2. 默认 [JSXGraph](references/jsxgraph.md) 离线输出 SVG、PNG、HTML；空间问题读 [三维建模](references/3d-plotting.md) 与 [Plotly](references/plotly.md)。若要表达式面板、回归或原生工程，再看 [Desmos](references/desmos.md)、[GeoGebra](references/geogebra.md)。必要时用本地符号运算或获准的 WolframAlpha 交叉验证。
3. 抛物线和直线的交点用 `python scripts/draw.py intersections 新目录`。其他式子改项目内 `assets/custom.js` 副本或生成新场景。禁止直接执行用户输入的代码。按定义域拆支，曲线、网格、标注分层。
4. 独立代入交点与边界值，分辨重根、无解和近似解。检查刻度、等比例、渐近线和端点；三维检查采样、极值、相机、色条以及图中是否嵌入位图。

## 执行环境与交付

路径相对于这份 SKILL.md。用本机 `$env:LOCALAPPDATA\Programs\codex-math-v1\Scripts\python.exe`（PowerShell 用 `&` 加带引号的路径）；若无，使用 Python 3.12 独立环境按 `requirements.txt` 安装。下文 `python` 代表该解释器。先读 [示例与命令](references/examples.md)。把脚本路径解析为绝对路径，输出到当前项目全新的目录。新题只在项目内改模板副本，保留生成脚本、参数、图像与验收结果，不改已安装技能。

实际生成并检查文件。交付可点击的图和源文件，简述验证过的条件、误差与待确认项；失败时说明具体缺口，不拿近似、示例或模拟触发冒充结果。
