# CindyJS 与 CindyScript

离线复制 `assets/cindy.html`、`Cindy.js` 和 `Cindy-LICENSE.txt` 到项目。包内脚本来自官方 dist/latest，实际构建标记 e92b235，保留文件头的组件声明。`ports` 绑定 canvas 尺寸与 visibleRect；`geometry` 按依赖列出 A、B（Free）、M（Mid）、l（Join）、k（CircleMP）。`scripts.draw` 每次重绘时用矩阵把 A 绕 M 逆时针旋转 90° 至 Q，`drawpoly` 连接三点，`plot(sin(x))` 叠曲线。

在本地页面初始化后调用 `c.evokeCS("B.xy=[3,2];")`，`c.niceprint(c.evalcs("M.xy"))` 实测由 [−0.5,0] 变为 [0,0.5]。等重新绘制完成，再 `document.querySelector('canvas').toDataURL('image/png')` 导出。要复现移动后的状态，将 B 的初始 pos 更新为 [3,2,1]。不要把 draw 画出的装饰当成可引用构造对象，需继续参与约束的点放入 geometry 或显式重算。

适合已有 CindyScript、轨迹、复杂逐帧绘制；要求可编辑 SVG 标签或统一图元验收时优先 JSXGraph。未验证原生 SVG、Cinderella 桌面工程转换或额外插件的离线依赖。

[官网](https://cindyjs.org/) · [初始化](https://cindyjs.org/ref/createCindy.html) · [绘图](https://cindyjs.org/ref/Drawing.html) · [源码](https://github.com/CindyJS/CindyJS)
