# 可复用命令

`python scripts/draw.py altitudes out/abc` 生成三高、垂足 D/E/F 和 H。输出 `index.html`、`figure.svg`、`figure.png`、`board.js`、`scene.js`、库及 `check.json`。请连同依赖一起复制。若改坐标，另存 `p.json` 如 `{"A":[-0.8,2.5],"B":[-3,-1.6],"C":[3,-1.6],"bounds":[-6,4,6,-4]}`，追加 `--config p.json`。小坐标且非退化；自动检查另一组扰动值，不代替作图审阅。

| 场景名 | 自由量 | 数学验收 |
|---|---|---|
| altitudes | A B C | 三条高与对边垂直且经过 H |
| tangent | O T | 半径、点线距离相等，切线垂直半径 |
| circles | A B C | 到 O 等距，I 到三边等距 |
| diagonals | A B D | C 依赖其余顶点，两条对角线中点重合 |
| nine | A B C | 三垂足、三边中点、三顶点到 H 的中点共圆 |

角度与边长：`python scripts/draw.py custom out/angle --scene assets/custom.js`。任意新的关系改副本及其验证函数。工程输出参见 geogebra.md。
