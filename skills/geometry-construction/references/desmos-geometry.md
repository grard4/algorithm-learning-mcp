# Desmos Geometry：复现一张构造图

[几何站](https://www.desmos.com/geometry) 可匿名打开工具面板。浏览器已核对入口，以下构造、状态恢复与导出按文档整理，未实跑。未取得专用 API Key；不要从网页内部提取或复用示例密钥。

1. 工具栏用点定 A、B、C，再用多边形依次连接。区分两端有限的线段、只沿一个方向延伸的射线和直线。作圆先定中心和通过点，角以中间点为顶点。
2. 过 A 作 BC 所在直线的垂线，取交点 D；过 B 同理，交点命名 H。独立画第三条高检查。把辅助线改为浅色，标注角度、距离；拖动顶点观察直角和共点是否保持。变换先选目标，再按工具选择平移向量、旋转中心与角、反射轴。不要把自由点拖到“看似”圆上代替约束。
3. 授权嵌入后用 `const geo=Desmos.Geometry(element)`，`const state=geo.getState()` 原样 JSON 序列化；恢复用 `geo.setState(state)`，不要构造私有状态。`geo.screenshot({targetPixelRatio:2})` 为 PNG 数据 URI，异步截图详见当前 API。不要假定 Geometry 完整支持图形计算器的表达式写入接口或所有 SVG 选项。
4. 要求从零全自动生产时改用 JSXGraph 或 GGB。需保留 Desmos 原生状态时由用户提供获准的嵌入环境或已保存构造。

[Geometry API](https://www.desmos.com/api/v1.12/docs/geometry.html) · [帮助](https://help.desmos.com/) · [API 条款](https://www.desmos.com/api-terms)
