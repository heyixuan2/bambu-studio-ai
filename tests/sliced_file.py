"""Build a small sliced 3MF by hand: a mesh plus G-code holding only support lines."""

import json
import zipfile

import numpy as np
import trimesh

LAYER, WIDTH = 0.2, 0.42


def bracket(shelf_mm):
    """A post on a foot with a shelf sticking out to the side, 20 mm above the plate."""
    foot = trimesh.creation.box((14, 14, 3))
    foot.apply_translation((0, 0, 1.5))
    post = trimesh.creation.box((6, 10, 24))
    post.apply_translation((0, 0, 13))
    shelf = trimesh.creation.box((22, 10, shelf_mm))
    shelf.apply_translation((12, 0, 20 + shelf_mm / 2))
    mesh = trimesh.util.concatenate([foot, post, shelf])
    mesh.apply_translation((100, 100, 0))
    return mesh


def support_gcode(x=(110, 121), y=(96, 104), top=19.8, layers=3):
    """Zigzag support lines whose last layer ends just below the shelf."""
    lines = ["; FEATURE: Outer wall", "G1 X90 Y90 E.5", "; FEATURE: Support interface"]
    for layer in range(layers):
        z = top - (layers - 1 - layer) * LAYER
        lines += [f"; Z_HEIGHT: {z:.2f}", f"; LAYER_HEIGHT: {LAYER}", f"; LINE_WIDTH: {WIDTH}"]
        rows = np.arange(y[0], y[1], 0.5)
        lines.append(f"G1 X{x[0]} Y{rows[0]} F9000")
        for i, row in enumerate(rows):
            end = x[1] if i % 2 == 0 else x[0]
            area = LAYER * (WIDTH - LAYER * (1 - np.pi / 4))
            extrude = abs(x[1] - x[0]) * area / (np.pi * (1.75 / 2) ** 2)
            lines += [f"G1 X{end} Y{row} E{extrude:.5f}", f"G1 X{end} Y{row + 0.5} F9000"]
    return "\n".join([*lines, "; FEATURE: Custom", "G1 X0 Y0 E1"])


def write_sliced(path, mesh, gcode, filament="Bambu PLA Basic @BBL A1", kind="PLA"):
    mesh.export(path, file_type="3mf")
    settings = {"filament_settings_id": [filament], "filament_type": [kind]}
    with zipfile.ZipFile(path, "a") as archive:
        archive.writestr("Metadata/project_settings.config", json.dumps(settings))
        if gcode is not None:
            archive.writestr("Metadata/plate_1.gcode", gcode)
    return path
