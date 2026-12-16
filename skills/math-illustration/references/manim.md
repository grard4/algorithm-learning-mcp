# Manim Community 场景与导出

使用 Python 的 `manim`（本包测试 0.22.1）。复制 `scripts/film.py`，扩展 CASES 和 `scene_for` 中分支，注意在最终 else 前插入并同步文字。`Scene.construct` 里先建静态 Axes，`ax.c2p(x,y)` 转场景坐标，`ax.plot` 画函数。点、线、箭头、圆、多边形使用 `Dot`、`Line`、`Arrow`、`Circle`、`Polygon`。旋转明确 `about_point`；需要保留原图时复制对象。坐标轴单位不等时用曲线参数化数学圆，不能直接用屏幕半径。

`ValueTracker` 保存参数，`always_redraw(lambda:...)` 让数字与几何由同一值更新。`self.play` 控制时长和速率，匀速运动用 linear，讲解强调停顿用 smooth 和 wait。`MoveAlongPath` 可沿现有路径移动，不保证数学参数匀速，需匀速参数时直接按 t 算点。

文字用 `Text(...,font='Microsoft YaHei')`，异机换可用中文字体。示例通过 Matplotlib mathtext 生成独立 SVG 后 `SVGMobject` 载入，无需系统 LaTeX。它不是完整 LaTeX；复杂公式另配 TeX 与 dvisvgm，再用 `MathTex`。MathTex、三维模板未在本机实跑。不要把中文交给默认 mathtext 处理。

脚本使用临时媒体目录渲染 MP4，PyAV 实际解码抓关键帧，imageio-ffmpeg 做调色板 GIF。修改尺寸时同时核对 `tempconfig` 的分辨率、帧率和画面比例。独立顶层场景可用 `python -m manim -qh scene.py MyScene`，最后一帧加 `-s`；本包动态生成类需直接运行 film.py。要纯矢量整图用 plate.py。每一帧均需源图元可矢量化时，不要把视频包装成 SVG。

[官网](https://www.manim.community/) · [教程](https://docs.manim.community/en/stable/tutorials/quickstart.html) · [文字](https://docs.manim.community/en/stable/guides/using_text.html) · [源码](https://github.com/ManimCommunity/manim)
