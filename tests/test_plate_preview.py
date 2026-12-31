"""The preview is a single local document with plate and physical-piece navigation."""

import json

import pytest
import trimesh

from bambu_studio_ai.color.bambu_3mf import ProjectPart, write_project
from bambu_studio_ai.prepare import preview


def test_two_volumes_are_one_selectable_piece(tmp_path, monkeypatch):
    source = tmp_path / "private.3mf"
    base = trimesh.creation.box((6, 6, 2))
    top = trimesh.creation.box((4, 4, 2)).apply_translation((0, 0, 2))
    source.write_bytes(
        write_project(
            [ProjectPart("private", mesh.vertices, mesh.faces, i) for i, mesh in enumerate([base, top], 1)],
            ["#FFFFFF", "#FFFF00"],
            "private",
        )
    )
    monkeypatch.setattr(preview, "summary", lambda path: {"printer": "H2D"})
    bounds = preview.read_parts(source)[0].bounds[:, :2].flatten().tolist()
    row = dict(name="private", box=bounds, size_mm=[6, 6, 4], wall="pass", thin_pct=0, risks=[])
    report = dict(parts=[row], expected=1, towers=[], tower_gap_mm=None, reach=[0, 0, 300, 300])
    plate = preview.plate_data(source, report)
    assert [(s["piece"], s["material"]) for s in plate["sections"]] == [(0, 1), (0, 2)]
    report["parts"] = [dict(row, name="2026-11-21", risks=["check adhesion"])]
    other = preview.plate_data(source, report)
    assert other["parts"][0]["alert"]
    out = tmp_path / "preview.html"
    preview.write_page(out, [plate, other])
    page = out.read_text(encoding="utf-8")
    assert all(key not in page for key in ("private", "https:", "http:", "src=", "href="))
    assert "左转 30 度" in page and "右转 30 度" in page and "水平角度" in page
    assert "requestAnimationFrame" not in page
    assert page.count("<canvas") == 1 and page.count("const DATA = ") == 1
    data = json.loads(page.split("const DATA = ")[1].split(";\n")[0])
    assert data["plates"] == [plate, other]
    assert "未计算" in page and "风险分布" in page and "定位最高件" in page
    row["box"] = [10, 10, 12, 12]
    with pytest.raises(ValueError, match="Unassigned"):
        preview.plate_data(source, dict(report, parts=[row]))
