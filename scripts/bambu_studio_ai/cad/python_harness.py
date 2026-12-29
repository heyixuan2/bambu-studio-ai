# pyright: basic, reportMissingImports=false
"""Runs a modelling script and saves its ``result``; started by ``build.py``, not imported.

Usage: python_harness.py SCRIPT OUTPUT_FOLDER
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Any

import numpy as np

#: How far the triangles may stray from a curved CAD surface: a tenth of a print line.
_CURVE_TOLERANCE_MM = 0.02
_CURVE_ANGLE_RAD = 0.15


def main(script: str, folder: Path) -> None:
    """Run ``script`` and write one mesh per piece of its ``result``."""
    sys.argv = [script]
    # Import from the script's folder, not from this one.
    sys.path[0] = str(Path(script).parent)
    result = runpy.run_path(script, run_name="__main__").get("result")
    if result is None:
        sys.exit("the script must leave its shape in a variable called `result`")
    pieces: dict[str, Any] = result if isinstance(result, dict) else {"": result}
    listing: list[dict[str, object]] = []
    for number, (name, shape) in enumerate(pieces.items()):
        step = folder / f"{number}.step"
        vertices, faces = _mesh(shape, step)
        np.savez(folder / f"{number}.npz", vertices=vertices, faces=faces)
        listing.append(
            {"piece": str(name), "name": str(name) or "result", "mesh": f"{number}.npz",
             "step": step.name if step.is_file() else None}
        )  # fmt: skip
    (folder / "parts.json").write_text(json.dumps(listing), encoding="utf-8")


def _mesh(shape: Any, step: Path) -> tuple[Any, Any]:  # noqa: ANN401 (any of three libraries)
    """Vertices and triangles of a manifold3d, trimesh or build123d shape."""
    if hasattr(shape, "to_mesh") and hasattr(shape, "status"):  # manifold3d
        if shape.is_empty():
            sys.exit(f"the shape is empty ({shape.status()}): check the subtractions")
        mesh = shape.to_mesh()
        return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
    if hasattr(shape, "vertices") and hasattr(shape, "faces") and not callable(shape.faces):
        return np.asarray(shape.vertices), np.asarray(shape.faces)
    shape = getattr(shape, "part", shape)  # build123d's BuildPart keeps its solid in .part
    if not hasattr(shape, "tessellate"):
        sys.exit(
            f"`result` is a {type(shape).__name__}; it must be a build123d part, a manifold3d "
            "Manifold, a trimesh Trimesh, or a dict of named pieces"
        )
    vertices, faces = shape.tessellate(_CURVE_TOLERANCE_MM, _CURVE_ANGLE_RAD)
    import build123d  # noqa: PLC0415 (only there when the script uses it)

    build123d.export_step(shape, str(step))
    return np.array([tuple(vertex) for vertex in vertices]), np.array(faces)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
