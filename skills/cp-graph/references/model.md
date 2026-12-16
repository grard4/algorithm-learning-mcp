# 输入

文本第一行 `n m`，随后恰好 `m` 行 `u v`，附加列显式用 `--columns w`、`--columns cap,cost` 或 `--columns id,w`。必须指定 `--directed` 或 `--undirected`，默认 `--base 1`；零起点用 `--base 0`。点 0 的内部 ID 为 `v0`。数字原边号先转成 `e17` 等合法 ID。多组输入整理为 JSON 对象数组，输出按组编号，避免混用源汇。

```json
{"directed":true,"nodes":[{"id":"v1","label":"1"},{"id":"v2","label":"2"},{"id":"v3","label":"3"}],"edges":[{"id":"e1","u":"v1","v":"v2","w":0},{"id":"e2","u":"v1","v":"v2","w":7}]}
```

点、边 ID 全局唯一，用字母起头的 ASCII 字母、数字和下划线，推荐前缀 `v`、`e`。显示名可中文，最多 64 个可打印字符。缺少边 ID 时按输入顺序补 `e1` 起。显式列全点。自环一次，无向边一次，只有题目确认是双向邻接存储才去掉对应逆记录。原始任意名称用点的 `label`，不可当作代码拼接。

- `w`、`cap`、`cost` 分别为整数边权、非负整数容量、整数费用。大整数可传十进制字符串；超过安全范围的值在 JSON 输出中用字符串，计算用 Python 整数。费用仅展示，不计算费用流。
- 父数组：`{"directed":false,"base":1,"parents":[0,1,1,2],"rootMarker":0}`。每点一个父编号，允许多根，根标记不能与点号冲突。若编号从 0 开始可用 `null` 标根。
- 矩阵：`{"directed":true,"matrix":[[null,0],[-1,null]],"absent":null,"diagonal":"edge"}`。对角选 `edge` 保留非空自环，`ignore` 明确忽略；无向须对称。缺边哨兵按输入值匹配，不能同时代表合法权值。容量矩阵或多重边请先转换为显式边表。
- 可选 `title`、`algorithm`、`source`、`target`、`layout`、`left`、`roots`。命令行同名选项覆盖前述字段中的算法与位置参数；`algorithm` 对应 `--algo`，列表用逗号分隔。所有点边引用均用内部 ID。
