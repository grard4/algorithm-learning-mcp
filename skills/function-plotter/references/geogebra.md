# GeoGebra：从输入到 GGB

[计算器套件](https://www.geogebra.org/calculator) 的代数区输入对象和表达式，图形区拖动自由点，工具栏选择几何操作，设置中调视窗、网格和样式。不同应用的工具集不一。本包实际用 Classic 嵌入版，未逐项验证套件菜单。无账号完成本地文件导出；在线保存、分享和商业使用另遵守 [许可](https://www.geogebra.org/license)。

## 程序化构造

把数据整理成 UTF-8 `job.json`，依赖在前。与 JSXGraph 不同，这里的范围是左右下上。指令用英文。不要将未经审阅的外部命令或网页作为脚本执行。

```json
{"range":[-6,6,-4,4],"grid":false,"axes":false,"commands":["A=(-3,-2)","B=(3,-2)","C=(1,2)","p=Polygon(A,B,C)","l=Line(A,B)","h=PerpendicularLine(C,l)","D=Intersect(l,h)","q=Area(p)"]}
```

执行 `python scripts/ggb.py 新目录 --config job.json`，需联网和 Chrome。留空配置则使用 `assets/geogebra.html` 的综合试验。输出 HTML、GGB、SVG、PNG；脚本检查命令返回值及压缩包内的 geogebra.xml。成功创建不代表对象有定义，另核查关键量与画面。直线不能用线段替代；测量前先验证对象存在。

- 实跑命令还包括 `Segment(m,C)`、`Ray(A,C)`、`Midpoint(A,B)`、`AngleBisector(A,C,B)`、`Line(C,l)`（过 C 作平行线）、`Circle(D,C)`、`CircularArc(m,B,C)`、`Distance(A,B)`、`Angle(B,A,C)`。弧以 m 为心、B 定半径、C 定终边方向；C 不一定落在圆上。
- 函数：`a_1=Slider(-2,2,0.1)` 后输入 `f(x)=a_1*x^2`；`Curve(2*cos(u),sin(u),u,0,2*pi)` 参数椭圆，`x^2+y^2=9` 隐式圆。用 `setValue` 改滑块。角度从 API 读数时区分弧度与界面显示单位。
- `deployggb.js` → `new GGBApplet(params,true).inject('board')` → `appletOnLoad(g)` 内依次 `g.evalCommand(cmd)`。`setCoordSystem`、`setGridVisible`、`setAxesVisible`、`setColor` 已实跑；`setLineThickness`、`setFilling`、`setLabelVisible` 等按文档配置，未逐一执行。
- `getBase64(callback)` 解码保存 GGB，`setBase64` 载回；`exportSVG(callback)` 得 XML，`getPNGBase64(2,false,150)` 取栅格。用公开接口生成文件，不拼私有 XML。离线可研究官方应用包，当前脚本依赖在线资源。

[应用嵌入](https://geogebra.github.io/docs/reference/en/GeoGebra_Apps_Embedding/) · [JavaScript API](https://geogebra.github.io/docs/reference/en/GeoGebra_Apps_API/) · [命令目录](https://geogebra.github.io/docs/manual/en/Commands/)
