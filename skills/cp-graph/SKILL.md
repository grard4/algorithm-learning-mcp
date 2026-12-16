---
name: cp-graph
description: 根据算法竞赛题面、样例边表、父数组、矩阵或执行记录绘制和核对图论示意图，输出静态图、解的高亮或离线逐步回放。适用于有向图、无向图、带权图、树、DAG、最短路、最小生成树、网络流、二分图匹配、Tarjan。仅求解、审代码或画业务流程时不触发。
---

# 竞赛图论作图

先区分用户要看的内容。只说“画样例”就只画图，不能因题名推断要答案。用户指定图形、输出语言或格式时以其要求为准。默认中文，保留题面编号和程序变量。

1. 从题意核对方向、编号、孤点、边的字段和分组。按 [输入](references/model.md) 整理。只对无法消歧且影响图意的字段提问。
2. 按 [布局](references/layout.md) 选版式。仅需原图时用 `--algo graph` 和新建的纯输入；不要附答案、轨迹或解题标题。画结果时只读相关专题：[最短路与生成树](references/paths-mst.md)、[网络流与匹配](references/flow-matching.md)、[Tarjan](references/lowlink.md)。用户已有答案先核验，不能默认替换为库选出的另一种解。
3. 要看执行顺序时读 [轨迹](references/trace.md)，加 `--trace`；要交互时加 `--html`。内置过程是示范，不能声称复现了用户的程序。
4. 从本技能目录调用下列命令，或把脚本换成绝对路径，输入、输出使用任务工作区路径。每次指定新目录。不要在技能目录保存题图。

```text
python -X utf8 scripts/graph.py input.json out
python -X utf8 scripts/graph.py case.txt out2 --directed --columns w --algo shortest --source v1 --target v3 --trace --html
```

5. 按 [导出检查](references/export.md) 检查 `run.json` 和实际文件。先展示所求图，再附源文件、必要图例和结论。过程图用 `steps.txt` 对照关键帧，不只给一串图片。若是课程 Markdown，遵循当前课程规则，默认仅做静态检查。

只在本地运行。功能范围外的题型可通过外部帧展示，标明来源与限制。不能静默删边、合并重边、改算法或上传输入。
