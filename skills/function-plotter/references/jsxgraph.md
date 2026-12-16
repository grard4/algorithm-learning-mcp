# JSXGraph 1.14.4：独立画板与导出

`assets/board.js` 负责公开的画板初始化、图元和导出。`assets/scene.js` 为已跑场景，`assets/custom.js` 是新题起点。库来自 npm 同版本，按 MIT 使用，分发保留 LICENSE.MIT 与打包器声明。Python 脚本用本机 Chrome；若找不到，另装 `python -m playwright install chromium`。浏览器以断网模式载入本地页面。

1. 复制 `custom.js` 到项目。用 `init(标题,说明,[左,上,右,下],是否自动轴)` 创建 960×640 SVG。`keepAspectRatio` 会扩展范围，先 `b.getBoundingBox()` 再决定刻度。要更多空间，改范围或分图。避免无界网格循环。
2. `point('A',[x,y],blue,-22,15,true)` 创建可动点；构造点改用返回坐标对的函数，如 `point('M',()=>mid(xy(A),xy(B)))`。`line(A,B)` 默认线段；直线 `b.create('line',[A,B])`，射线加 `{straightFirst:false,straightLast:true}`。`b.create('circle',[O,T])` 过 T。多边形 `b.create('polygon',[A,B,C])`。`text(x,y,()=>内容)` 动态标注，显示角前检查顶点顺序。
3. `b.create('functiongraph',[Math.sin,-6,6])`；隐式曲线 `b.create('implicitcurve',[(x,y)=>x*x+y*y-4])`；参数曲线 `b.create('curve',[t=>3*Math.cos(t),Math.sin,0,2*Math.PI])`。极坐标先转换为直角坐标。`b.create('arrow',[[1,1],[0,2]])`，旋转场 `b.create('vectorfield',[(x,y)=>[-y,x],[-5,10,5],[-3,6,3]],{scale:.16,arrowhead:{enabled:true}})`。滑块可让函数回调读取其 `Value()`，该扩展按文档使用。
4. 定义 `function verify(){...}` 返回 `{ok:布尔值,...数值证据}`。`python scripts/draw.py custom 新目录 --scene 项目中的副本.js`。脚本先导图，后执行验收，验收失败不交付该批文件。改图后重跑到新目录。任意 JS 会被执行，只传已审阅的场景。
5. 标签用 SVG internal 文本，避免 HTML 标签在 XML 序列化时消失。导出克隆标准 SVG DOM，附白色背景和 viewBox，用浏览器将相同 SVG 栅格化到 1920×1280 PNG；不依赖私有渲染器。拖动后下载只保存当下 SVG，不自动回写初始参数。字体替换可能改变宽度。

[文档与构造器索引](https://jsxgraph.org/docs/) · [源码与许可证](https://github.com/jsxgraph/jsxgraph) · [官网](https://jsxgraph.org/)
