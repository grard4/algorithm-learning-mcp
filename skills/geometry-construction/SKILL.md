---
name: geometry-construction
description: 绘制或还原平面几何图、几何题截图、三角形 ABC、三条高线与垂心 H、圆与切线、四边形辅助线、角度和长度标注、可拖动的尺规构造或 GGB 工程。适用于 JSXGraph、GeoGebra、Desmos Geometry、CindyJS。纯函数图、网络图及时间轴动画另选。
---

# 平面几何构造

1. 依据 [构造工作流](references/geometry-workflows.md) 列出题设、待证目标、自由点、依赖和歧义。缺少尺寸可选一般位置，注明示例。截图不能推出等长或平行。
2. 默认用 [JSXGraph](references/jsxgraph.md) 制作等比例离线 HTML、SVG、PNG。要 GGB 用 [GeoGebra](references/geogebra.md)；指定 [Desmos Geometry](references/desmos-geometry.md) 时确认可用的授权和状态；已有 CindyScript 或要画轨迹时读 [CindyJS](references/cindyjs.md)。
3. 按依赖顺序构造。主轮廓深色、辅助线虚线、特征点对比色。分别处理直线、射线、线段、延长线与标记。
4. 垂心题直接运行 `python scripts/draw.py altitudes 新目录`。新题从 `assets/custom.js` 改构造和 `verify()`；交付前检查不共线、点在线上、点积、等长或切触，移动自由点复核，再检查文字、边界和角标。

## 执行环境与交付

路径相对于这份 SKILL.md。用本机 `$env:LOCALAPPDATA\Programs\codex-math-v1\Scripts\python.exe`（PowerShell 用 `&` 加带引号的路径）；若无，使用 Python 3.12 独立环境按 `requirements.txt` 安装。下文 `python` 代表该解释器。先读 [示例与命令](references/examples.md)。把脚本路径解析为绝对路径，输出到当前项目全新的目录。新题只在项目内改模板副本，保留生成脚本、参数、图像与验收结果，不改已安装技能。

实际生成并检查文件。交付可点击的图和源文件，简述验证过的条件、误差与待确认项；失败时说明具体缺口，不拿近似、示例或模拟触发冒充结果。
