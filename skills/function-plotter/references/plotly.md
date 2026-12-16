# Plotly：曲面与导出

执行 `python scripts/surface.py 新目录 --radius 2`。NumPy `meshgrid` 构造 101×101 采样，`go.Surface` 的 z 行对应 y、列对应 x；非对称函数用已知点核对，防止转置。`contours_z` 设置等高线间隔及底面投影；色条标 z。`scene.camera.eye` 调相机，`aspectmode='data'` 适合等单位长度。演示脚本为便于看形状压缩了 z 轴，三轴刻度保留真实数值，不能从屏幕量斜率。

`write_html(include_plotlyjs=True)` 生成离线页面，`write_json` 保留图形数据。`write_image` 依赖 Kaleido 与 Chrome；静态图丢失悬停、旋转。WebGL 曲面在 SVG 中嵌位图，出版优先高分辨率 PNG 或另用二维等高线矢量图。空白时检查浏览器 WebGL 和硬件环境。改函数要同步改标题、采样、数值断言、色标和等高线。

[Python 入口](https://plotly.com/python/) · [曲面示例](https://plotly.com/python/3d-surface-plots/) · [静态导出](https://plotly.com/python/static-image-export/)
