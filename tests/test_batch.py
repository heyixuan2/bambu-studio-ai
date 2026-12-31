"""Checks for physical pieces, packing and real output bounds."""

from __future__ import annotations

import json
import zipfile
from itertools import combinations

import pytest
import trimesh

from bambu_studio_ai.prepare.batch import Piece, audit, clearance, inside, inspect_part, pack, pieces, reach

MACHINE = {
    "printable_area": ["0x0", "30x0", "30x25", "0x25"],
    "printable_height": "30",
    "extruder_printable_area": ["0x0,25x0,25x25,0x25", "5x0,30x0,30x25,5x25"],
}


def test_shared_reach_exact_boundary_and_overflow():
    bed = reach(MACHINE)
    assert bed == (5, 0, 25, 25)
    items = [Piece(str(i), 9, 11.5, 10) for i in range(9)]
    plates = pack(items, bed, 2)
    assert list(map(len, plates)) == [4, 4, 1]
    assert sorted(p.name for plate in plates for p in plate) == [p.name for p in items]
    for plate in plates:
        assert all(inside(p.box, bed) and p.width == 9 for p in plate)
        assert all(clearance(a.box, b.box) >= 2 for a, b in combinations(plate, 2))
    with pytest.raises(ValueError):
        pack([Piece("oversize", 20.01, 10, 1)], bed, 2)
    with pytest.raises(ValueError):
        pack([items[0]] * 2, bed, 2)


def test_reserve_and_tiny_piece_are_not_lost():
    reserve = (85, 85, 100, 100)
    plates = pack([Piece(str(i), 16, 16, 1) for i in range(30)], (0, 0, 100, 100), 4, reserve)
    assert all(clearance(p.box, reserve) >= 4 for plate in plates for p in plate)
    large = trimesh.creation.box([25, 25, 15])
    tiny = trimesh.creation.box([0.3, 2, 3]).apply_translation([20, 0, 0])
    checks = [inspect_part(p, 0.84) for p in pieces(large + tiny)]
    assert sorted(c["wall"] for c in checks) == ["fail", "pass"]


def test_actual_wipe_tower_overrides_plan(tmp_path, monkeypatch):
    project = tmp_path / "plate.3mf"
    with zipfile.ZipFile(project, "w") as z:
        z.writestr(
            "Metadata/plate_1.json",
            json.dumps(
                {"bbox_all": [7, 7, 20, 20], "bbox_objects": [{"name": "wipe_tower", "bbox": [10, 10, 20, 20]}]}
            ),
        )
    mesh = trimesh.creation.box([6, 6, 2]).apply_translation([10, 10, 1])
    from types import SimpleNamespace

    monkeypatch.setattr("bambu_studio_ai.prepare.batch.load_mesh", lambda path: SimpleNamespace(mesh=mesh))
    with pytest.raises(ValueError, match="tower clearance"):
        audit(project, 1, MACHINE, 0.84, None)


def test_registration_keeps_touching_colours_and_rejects_moved_part(tmp_path):
    from bambu_studio_ai.color.bambu_3mf import ProjectPart, write_project
    from bambu_studio_ai.prepare.batch import registered

    def make(file, shift):
        base = trimesh.creation.box([8, 8, 4])
        top = trimesh.creation.box([4, 4, 2]).apply_translation([shift, 0, 3])
        parts = [ProjectPart("base", base.vertices, base.faces, 1), ProjectPart("top", top.vertices, top.faces, 2)]
        file.write_bytes(write_project(parts, ["#FFFFFF", "#AA0011"], "tower"))
        return file

    original = make(tmp_path / "source.3mf", 0)
    assert len(pieces(registered(original, make(tmp_path / "rounding.3mf", 0.00001)))) == 1
    with pytest.raises(ValueError, match="geometry"):
        registered(original, make(tmp_path / "moved.3mf", 0.1))
