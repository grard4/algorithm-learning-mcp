# 教学绘图 / Teaching diagrams

六个独立的 Agent Skills 随仓库交付。MCP 初始化提示简要说明选型，仅在需要时读取文档。无需为了配图登记课程、写入学习进度或上传题目。图要帮助读者看清关键关系，不能替代题意、算法推导或证明。只要求样例图时，不预先暴露答案或执行轨迹。

| 技能 | 用途 | 输出路径 |
|---|---|---|
| [cp-data-structures](../skills/cp-data-structures/SKILL.md) | 下标、栈、队列、单调栈、堆、路径压缩、区间和 | MCP 逐帧 SVG；脚本保存完整帧和状态 |
| [cp-graph](../skills/cp-graph/SKILL.md) | 方向、重边、树、DAG、最短路、生成树、匹配、流、Tarjan 等 | MCP 原图或终态 SVG；独立 CLI 支持轨迹、派生图和离线 HTML |
| [cp-computational-geometry](../skills/cp-computational-geometry/SKILL.md) | 精确叉积、相交分类、凸包、点包含、最近点对枚举 | MCP 逐帧 SVG；脚本保存完整帧和状态 |
| [geometry-construction](../skills/geometry-construction/SKILL.md) | 约束几何、圆、辅助线 | 本地画板、SVG/PNG、可选在线 GeoGebra GGB |
| [function-plotter](../skills/function-plotter/SKILL.md) | 函数与解析几何、参数、三维 | 本地画板、Plotly、SVG/PNG |
| [math-illustration](../skills/math-illustration/SKILL.md) | 动态演示、公式与教学插图 | 本地 Manim、MP4、GIF、PNG、矢量插图 |

## 两个接口

`get_diagram_skill()` 列目录。指定 `skill` 读取入口和 `references` 中的可用页名；同时传入 `page` 读取该页，如 `examples`（图论使用 `model`、`trace` 等）。只接受已打包的技能与参考页，不读取客户端路径。

`render_teaching_diagram` 输入如下，三例分别调用。`data` 传 JSON 对象，不是字符串。结构和计算几何默认最后一步，也可用从 0 开始的 `step` 取一帧，返回 `step/count/frame`；图论只支持 `step=-1`。普通图默认 `algorithm=graph`。需要图论逐步动画、外部记录或自给答案时改用图论 CLI。

```jsonl
{"skill":"cp-data-structures","data":{"kind":"segment","values":[2,1,3,4,5,8,9,1],"range":[2,7]},"step":1}
{"skill":"cp-graph","data":{"directed":true,"nodes":[{"id":"s"},{"id":"t"}],"edges":[{"u":"s","v":"t","w":3}],"algorithm":"shortest","source":"s","target":"t"}}
{"skill":"cp-computational-geometry","data":{"kind":"hull","points":[[0,0],[1,3],[3,1],[4,4],[6,0],[2,0],[3,-1]]}}
```

MCP 的首个文本块为 JSON；成功时 `data.content` 是 URL 安全 Base64，解码后为 UTF-8 SVG。下例从 MCP Python SDK 的 `result` 保存图，使用新文件。没有写文件能力的客户端只能读取图形数据和说明。

```python
import base64, json
from pathlib import Path
reply = json.loads(result.content[0].text)
if not reply['ok']:
    raise ValueError(reply['error']['code'])
with Path('diagram.svg').open('xb') as f:
    f.write(base64.urlsafe_b64decode(reply['data']['content']))
```

结构与计算几何只用标准库。图论沿用 `cp-graph`，需 Python 3.11+ 和 Graphviz 或 Node 18+，临时文件仅在服务端临时目录生成，工具不接收任意命令、脚本或输出路径。图论端点只供小例：24 点、48 条显式边、矩阵阶数至多 7，节点标签至多 16 字符。全接口输入 JSON 序列化后至多 12000 字符，SVG 至多 64 KiB；过大时分图，或在客户端运行完整技能。MCP 不启动任意浏览器、在线账户或视频任务。

## 本地使用与迁移

部署时保留 `server.py`、`teaching_diagrams.py` 和同级 `skills/`。重新建立 MCP 连接后检查 `tools/list`。独立使用时将需要的完整子目录复制到客户端的技能根目录，避免覆盖已有自定义版本。三个数学技能各自有 requirements.txt，浏览器导图与视频渲染使用单独的本地环境；在 Windows 之外或无示例解释器时自行指定 Python 路径与中文字体。示例脚本输出到新目录。只执行自己确认过的本地模板。课程讲义按课程适用规则检查，不能为了预览自动操作桌面。

教学建议：数据结构取操作前、关键修改、操作后三个状态，图论保留边 ID 和方向，几何把数学判定和屏幕近似分开。重复点、共线、退化、空队列及多解要单独核查。图太密时拆图并说明范围。示例算法不代表用户代码轨迹，复杂变体按参考页在项目副本中扩展。

## Third-party components / 第三方声明

Third-party files retain their own licenses, not the repository license. See [graph components and pinned sources](../skills/cp-graph/references/export.md) for NetworkX (license inside the wheel), Viz.js, Graphviz, Expat, Cytoscape.js and the edge-list adapter. The two JSXGraph bundles are version 1.14.4 from [npm](https://www.npmjs.com/package/jsxgraph/v/1.14.4) under the MIT option, with the license and notices beside each copy. [CindyJS](https://github.com/CindyJS/CindyJS/tree/e92b235078c85c5c822794e149b7985b9493db34) retains its file header, component notices and bundled license. External hosted tools are optional and subject to their own terms. The shipped local examples do not include user content, account credentials or course records.

## English quick start

Use `get_diagram_skill` with no arguments to list the six guides. Read a guide by `skill` and use a returned page name as `page`. Pass one of the three JSON examples above to `render_teaching_diagram`; decode the returned base64url field as shown above. Data structures and computational geometry support zero-based steps. Graph rendering requires Graphviz or Node and returns a single SVG. For interactive pages, editable projects, or movies, run the corresponding bundled skill locally in a separate environment. Reconnect to discover the tools after upgrading. The server does not install client-side software or change learner progress when rendering.
