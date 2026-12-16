"""竞赛课堂小图。仅接收结构化数据；输出可编辑 SVG 与步骤 JSON。"""

import argparse
import json
from html import escape
from pathlib import Path

INK, BLUE, GREEN, RED, GRAY = "#17324b", "#2259ad", "#007669", "#b74217", "#71859a"


def need(test):
    if not test:
        raise ValueError("输入不符合场景要求，见 references/examples.md")


def number(x):
    return type(x) is int and abs(x) <= 9999


class Slide:
    def __init__(self, title, caption):
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="670" viewBox="0 0 1120 670" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
            '<rect width="1120" height="670" fill="white"/>',
        ]
        self.text(38, 46, title, INK, 27, "start")
        self.text(38, 86, caption, GREEN, 20, "start")
        self.line(38, 108, 1082, 108, "#d8e4eb", 2)

    def text(self, x, y, s, col=INK, size=18, anchor="middle"):
        self.parts.append(
            f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="{col}" font-size="{size}">{escape(str(s))}</text>'
        )

    def line(self, x, y, u, v, col=GRAY, w=2):
        self.parts.append(
            f'<line x1="{x:g}" y1="{y:g}" x2="{u:g}" y2="{v:g}" stroke="{col}" stroke-width="{w}"/>'
        )

    def box(self, x, y, w, h, s, active=False, sub=None):
        bg, col = ("#d8f4ec", GREEN) if active else ("#f3f7fc", BLUE)
        self.parts.append(
            f'<rect x="{x - w / 2:g}" y="{y - h / 2:g}" width="{w:g}" height="{h:g}" rx="7" fill="{bg}" stroke="{col}" stroke-width="2"/>'
        )
        self.text(x, y + 6 if sub is None else y - 3, s, col, 17)
        if sub is not None:
            self.text(x, y + 18, sub, INK, 15)

    def svg(self):
        return "".join(self.parts) + "</svg>"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    result = render(data)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "input.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
    )
    (args.out / "result.svg").write_text(result["svg"], encoding="utf8")
    for i in range(result["count"]):
        (args.out / f"step-{i:02}.svg").write_text(
            render(data, i)["svg"], encoding="utf8"
        )
    (args.out / "trace.json").write_text(
        json.dumps(result["trace"], ensure_ascii=False, indent=2), encoding="utf8"
    )


