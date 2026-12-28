"""Checking a model against its print card and a photo."""

import json

import numpy as np
import pytest
import trimesh
from PIL import Image, ImageDraw

import verify
from bambu_studio_ai.verify.card import CardError, read_card
from bambu_studio_ai.verify.holes import find_holes
from bambu_studio_ai.verify.silhouette import PhotoError, match_photo


def drilled(holes, size=(40, 30, 8), sections=48):
    """A plate with vertical holes: (x, y, diameter, depth from the top)."""
    plate = trimesh.creation.box(size)
    drills = []
    for x, y, diameter, depth in holes:
        # Vertices of a coarse circle lie on it, so the measured diameter is the true one.
        drill = trimesh.creation.cylinder(diameter / 2, height=depth + 1, sections=sections)
        drill.apply_translation((x, y, size[2] / 2 - depth / 2 + 0.5))
        drills.append(drill)
    return trimesh.boolean.difference([plate, *drills], engine="manifold")


@pytest.fixture(scope="module")
def plate():
    return drilled([(-12, 0, 4.5, 9), (12, 0, 4.5, 9), (0, 5, 8, 3)])


def test_holes_are_found_and_measured(plate):
    holes = find_holes(plate)
    assert [(round(h.diameter_mm, 2), round(h.depth_mm, 2), h.through) for h in holes] == [
        (8.0, 3.0, False), (4.5, 8.0, True), (4.5, 8.0, True)]
    assert sorted(round(h.centre[0]) for h in holes) == [-12, 0, 12]


@pytest.mark.parametrize("sections", [8, 16, 90])
def test_holes_with_few_or_many_sides(sections):
    (hole,) = find_holes(drilled([(0, 0, 6, 9)], sections=sections))
    assert hole.diameter_mm == pytest.approx(6, abs=0.01)


def test_holes_survive_tilting_the_part(plate):
    tilted = plate.copy()
    tilted.apply_transform(trimesh.transformations.euler_matrix(0.4, 0.7, 0.2))
    assert len(find_holes(tilted)) == 3


def test_pins_slots_and_box_corners_are_not_holes():
    pin = trimesh.creation.cylinder(3, height=10)
    assert find_holes(pin) == []
    slot = trimesh.boolean.difference(
        [trimesh.creation.box((40, 30, 8)),
         trimesh.convex.convex_hull(np.concatenate([
             trimesh.creation.cylinder(3, height=10).vertices + [dx, 0, 0] for dx in (-6, 6)]))],
        engine="manifold")
    assert find_holes(slot) == []
    window = trimesh.boolean.difference(
        [trimesh.creation.box((40, 30, 8)), trimesh.creation.box((10, 10, 10))],
        engine="manifold")
    assert find_holes(window) == []


def run(tmp_path, capsys, mesh, card, *extra):
    model, card_path = tmp_path / "part.stl", tmp_path / "card.json"
    mesh.export(model)
    card_path.write_text(json.dumps(card), encoding="utf-8")
    code = verify.main([str(model), "--card", str(card_path), "--json", *extra])
    return code, json.loads(capsys.readouterr().out)


CARD = {"name": "plate", "size_mm": [30, 8, 40], "bodies": 1, "min_wall_mm": 2,
        "holes": [{"diameter_mm": 4.5, "count": 2, "through": True},
                  {"diameter_mm": 8, "through": False}]}


def test_a_part_as_asked_for_passes(tmp_path, capsys, plate):
    code, result = run(tmp_path, capsys, plate, CARD)
    assert code == 0 and result["passed"] is True and len(result["checks"]) == 5


def test_a_missing_hole_is_caught(tmp_path, capsys):
    code, result = run(tmp_path, capsys, drilled([(-12, 0, 4.5, 9), (0, 5, 8, 3)]), CARD)
    failed = [check for check in result["checks"] if not check["passed"]]
    assert code == 1 and len(failed) == 1
    assert "2 through hole(s) of 4.5 mm" in failed[0]["requirement"]
    assert failed[0]["found"].startswith("1;")


@pytest.mark.parametrize(("change", "text"), [
    ({"size_mm": [30, 8, 40.5]}, "size"), ({"longest_mm": 45}, "longest"),
    ({"bodies": 2}, "separate"), ({"min_wall_mm": 9}, "walls")])
def test_each_requirement_can_fail(tmp_path, capsys, plate, change, text):
    code, result = run(tmp_path, capsys, plate, CARD | change)
    failed = [check["requirement"] for check in result["checks"] if not check["passed"]]
    assert code == 1 and len(failed) == 1 and text in failed[0]


@pytest.mark.parametrize("card", [
    {"sise_mm": [1, 2, 3]}, {"size_mm": [1, 2]}, {"size_mm": [1, 2, 0]}, {"bodies": 0},
    {"holes": [{"count": 2}]}, {"holes": [{"diameter_mm": 4, "colour": "red"}]}, []])
def test_a_wrong_card_is_refused(tmp_path, card):
    path = tmp_path / "card.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    with pytest.raises(CardError, match=r"card\.json"):
        read_card(path)


def tee():
    """A shape whose outline changes with the view: a T with one arm longer."""
    stem = trimesh.creation.box((10, 6, 40))
    arm = trimesh.creation.box((44, 6, 8))
    arm.apply_translation((10, 0, 24))
    return trimesh.util.concatenate([stem, arm])


def photo_of_tee(path, mode="RGB"):
    background = (0, 0, 0, 0) if mode == "RGBA" else (238, 236, 230)
    image = Image.new(mode, (400, 400), background)
    colour = (40, 90, 160) + ((255,) if mode == "RGBA" else ())
    scale, foot = 6, 330
    draw = ImageDraw.Draw(image)
    draw.rectangle((140, foot - 40 * scale, 140 + 10 * scale, foot), fill=colour)
    draw.rectangle((140 - 7 * scale, foot - 48 * scale, 140 + 37 * scale, foot - 40 * scale),
                   fill=colour)
    image.save(path)
    return path


@pytest.mark.parametrize("mode", ["RGB", "RGBA"])
def test_the_outline_of_the_right_shape_matches(tmp_path, mode):
    match = match_photo(tee(), photo_of_tee(tmp_path / "photo.png", mode))
    assert match.overlap > 0.9
    assert abs(match.elevation) <= 10


def test_the_outline_of_another_shape_does_not(tmp_path):
    match = match_photo(trimesh.creation.icosphere(), photo_of_tee(tmp_path / "photo.png"))
    assert match.overlap < 0.6


def test_a_photo_without_a_clear_object_is_refused(tmp_path):
    Image.new("RGB", (100, 100), "white").save(tmp_path / "blank.png")
    with pytest.raises(PhotoError, match="background"):
        match_photo(tee(), tmp_path / "blank.png")


def test_the_photo_is_a_hint_not_a_verdict(tmp_path, capsys):
    tee().export(tmp_path / "tee.stl")
    photo = photo_of_tee(tmp_path / "photo.png")
    assert verify.main([str(tmp_path / "tee.stl"), "--photo", str(photo), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["passed"] is None and result["photo"]["overlap"] > 0.9
    assert (tmp_path / "tee_outline.png").is_file()


def test_arguments_are_checked(tmp_path, capsys):
    with pytest.raises(SystemExit):
        verify.main(["part.stl"])
    capsys.readouterr()
    assert verify.main(["missing.stl", "--card", "card.json", "--json"]) == 2
    assert "error" in json.loads(capsys.readouterr().out)
