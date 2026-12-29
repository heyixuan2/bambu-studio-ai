# pyright: basic, reportMissingImports=false
"""Runs a modelling script inside Blender and saves the objects it leaves behind.

Started by ``build.py`` as ``blender --background --python blender_harness.py -- SCRIPT
OUTPUT_FOLDER``. One Blender unit is one millimetre.
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Any

import bpy
import numpy as np

SOLID_TYPES = {"MESH", "META", "CURVE", "SURFACE", "FONT"}


def main(script: str, folder: Path) -> None:
    """Run ``script`` in an empty scene and write one mesh per object it leaves."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(Path(script).parent))
    result = runpy.run_path(script, run_name="__main__").get("result")
    if isinstance(result, dict):
        pieces = {
            str(name): made if isinstance(made, (list, tuple)) else [made]
            for name, made in result.items()
        }
    else:
        pieces = {
            "": [
                o
                for o in bpy.context.scene.objects
                if o.type in SOLID_TYPES and not o.hide_render and o.visible_get()
            ]
        }
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    listing = []
    for piece, objects in pieces.items():
        for made in objects:
            saved = save(made, graph, folder / f"{len(listing)}.npz")
            if saved:
                listing.append({"piece": piece, "name": made.name, "mesh": saved, "step": None})
    if not listing:
        sys.exit("the script left no visible object with faces in the scene")
    (folder / "parts.json").write_text(json.dumps(listing), encoding="utf-8")


def save(made: Any, graph: Any, path: Path) -> str | None:  # noqa: ANN401 (bpy has no types)
    """Write the object as Blender would render it: modifiers applied, in world coordinates."""
    final = made.evaluated_get(graph)
    mesh = final.to_mesh()
    if mesh is None or not mesh.polygons:
        return None
    mesh.calc_loop_triangles()
    vertices = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", vertices)
    faces = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", faces)
    slots = np.empty(len(mesh.loop_triangles), dtype=np.int32)
    mesh.loop_triangles.foreach_get("material_index", slots)
    world = np.array(final.matrix_world)
    vertices = vertices.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
    faces = faces.reshape(-1, 3)
    if float(np.linalg.det(world[:3, :3])) < 0:  # mirrored by a negative scale
        faces = faces[:, ::-1]
    data = {"vertices": vertices, "faces": faces}
    palette = [colour_of(slot.material) for slot in final.material_slots]
    if any(palette):
        table = np.array([colour or (0.8, 0.8, 0.8) for colour in palette])
        data["colours"] = table[np.clip(slots, 0, len(table) - 1)]
    np.savez(path, **data)
    final.to_mesh_clear()
    return path.name


def colour_of(material: Any) -> tuple[float, ...] | None:  # noqa: ANN401 (bpy has no types)
    """The material's base colour (linear RGB), or None."""
    if material is None:
        return None
    if material.node_tree:
        for node in material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                return tuple(node.inputs["Base Color"].default_value)[:3]
    return tuple(material.diffuse_color)[:3]


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    main(arguments[0], Path(arguments[1]))
