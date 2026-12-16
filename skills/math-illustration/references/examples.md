# 可执行案例

`python scripts/film.py parabola out/demo --gif`。换场景名或用 `all` 批处理。产物 `movie.mp4`、可选 `movie.gif`、`start.png`、`poster.png`、`end.png`、`formula.svg`、`film.py`、`render.json`。源码可直接重跑到另一个新目录。视频 1280×720、24 fps；GIF 为 800×450 预览。

| 名称 | 分镜 | 应验算 |
|---|---|---|
| rotate | 绕原点从 0° 经 90° 到 180° | 末点坐标取反，边长不变 |
| parabola | a 从 0.4 到 2、0、−1.4 | (±1,a) 在曲线上；零时为 x 轴 |
| derivative | h 从 1.1 趋于 0 | 割线斜率 2+h，切线斜率 2 |
| integral | b 从 0.25 经 1 到 2 | 面积 b³/3，末值 8/3 |
| circle | 参数从 0 到 2π | x²+y²=4，闭合于 (2,0) |

`python scripts/plate.py out/static --at 1` 另生成完整 SVG、1920×1440 PNG 和脚本。切点横坐标限定在 [−1.8,1.8]。更换函数时同步更新导数、公式和测试。
