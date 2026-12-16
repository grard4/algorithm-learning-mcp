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


from fractions import Fraction


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on(a, b, c):
    return cross(a, b, c) == 0 and min(a, b) <= c <= max(a, b)


def render(data, step=-1):
    k = data["kind"]
    p = data["points"]
    need(
        isinstance(p, list)
        and 2 <= len(p) <= 20
        and all(isinstance(q, list) and len(q) == 2 and all(map(number, q)) for q in p)
    )
    p = list(map(tuple, p))
    frames = []

    def push(caption, paths, **kw):
        frames.append(dict(caption=caption, paths=paths, **kw))

    if k == "hull":
        order = sorted(set(p))
        need(len(order) >= 2)
        sides = []
        for name, seq in [("下凸壳", order), ("上凸壳", order[::-1])]:
            stack = []
            for q in seq:
                while len(stack) > 1 and cross(stack[-2], stack[-1], q) <= 0:
                    old = stack.pop()
                    push(
                        f"{name}　弹出 {old}，待加入 {q}",
                        sides + [stack[:]],
                        focus=q,
                        removed=old,
                    )
                stack.append(q)
                push(f"{name}　加入 {q}", sides + [stack[:]], focus=q)
            sides.append(stack)
        h = sides[0][:-1] + sides[1][:-1]
        need(all(cross(h[i - 1], v, q) >= 0 for i, v in enumerate(h) for q in order))
        push(
            f"凸包　保留 {len(h)} 个极点，去掉重复点和边上中间点", [h + [h[0]]], hull=h
        )
    elif k == "segments":
        need(len(p) == 4)
        a, b, c, d = p
        u, v, w, z = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
        common = sorted({q for q in p if on(a, b, q) and on(c, d, q)})
        if u * v < 0 and w * z < 0:
            t = Fraction(w, w - z)
            q = [a[i] + (b[i] - a[i]) * t for i in range(2)]
            need(on(a, b, tuple(q)) and on(c, d, tuple(q)))
            status = "真交"
            common = [q]
        else:
            status = ["不相交", "接触", "共线重叠"][len(common)]
        push(
            f"{status}　AB 对 C、D 的叉积：{u}，{v}　　CD 对 A、B：{w}，{z}",
            [[a, b], [c, d]],
            status=status,
            intersections=[[str(x), str(y)] for x, y in common],
        )
    elif k == "orientation":
        need(len(p) == 3 and p[0] != p[1])
        area = cross(*p)
        status = "左转" if area > 0 else "右转" if area < 0 else "共线"
        push(f"A → B → C　{status}　有向面积的两倍 = {area}", [p], cross=area)
    elif k == "closest":
        best = None
        for i, a in enumerate(p):
            for j in range(i):
                b = p[j]
                dist = sum((x - y) ** 2 for x, y in zip(a, b))
                if best is None or dist < best:
                    best = dist
                    push(
                        f"枚举校验　当前最近点对 {chr(65 + j)}、{chr(65 + i)}　距离平方 = {dist}",
                        [[b, a]],
                        distance2=dist,
                        pair=[j, i],
                    )
    elif k == "polygon":
        need(len(p) >= 3 and len(set(p)) == len(p))
        a = data["query"]
        need(isinstance(a, list) and len(a) == 2 and all(map(number, a)))
        a = tuple(a)
        hit = False
        boundary = False
        for i, b in enumerate(p):
            c = p[(i + 1) % len(p)]
            boundary |= on(b, c, a)
            if (b[1] > a[1]) != (c[1] > a[1]) and (cross(b, c, a) > 0) == (c[1] > b[1]):
                hit = not hit
        status = "边界" if boundary else "内部" if hit else "外部"
        push(
            f"奇偶规则　查询点 Q 在多边形{status}", [p + [p[0]]], focus=a, status=status
        )
        p = p + [a]
    else:
        raise ValueError("未知场景")
    need(type(step) is int and -1 <= step < len(frames))
    idx = step if step >= 0 else len(frames) - 1
    fr = frames[idx]
    title = {
        "hull": "单调链凸包",
        "segments": "线段相交",
        "orientation": "叉积与转向",
        "closest": "最近点对",
        "polygon": "点与多边形",
    }[k]
    s = Slide(f"{title}    {idx + 1} / {len(frames)}", fr["caption"])
    xs, ys = zip(*p)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    scale = min(740 / max(x1 - x0, 1), 405 / max(y1 - y0, 1))

    def pos(q):
        return 451 + (float(q[0]) - (x0 + x1) / 2) * scale, 365 - (
            float(q[1]) - (y0 + y1) / 2
        ) * scale

    s.text(43, 641, "等比例坐标　向右为 x 正向，向上为 y 正向", GRAY, 16, "start")
    if k == "polygon":
        x, y = pos(p[-1])
        s.line(x, y, 876, y, GRAY, 1)
    for i, seq in enumerate(fr["paths"]):
        for a, b in zip(seq, seq[1:]):
            s.line(*pos(a), *pos(b), GREEN if i == 0 else BLUE, 4)

    def dot(q, col, r):
        x, y = pos(q)
        s.parts.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{col}"/>')

    for i, q in enumerate(p):
        label = "Q" if k == "polygon" and i == len(p) - 1 else chr(65 + i)
        s.text(890, 139 + 24 * i, f"{label}  ({q[0]}, {q[1]})", INK, 16, "start")
    occupied = []
    for q in dict.fromkeys(p):
        label = ",".join(
            "Q" if k == "polygon" and j == len(p) - 1 else chr(65 + j)
            for j, x in enumerate(p)
            if x == q
        )
        x, y = pos(q)
        dot(q, RED if q == fr.get("focus") else INK, 6)
        for dx, dy in [
            (14, -12),
            (15, 23),
            (-24, -12),
            (-24, 23),
            (12, -35),
            (-20, 43),
        ]:
            if all(abs(x + dx - u) > 29 or abs(y + dy - v) > 21 for u, v in occupied):
                break
        occupied.append((x + dx, y + dy))
        s.text(x + dx, y + dy, label, INK, 17)
    if "removed" in fr:
        dot(fr["removed"], GRAY, 8)
    for q in fr.get("intersections", []):
        dot([Fraction(v) for v in q], RED, 8)
    if k == "segments" and len(common) == 2:
        s.line(*pos(common[0]), *pos(common[1]), RED, 6)
    return dict(svg=s.svg(), step=idx, count=len(frames), trace=frames)


if __name__ == "__main__":
    main()
