# 场景索引

`python scripts/draw.py intersections out/cross`。输出离线 `index.html` 与 JS、`figure.svg`、`figure.png`、`check.json`。`--config p.json` 接受如 `{"m":2,"k":3,"bounds":[-8,11,10,-1]}`；m、k 用于直线 y=mx+k，bounds 顺序为 **左、上、右、下**。等比例画板会扩展范围，应检查最终 bounds。交点场景要求有实交点且在视窗内部。

| 场景 | 核验要点 |
|---|---|
| intersections | x²−2x−3=(x+1)(x−3)，点 (−1,1)、(3,9) |
| waves | sin x=cos x 的解 π/4+kπ，观察周期与相位 |
| piecewise | x<0 取 x+2，否则 x²−1；左极限 2，实际值 −1 |
| ellipse | 半长轴 4、半短轴 √7；焦点到中心距离 3，准线 ±16/3 |
| field | 隐式圆、参数椭圆和旋转场 (−y,x)，箭头与径向正交 |
| polar | r=3 cos(3θ)，0 到 π 走完三瓣 |

另用 `python scripts/draw.py custom out/branch --scene assets/custom.js` 画有理函数、渐近线和切线。其他题复制后改函数、标记与验证，见 jsxgraph.md。`python scripts/surface.py out/bowl` 生成三维抛物面 HTML/PNG/SVG/JSON 与 Python 源码。
