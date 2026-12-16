"""按需提供教学作图资料和有界的结构化小图。与学习记录、偏好完全独立。"""

import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from kb import KBError

ROOT = Path(__file__).resolve().parent / "skills"
CATALOG = {
    "cp-data-structures": "数组、栈、队列、单调栈、堆、并查集、线段树和树状数组",
    "cp-graph": "边表、树、DAG、遍历、最短路、生成树、流、匹配、Tarjan",
    "cp-computational-geometry": "转向、线段相交、凸包、点与多边形、最近点对",
    "geometry-construction": "平面几何构造、角度、圆、辅助线、可拖动画板和 GGB",
    "function-plotter": "函数、曲线、交点、向量场与三维曲面",
    "math-illustration": "教学插图、公式、Manim 视频及 GIF",
}
DRAWABLE = tuple(CATALOG)[:3]
INSTRUCTIONS = """
教学中遇到结构、状态转移或空间关系难以用文字说清时，优先配关键图和文字说明。
按需调用 get_diagram_skill 读取场景和示例；数据结构、图论、计算几何可用 render_teaching_diagram。
只画题面时不泄露答案；过程图区分示范与实际代码轨迹，图不能代替推导。遵守课程静态检查和用户输出要求。"""


def require(ok):
    if not ok:
        raise KBError(
            "INVALID_INPUT", "请按 get_diagram_skill 中的场景、大小、下标和步骤范围传参"
        )


def guide(skill="", page=""):
    if not skill:
        require(not page)
        return {
            "skills": [
                {"name": k, "use": v, "svg_tool": k in DRAWABLE}
                for k, v in CATALOG.items()
            ]
        }
    require(skill in CATALOG)
    folder = ROOT / skill
    refs = {
        p.stem: p for p in (folder / "references").glob("*.md") if not p.is_symlink()
    }
    require(not page or page in refs)
    doc = refs[page] if page else folder / "SKILL.md"
    require(doc.resolve().is_relative_to(ROOT / skill))
    return {
        "name": skill,
        "references": sorted(refs),
        "text": doc.read_text(encoding="utf-8-sig"),
        "svg_tool": skill in DRAWABLE,
    }


def graph(data, step):
    # 复用独立图论 CLI；不接受命令、路径、外部轨迹或环境参数。
    require(step == -1 and "answer" not in data and "title" not in data)
    require(len(data.get("nodes", data.get("matrix", data.get("parents", [])))) <= 24)
    require(len(data.get("edges", [])) <= 48)
    if "matrix" in data:
        require(len(data["matrix"]) <= 7)
    for node in data.get("nodes", []):
        require(isinstance(node, dict) and len(str(node.get("label", ""))) <= 16)
    for edge in data.get("edges", []):
        require(
            isinstance(edge, dict)
            and all(len(str(edge.get(k, ""))) <= 10 for k in ("w", "cap", "cost"))
        )
    with TemporaryDirectory() as workspace:
        tmp = Path(workspace)
        (tmp / "input.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf8"
        )
        script = ROOT / "cp-graph" / "scripts" / "graph.py"
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "HOME",
                "USERPROFILE",
                "SYSTEMROOT",
                "WINDIR",
                "PROGRAMFILES",
                "TEMP",
                "TMP",
                "LOCALAPPDATA",
                "LANG",
            }
        }
        try:
            run = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-E",
                    "-s",
                    "-X",
                    "utf8",
                    str(script),
                    "input.json",
                    "out",
                ],
                cwd=tmp,
                env=env,
                timeout=20,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired:
            raise KBError("DIAGRAM_TIMEOUT", "绘图超时，请缩小示例") from None
        if run.returncode:
            raise KBError(
                "DIAGRAM_FAILED",
                "请核对图论输入、Python 3.11+ 和 Graphviz 或 Node.js 依赖",
            )
        out = tmp / "out"
        svg = out / (
            "graph.svg" if data.get("algorithm", "graph") == "graph" else "result.svg"
        )
        return svg.read_bytes(), {"algorithm": data.get("algorithm", "graph")}


def draw(skill, data, step=-1):
    require(skill in DRAWABLE and type(step) is int and isinstance(data, dict))
    try:
        require(len(json.dumps(data, allow_nan=False)) <= 12000)
        if skill == "cp-graph":
            svg, state = graph(data, step)
        else:
            script = ROOT / skill / "scripts" / "draw.py"
            spec = importlib.util.spec_from_file_location("diagram_renderer", script)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            result = module.render(data, step)
            svg = result["svg"].encode("utf8")
            state = {key: result[key] for key in ["step", "count"]}
            state["frame"] = result["trace"][result["step"]]
    except (
        KeyError,
        ValueError,
        IndexError,
        TypeError,
        AttributeError,
        OverflowError,
        RecursionError,
    ):
        raise KBError("INVALID_INPUT", "请核对图示类型、值域、编号及步骤范围") from None
    require(len(svg) <= 65536)
    return {
        "mime": "image/svg+xml",
        "encoding": "base64url",
        "content": base64.urlsafe_b64encode(svg).decode("ascii"),
        **state,
    }
