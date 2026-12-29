"""The example scripts in references/cad.md must run and give printable parts."""

import json
import re
from pathlib import Path

import pytest

import cad
from bambu_studio_ai.mesh import load_mesh
from bambu_studio_ai.verify.holes import find_holes
from common import find_blender

DOC = Path(__file__).resolve().parent.parent / "references" / "cad.md"
EXAMPLES = re.findall(r"^```python\n(.*?)^```", DOC.read_text(encoding="utf-8"), re.M | re.S)


def example(imports):
    (found,) = [code for code in EXAMPLES if imports in code]
    return found


def run(tmp_path, capsys, code):
    script = tmp_path / "part.py"
    script.write_text(code, encoding="utf-8")
    exit_code = cad.main([str(script), "--json"])
    result = json.loads(capsys.readouterr().out)
    assert exit_code == 0, result
    return result["parts"]


def test_every_example_is_covered():
    assert len(EXAMPLES) == 4


def test_the_box_and_its_lid(tmp_path, capsys):
    box, lid = run(tmp_path, capsys, example("lid = block"))
    assert box["size_mm"] == [60, 40, 30] and lid["size_mm"] == [60, 40, 6]
    assert box["bodies"] == lid["bodies"] == 1


def test_the_door_sign(tmp_path, capsys):
    pytest.importorskip("fontTools")
    (sign,) = run(tmp_path, capsys, example("lettering import text"))
    assert sign["size_mm"] == [80, 32, 4] and sign["bodies"] == 1 and sign["overlap_mm3"] == 0
    assert [filament["parts"] for filament in sign["filaments"]] == [["sign"], ["number"]]


def test_the_hook(tmp_path, capsys):
    pytest.importorskip("build123d")
    (hook,) = run(tmp_path, capsys, example("from build123d"))
    assert hook["size_mm"] == [84, 46, 28] and hook["bodies"] == 1
    holes = find_holes(load_mesh(Path(hook["file"])).mesh)
    assert sum(abs(hole.diameter_mm - 4.5) < 0.05 for hole in holes) == 2
    assert any(abs(hole.diameter_mm - 10) < 0.05 and hole.through for hole in holes)


@pytest.mark.blender
def test_the_snowman(tmp_path, capsys):
    if not find_blender():
        pytest.skip("Blender is not installed")
    (snowman,) = run(tmp_path, capsys, example("import bpy"))
    assert snowman["bodies"] == 1
    assert 45 < snowman["size_mm"][2] < 60
