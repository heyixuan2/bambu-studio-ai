"""The position in the palette identifies a material, even with duplicate colours."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import slice as cli
import trimesh
from bambu_studio_ai.color.bambu_3mf import ProjectPart, write_project
from bambu_studio_ai.slicing import ProfileLibrary, find_cli, find_profiles_dir
from bambu_studio_ai.slicing.materials import Materials, verify


@pytest.mark.slicer
def test_same_colour_different_profiles(tmp_path, capsys):
    root = find_profiles_dir(cli=find_cli())
    if not root:
        pytest.skip("Requires Studio")
    library = ProfileLibrary(root)
    parts = []
    for i in range(3):
        mesh = trimesh.creation.box([10, 10, 3]).apply_translation([i * 12, 0, 0])
        parts.append(ProjectPart(str(i), mesh.vertices, mesh.faces, i + 1))
    model = tmp_path / "probe.3mf"
    colours = ("#FFFFFF", "#FFFFFF", "#898989")
    model.write_bytes(write_project(parts, colours, "probe"))
    args = [str(model), "--printer", "H2D", "--filaments", "PLA Matte", "PLA Tough+", "Generic PLA", "--nozzle-map"]
    assert cli.main([*args, "1,2", "--json"]) == 2
    capsys.readouterr()
    assert cli.main([*args, "1,2,2", "--tower-xy", "191", "273", "--print-ready", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [f["filament_id"] for f in data["filaments"]] == ["GFA01", "GFA10", "GFL99"]
    wrong = Materials(tuple(library.flatten("filament", p) for p in data["filament_profiles"]), ("2", "1", "1"))
    for field in ("output_file", "print_ready_file"):
        with pytest.raises(ValueError, match="map"):
            verify(
                Path(data[field]), wrong, library.flatten("machine", data["machine_profile"]), colours, data["plate"]
            )


def test_no_explicit_routing_preserves_single_material():
    from bambu_studio_ai.slicing.materials import resolve

    args = cli.build_parser().parse_args(["cube.stl", "--material", "PLA"])
    assert resolve(args, None, "A1") is None


@pytest.mark.parametrize(
    "groups",
    ["", '<nozzle id="3" extruder_id="2"/>', '<nozzle id="3" extruder_id="2"/><nozzle id="4" extruder_id="1"/>'],
)
def test_groups_must_be_present_and_consistent(groups):
    from bambu_studio_ai.slicing.materials import _check_groups, parse_xml

    plan = Materials(({"name": "PLA"},), ("1",))
    info = parse_xml(
        f'<plate>{groups}<filament id="1" tray_info_idx="GFA01" color="#FFFFFF" group_id="3"/></plate>'.encode()
    )
    with pytest.raises(ValueError):
        _check_groups(info, plan, ["GFA01"], ("#FFFFFF",))
