---
name: math-illustration
description: 制作数学动画、动态演示、二次函数参数 a 变化、三角形旋转、割线趋近切线、积分面积、点沿曲线运动、数学定理演示或公式与图形结合的精排插图，输出 Manim 场景、MP4、GIF、PNG 或 SVG。只要求普通函数图或拖动几何时另选。
---

# 数学插图与动画

1. 读 [分镜工作流](references/animation-workflows.md) 确定数学命题、受控参数、初末状态、临界帧和时长。保持画面中同一对象的颜色及比例稳定。
2. 视频与复杂插图首选 [Manim](references/manim.md)；只要整页矢量插图用 `scripts/plate.py`。纯交互与三维替代见 [可视化原则](references/mathematical-visualization.md)。
3. `python scripts/film.py parabola 新目录 --gif` 可演示二次项系数变化。新题在项目内改 Python 场景副本；文字、公式、点和辅助线共用参数。先低成本渲染检查，再出成品。
4. 核查公式成立范围和不变量；解码并看首、中、末与临界帧，检查遮挡、突跳、字体、时长。区分公式 SVG、整图 SVG 与视频帧。保留可重渲染源码。

## 执行环境与交付

路径相对于这份 SKILL.md。用本机 `$env:LOCALAPPDATA\Programs\codex-math-v1\Scripts\python.exe`（PowerShell 用 `&` 加带引号的路径）；若无，使用 Python 3.12 独立环境按 `requirements.txt` 安装。下文 `python` 代表该解释器。先读 [示例与命令](references/examples.md)。把脚本路径解析为绝对路径，输出到当前项目全新的目录。新题只在项目内改模板副本，保留生成脚本、参数、图像与验收结果，不改已安装技能。

实际生成并检查文件。交付可点击的图和源文件，简述验证过的条件、误差与待确认项；失败时说明具体缺口，不拿近似、示例或模拟触发冒充结果。
