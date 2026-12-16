import base64
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

import pytest

from teaching_diagrams import CATALOG, guide, draw
from kb import KBError

DS = "cp-data-structures"
CG = "cp-computational-geometry"


def image(skill, data, step=-1):
    result = draw(skill, data, step)
    root = ET.fromstring(base64.urlsafe_b64decode(result["content"]))
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    return result


def test_guides():
    for skill in CATALOG:
        guide_data = guide(skill)
        assert f"name: {skill}" in guide_data["text"]
        for page in guide_data["references"]:
            assert guide(skill, page)["text"].strip()
    for args in [("../", ""), (CG, "../SKILL"), ("", "examples")]:
        with pytest.raises(KBError):
            guide(*args)


@pytest.mark.parametrize("skill", [DS, CG])
def test_every_documented_step(skill):
    doc = guide(skill, "examples")["text"]
    for line in re.search(r"```jsonl\n(.*?)```", doc, re.S)[1].splitlines():
        data = json.loads(line)
        out = image(skill, data)
        assert out["step"] == out["count"] - 1
        for i in range(out["count"]):
            assert image(skill, data, i)["step"] == i
        with pytest.raises(KBError):
            draw(skill, data, out["count"])


def test_structures():
    for k, row in [("stack", [4, 2]), ("queue", [2, 1])]:
        assert (
            image(DS, dict(kind=k, values=[4, 2], ops=[1, "pop"]))["frame"]["row"]
            == row
        )
    assert image(DS, dict(kind="monotone", values=[2, 2, 1, 3]))["frame"][
        "selected"
    ] == [3, 4]
    assert (
        image(DS, dict(kind="segment", values=[7, -2, 8, 4, 1], range=[2, 4]))["frame"][
            "total"
        ]
        == 10
    )
    assert image(DS, dict(kind="fenwick", values=[1, 4, 7, 2, 1, 5, 1], prefix=7))[
        "frame"
    ]["selected"] == [7, 6, 4]
    assert image(DS, dict(kind="heap", values=[3, 4, 8], insert=1))["frame"][
        "heap"
    ] == [1, 3, 8, 4]
    assert image(DS, dict(kind="dsu", values=[1, 1, 2, 3, 2], find=4))["frame"][
        "parent"
    ] == [1, 1, 1, 1, 2]
    for data in [
        dict(kind="dsu", values=[2, 1], find=1),
        dict(kind="segment", values=[1], range=[0, 1]),
        dict(kind="array", values=[True]),
    ]:
        with pytest.raises(KBError):
            draw(DS, data)


def test_exact_predicates_and_degenerate_cases():
    for pts, expected in [
        ([[0, 0], [1, 1], [0, 1], [1, 0]], [["1/2", "1/2"]]),
        ([[1, 1], [1, 1], [1, 0], [1, 2]], [["1", "1"]]),
        ([[4, 0], [1, 0], [0, 0], [2, 0]], [["1", "0"], ["2", "0"]]),
        ([[0, 0], [1, 0], [2, 0], [3, 0]], []),
    ]:
        assert (
            image(CG, dict(kind="segments", points=pts))["frame"]["intersections"]
            == expected
        )
    assert image(CG, dict(kind="hull", points=[[2, 0], [0, 0], [1, 0], [1, 0]]))[
        "frame"
    ]["hull"] == [(0, 0), (2, 0)]
    for q, status in [([1, 1], "内部"), ([2, 1], "边界"), ([3, 1], "外部")]:
        assert (
            image(
                CG,
                dict(kind="polygon", points=[[0, 0], [2, 0], [2, 2], [0, 2]], query=q),
            )["frame"]["status"]
            == status
        )
    assert (
        image(CG, dict(kind="closest", points=[[2, 2], [1, 2], [2, 2]]))["frame"][
            "distance2"
        ]
        == 0
    )


@pytest.mark.skipif(
    not (shutil.which("node") or shutil.which("dot")),
    reason="requires Graphviz or Node",
)
def test_graph_cli(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = dict(
        directed=True,
        nodes=[{"id": "a"}, {"id": "b"}],
        edges=[dict(u="a", v="b", w=2)],
        algorithm="shortest",
        source="a",
        target="b",
    )
    assert image("cp-graph", data)["algorithm"] == "shortest"
    assert not list(Path.cwd().iterdir())
