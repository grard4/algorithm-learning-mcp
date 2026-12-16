# 输出媒介与画面层次

优先保留可重渲染的场景。白底深色文字，主体蓝色、变量橙红、辅助量青绿；用虚实线、点形和标签冗余编码。标题、公式放顶部，图居中，底部留读数。需要印刷时 `plate.py` 用 Matplotlib 数学文本与矢量路径输出 SVG，公式呈轮廓，编辑数学内容应改 Python。

- 主动拖动：JSXGraph 用 `initBoard`、`board.create('slider',...)` 和函数回调。要原生工程则用 GeoGebra Classic 的 Slider、setValue 和 getBase64。普通交互不必渲染数百帧。
- 三维讲解可在 `ThreeDScene` 中配 `ThreeDAxes` 和 `Surface(lambda u,v: axes.c2p(u,v,u*u+v*v),u_range=[-2,2],v_range=[-2,2])`，用 `set_camera_orientation` 固定初视角，屏幕文字用 `add_fixed_in_frame_mobjects`。向量箭头先将首末点变换到同一坐标系。检查从顶视和侧视得到的截线。此为官方接口配方，未在本例渲染。
- 需要观众自行旋转时，Plotly 的 `go.Surface` 和 `write_html(include_plotlyjs=True)` 更轻便；打印时注意 WebGL 的 SVG 可能含位图。外部工具为可选路径，不是 film.py 的依赖。

[Manim Surface](https://docs.manim.community/en/stable/reference/manim.mobject.three_d.three_dimensions.Surface.html) · [Plotly](https://plotly.com/python/3d-surface-plots/) · [JSXGraph](https://jsxgraph.org/docs/) · [GeoGebra](https://geogebra.github.io/docs/reference/en/GeoGebra_Apps_API/)