def render(data, step=-1):
    k = data["kind"]
    a = data["values"]
    need(isinstance(a, list) and 1 <= len(a) <= 12 and all(map(number, a)))
    n = len(a)
    frames = []
    coords = {}
    links = []
    nodes = {}
    highlight = set()

    def push(caption, **kw):
        frames.append(dict(caption=caption, **kw))

    if k == "segment":
        l, r = data["range"]
        need(number(l) and number(r) and 1 <= l <= r <= n and n <= 8)

        def build(i, x, y, d):
            nodes[i] = (x, y, sum(a[x - 1 : y]))
            coords[i] = (50 + 1020 * ((x + y) / 2 - 0.5) / n, 164 + 100 * d)
            if x < y:
                m = (x + y) // 2
                for j, u, v in [(2 * i, x, m), (2 * i + 1, m + 1, y)]:
                    links.append((i, j))
                    build(j, u, v, d + 1)

        build(1, 1, n, 0)
        cover = []

        def query(i):
            x, y, _ = nodes[i]
            if r < x or l > y:
                return
            if l <= x and y <= r:
                cover.append(i)
                total = sum(nodes[j][2] for j in cover)
                push(
                    f"查询 [{l}, {r}]　收下 [{x}, {y}]　累计和 = {total}",
                    selected=cover[:],
                    total=total,
                )
                return
            query(2 * i)
            query(2 * i + 1)

        query(1)
        need(
            [i for j in cover for i in range(nodes[j][0], nodes[j][1] + 1)]
            == list(range(l, r + 1))
            and frames[-1]["total"] == sum(a[l - 1 : r])
        )
    elif k == "fenwick":
        p = data["prefix"]
        need(number(p) and 1 <= p <= n)
        x = p
        total = 0
        seen = []
        while x:
            lo = x - (x & -x) + 1
            seen.append(x)
            total += sum(a[lo - 1 : x])
            push(
                f"前缀 [{1}, {p}]　读取 c[{x}] = sum[{lo}, {x}]　累计和 = {total}",
                selected=seen[:],
                total=total,
            )
            x = lo - 1
        need(total == sum(a[:p]))
    elif k == "dsu":
        p = data["find"]
        need(number(p) and 1 <= p <= n and all(1 <= v <= n for v in a) and n <= 10)

        def path(i):
            chain = [i]
            while a[i - 1] != i:
                i = a[i - 1]
                need(i not in chain)
                chain.append(i)
            return chain

        paths = [path(i) for i in range(1, n + 1)]
        chain = paths[p - 1]
        root = chain[-1]
        parent = a[:]
        push(f"查找 {p}　沿父指针到达根 {root}", parent=parent[:], selected=chain)
        for i in reversed(chain[:-1]):
            if parent[i - 1] != root:
                parent[i - 1] = root
                push(
                    f"路径压缩　parent[{i}] ← {root}",
                    parent=parent[:],
                    selected=[i, root],
                )
        need(all(parent[i - 1] == root for i in chain))
    elif k == "heap":
        need(
            n <= 10
            and all(a[(i - 1) // 2] <= a[i] for i in range(1, n))
            and number(data["insert"])
        )
        h = a + [data["insert"]]
        i = n
        push(f"小根堆　将 {h[i]} 放在末尾", heap=h[:], selected=[i + 1])
        while i and h[i] < h[(i - 1) // 2]:
            j = (i - 1) // 2
            h[i], h[j] = h[j], h[i]
            push(
                f"上浮　交换位置 {j + 1} 和 {i + 1}", heap=h[:], selected=[i + 1, j + 1]
            )
            i = j
        need(all(h[(i - 1) // 2] <= h[i] for i in range(1, len(h))))
    elif k in ("stack", "queue", "array"):
        row = a[:]
        push("初始状态", row=row[:], selected=[])
        ops = data.get("ops", [])
        need(isinstance(ops, list) and len(ops) <= 24)
        for op in ops:
            if k == "array":
                i, v = op
                need(number(i) and number(v) and 1 <= i <= n)
                row[i - 1] = v
                push(f"a[{i}] ← {v}", row=row[:], selected=[i])
                continue
            if op == "pop":
                need(row)
                v = row.pop(-1 if k == "stack" else 0)
                push(f"取出 {v}", row=row[:], selected=[])
            else:
                need(number(op) and len(row) < 12)
                row.append(op)
                push(f"加入 {op}", row=row[:], selected=[len(row)])
    elif k == "monotone":
        st = []
        for i, v in enumerate(a, 1):
            while st and a[st[-1] - 1] >= v:
                j = st.pop()
                push(f"读入 {v}　弹出下标 {j}", selected=st[:], current=i)
            st.append(i)
            push(f"压入下标 {i}　栈内值严格递增", selected=st[:], current=i)
    else:
        raise ValueError("未知结构")
    need(type(step) is int and -1 <= step < len(frames))
    fr = frames[step]
    highlight = set(fr["selected"])
    idx = step if step >= 0 else len(frames) - 1
    title = {
        "segment": "线段树 · 区间和",
        "fenwick": "树状数组 · 前缀和",
        "heap": "小根堆 · 插入",
        "dsu": "并查集 · 路径压缩",
        "array": "数组",
        "stack": "栈 · 后进先出",
        "queue": "队列 · 先进先出",
        "monotone": "单调栈",
    }[k]
    s = Slide(f"{title}    {idx + 1} / {len(frames)}", fr["caption"])

    def row(values, y, lit, indices=None):
        for j, v in enumerate(values, 1):
            x = 50 + (j - 0.5) * 1020 / len(values)
            s.box(x, y, min(110, 1020 / len(values) - 7), 55, v, j in lit)
            s.text(x, y + 54, indices[j - 1] if indices else j, GRAY, 16)

    if k == "segment":
        for i, j in links:
            s.line(*coords[i], *coords[j])
        for i, (x, y, v) in nodes.items():
            s.box(*coords[i], 103, 58, f"[{x}, {y}]", i in highlight, f"Σ = {v}")
        row(a, 569, set(range(l, r + 1)))
    elif k == "fenwick":
        dx = 1020 / n
        for i in range(1, n + 1):
            size = i & -i
            y = 454 - 87 * (size.bit_length() - 1)
            s.box(
                50 + (i - size / 2) * dx,
                y,
                size * dx - 7,
                58,
                f"c[{i}]",
                i in highlight,
                sum(a[i - size : i]),
            )
        row(a, 560, set(range(1, p + 1)))
    elif k == "heap":
        h = fr["heap"]
        for i, v in enumerate(h, 1):
            d = i.bit_length() - 1
            coords[i] = (50 + (i - 2**d + 0.5) * 1020 / 2**d, 157 + 97 * d)
            if i > 1:
                s.line(*coords[i // 2], *coords[i])
        for i, v in enumerate(h, 1):
            s.box(*coords[i], 84, 55, v, i in highlight, f"i = {i}")
        row(h, 560, highlight)
    elif k == "dsu":
        parent = fr["parent"]
        depth = {}
        levels = {}
        for i in range(1, n + 1):
            j = i
            d = 0
            while parent[j - 1] != j:
                j = parent[j - 1]
                d += 1
            depth[i] = d
            levels.setdefault(d, []).append(i)
        for d, vs in levels.items():
            for ix, i in enumerate(vs):
                coords[i] = (
                    60 + (ix + 0.5) * 1000 / len(vs),
                    149 + 314 * d / max(1, max(depth.values())),
                )
        for i, j in enumerate(parent, 1):
            if i != j:
                s.line(*coords[i], *coords[j], GREEN if i in highlight else GRAY)
        for i in coords:
            s.box(*coords[i], 70, 29, i, i in highlight)
        s.text(45, 523, "父数组（根在上方，根的父亲是自己）", GRAY, 16, "start")
        row(parent, 564, highlight)
    elif k == "monotone":
        row(a, 218, {fr["current"]})
        s.text(55, 370, "栈底 → 栈顶　下方标记原下标", BLUE, 18, "start")
        row([a[i - 1] for i in fr["selected"]], 435, set(), fr["selected"])
    else:
        row(fr["row"], 305, highlight)
        s.text(
            560,
            440,
            {
                "stack": "左侧为栈底，右侧为栈顶",
                "queue": "左侧为队首，右侧为队尾",
                "array": "下标从 1 开始",
            }[k]
            if fr["row"]
            else "空",
            GRAY,
        )
    return dict(svg=s.svg(), step=idx, count=len(frames), trace=frames)


if __name__ == "__main__":
    main()
