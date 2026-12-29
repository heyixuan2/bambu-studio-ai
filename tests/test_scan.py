"""Video or photos to a closed model (scripts/scan.py)."""

import json
import platform
import shutil

import numpy as np
import pytest
import trimesh
from PIL import Image, ImageFilter

import scan
from bambu_studio_ai.scan import capture
from bambu_studio_ai.scan.clean import ScanError, clean

Y_UP = trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0))


def captured(ground=True, hole=False, scale=0.013):
    """What macOS gives for a cone on a table: open underneath, y up, in odd units, tilted."""
    cone = trimesh.creation.cone(radius=10, height=30, sections=48)
    cone = cone.subdivide().subdivide().subdivide()
    centres = cone.triangles_center
    keep = centres[:, 2] > 0.3
    if hole:
        keep &= ~((centres[:, 0] > 1) & (abs(centres[:, 1]) < 3) & (abs(centres[:, 2] - 12) < 5))
    cone.update_faces(keep)
    parts = [cone]
    if ground:
        table = trimesh.creation.annulus(r_min=9.9, r_max=60, height=0.01, sections=48).subdivide()
        table.update_faces(table.triangles_center[:, 2] > 0)
        table.vertices[:, 2] = 0.004 * np.linalg.norm(table.vertices[:, :2], axis=1)  # curls up
        parts.append(table)
    mesh = trimesh.util.concatenate(parts)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.radians(6 if ground else 0), (1, 1, 0)))
    mesh.apply_transform(Y_UP)
    mesh.apply_scale(scale)
    return mesh


@pytest.mark.parametrize("ground", [True, False])
def test_the_object_is_isolated_closed_and_scaled(ground):
    result = clean(captured(ground), height_mm=60)
    assert result.ground_removed is ground
    assert result.mesh.is_volume and result.mesh.body_count == 1
    assert result.mesh.extents == pytest.approx([40, 40, 60], rel=0.06)
    assert result.mesh.bounds[0] == pytest.approx([-20, -20, 0], abs=1.5)
    assert result.mesh.volume == pytest.approx(np.pi * 20**2 * 60 / 3, rel=0.08)
    assert result.patched_pct < 1


def test_a_side_that_was_not_seen_is_closed_and_reported():
    result = clean(captured(hole=True), height_mm=60)
    assert result.mesh.is_volume and result.patched_pct > 3


def test_only_a_table_is_not_an_object():
    table = trimesh.creation.box((100, 0.001, 100)).subdivide().subdivide()
    table.update_faces(table.triangles_center[:, 1] > 0)
    with pytest.raises(ScanError):
        clean(table, 50)


def test_the_sharpest_frame_of_each_group_is_kept(tmp_path, monkeypatch):
    noise = Image.fromarray(np.random.default_rng(0).integers(0, 255, (120, 160), dtype=np.uint8))

    def run(command, *, timeout, progress=None):
        for index in range(int(command[4])):
            sharp = index % 3 == index // 3 % 3
            picture = noise if sharp else noise.filter(ImageFilter.GaussianBlur(3))
            picture.save(f"{command[3]}/frame{index:04d}.jpg")
        return "done"

    monkeypatch.setattr(capture, "_run", run)
    assert capture.frames_from_video("tool", tmp_path / "a.mov", tmp_path / "frames", 4) == 4
    assert sorted(path.name for path in (tmp_path / "frames").iterdir()) == [
        "frame0000.jpg", "frame0004.jpg", "frame0008.jpg", "frame0009.jpg"]


def test_other_systems_are_told_it_needs_a_mac(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    video = tmp_path / "a.mov"
    video.write_bytes(b"x")
    assert scan.main([str(video), "--height", "50", "--json"]) == 3
    assert "needs a Mac" in json.loads(capsys.readouterr().out)["error"]["message"]


@pytest.fixture
def photos(tmp_path):
    folder = tmp_path / "photos"
    folder.mkdir()
    for index in range(20):
        (folder / f"{index}.jpg").write_bytes(b"x")
    return folder


def test_photos_to_a_file(photos, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(capture, "helper", lambda cache: "tool")

    def build(program, pictures, folder, **options):
        folder.mkdir()
        captured().export(folder / "baked.obj")
        options["progress"](0.6)
        return folder / "baked.obj"

    monkeypatch.setattr(capture, "build_model", build)
    out = tmp_path / "figure.stl"
    assert scan.main([str(photos), "--height", "60", "-o", str(out), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["pictures"] == 20 and result["ground_removed"] and result["size_mm"][2] == 60
    assert trimesh.load(out).is_watertight


def test_a_failed_capture_is_explained(photos, monkeypatch, capsys):
    monkeypatch.setattr(capture, "helper", lambda cache: "tool")

    def build(*args, **options):
        raise capture.CaptureError("too few features")

    monkeypatch.setattr(capture, "build_model", build)
    assert scan.main([str(photos), "--height", "60"]) == 1
    assert "too few features" in capsys.readouterr().err


@pytest.mark.parametrize("arguments", [
    ["missing.mov"], ["empty"], ["notes.txt"], ["a.mov", "--frames", "5"], ["a.mov", "-o", "x.png"]])
def test_bad_arguments(tmp_path, monkeypatch, arguments, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "empty").mkdir()
    for name in ("notes.txt", "a.mov"):
        (tmp_path / name).write_bytes(b"x")
    assert scan.main([*arguments, "--height", "50"]) == 2


@pytest.mark.skipif(platform.system() != "Darwin" or not shutil.which("swiftc"), reason="needs a Mac")
def test_the_helper_compiles_and_reports_errors(tmp_path):
    try:
        program = capture.helper(tmp_path)
    except capture.CaptureUnavailableError as e:
        assert "graphics chip" in str(e)  # a virtual machine, such as a CI runner
        return
    assert capture.helper(tmp_path) == program
    (tmp_path / "none").mkdir()
    with pytest.raises(capture.CaptureError):
        capture.build_model(program, tmp_path / "none", tmp_path / "out", detail="preview",
                            isolate=False, timeout=60, progress=lambda share: None)


def test_a_stuck_helper_is_stopped():
    with pytest.raises(capture.CaptureError, match="stopped after"):
        capture._run(["python3" if shutil.which("python3") else "python", "-c",
                      "import time; time.sleep(30)"], timeout=0.5)
