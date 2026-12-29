"""The models on the front page still build, at the sizes examples/showcase/README.md gives."""

import runpy
from importlib.metadata import version
from pathlib import Path

import pytest

SHOWCASE = Path(__file__).resolve().parent.parent / "examples" / "showcase"

pytestmark = pytest.mark.skipif(int(version("manifold3d").split(".")[0]) < 4,
                                reason="the showcase needs manifold3d 4")

SIZES = {
    "planetary_gear": {"": (86, 86, 16)},
    "spiral_lampshade": {"": (146, 146, 165)},
    "mountain_lake": None,
    "pinecone_planter": {"": (99, 99, 91)},
    "twist_jar": {"jar": (68, 68, 85), "lid": (68, 68, 16)},
}


def test_every_script_is_listed():
    assert {p.stem for p in SHOWCASE.glob("*.py")} == set(SIZES)
    readme = (SHOWCASE / "README.md").read_text(encoding="utf-8")
    assert all(f"`{name}.py`" in readme for name in SIZES)


@pytest.mark.parametrize("name", list(SIZES))
def test_showcase_model_builds(name):
    shapes = runpy.run_path(str(SHOWCASE / f"{name}.py"))["result"]
    shapes = shapes if isinstance(shapes, dict) else {"": shapes}
    sizes = {}
    for part, shape in shapes.items():
        assert shape.volume() > 1000, part
        x0, y0, z0, x1, y1, z1 = shape.bounding_box()
        sizes[part] = (x1 - x0, y1 - y0, z1 - z0)
    if SIZES[name] is None:  # four colors, stacked
        assert set(sizes) == {"water", "forest", "rock", "snow"}
        assert sum(size[2] for size in sizes.values()) == pytest.approx(56, abs=1)
        return
    assert set(sizes) == set(SIZES[name])
    for part, size in SIZES[name].items():
        assert sizes[part] == pytest.approx(size, abs=1), part
