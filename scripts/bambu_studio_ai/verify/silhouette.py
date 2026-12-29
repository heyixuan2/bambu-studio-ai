"""Compare the outline of a model with the outline of the object in a photo.

The model is looked at from all around; the view whose outline overlaps the photo's most is
the answer. Size, position and lens distortion are ignored, so this says whether the overall
shape is right, not whether details are. It is a hint for the user's own eye, never a veto.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from numpy.typing import NDArray
from PIL import Image, ImageDraw, ImageFilter

from bambu_studio_ai.mesh import _backend
from bambu_studio_ai.mesh._backend import BoolArray, FloatArray

_CANVAS = 128
_MARGIN = 4
_SAMPLES = 60_000
_AZIMUTHS = range(0, 360, 10)
_ELEVATIONS = (-10, 0, 10, 20, 35, 50, 70, 90)
_PHOTO_EDGE = 512
#: Colour distance (0-441) from the photo's border below which a pixel is background.
_BACKGROUND_DISTANCE = 42.0
_MIN_SHARE, _MAX_SHARE = 0.02, 0.9
_OPAQUE = 128
_TILE = 360


class PhotoError(ValueError):
    """The object can't be told apart from the photo's background."""


@dataclass(frozen=True)
class Match:
    """The view of the model that fits the photo best."""

    overlap: float
    """Shared area of both outlines divided by their joint area, 0 to 1."""
    azimuth: int
    elevation: int
    photo: BoolArray
    model: BoolArray


def match_photo(mesh: trimesh.Trimesh, photo: Path) -> Match:
    """Find the view of ``mesh`` whose outline is most like the object in ``photo``.

    Raises:
        PhotoError: the object can't be separated from the background.
        OSError: the photo can't be read.
    """
    wanted = _framed(_object_mask(photo))
    points, _ = _backend.sample_surface(mesh, _SAMPLES, seed=0)
    best: Match | None = None
    for elevation in _ELEVATIONS:
        for azimuth in _AZIMUTHS:
            outline = _outline(points, azimuth, elevation)
            overlap = float((wanted & outline).sum() / (wanted | outline).sum())
            if best is None or overlap > best.overlap:
                best = Match(overlap, azimuth, elevation, wanted, outline)
    if best is None:
        raise PhotoError("no view to compare")
    return best


def save_overlay(match: Match, path: Path) -> None:
    """Draw both outlines on top of each other: grey shared, blue photo only, red model only."""
    picture = np.full((*match.photo.shape, 3), 255, dtype=np.uint8)
    picture[match.photo & match.model] = (170, 176, 184)
    picture[match.photo & ~match.model] = (47, 111, 237)
    picture[~match.photo & match.model] = (222, 60, 50)
    image = Image.fromarray(picture).resize((_TILE, _TILE), Image.Resampling.NEAREST)
    sheet = Image.new("RGB", (_TILE, _TILE + 24), "white")
    sheet.paste(image, (0, 24))
    label = "grey: both   blue: photo only   red: model only"
    ImageDraw.Draw(sheet).text((8, 6), label, fill="black")
    sheet.save(path)


def _object_mask(photo: Path) -> BoolArray:
    """The object's pixels: from transparency if there is any, otherwise by colour."""
    with Image.open(photo) as opened:
        opened.thumbnail((_PHOTO_EDGE, _PHOTO_EDGE))
        image = opened.convert("RGBA")
    pixels = np.asarray(image, dtype=np.float64)
    solid = pixels[:, :, 3] >= _OPAQUE
    mask = solid if not solid.all() else _by_colour(pixels[:, :, :3])
    share = float(mask.mean())
    if not _MIN_SHARE <= share <= _MAX_SHARE:
        raise PhotoError(
            f"can't tell the object in {photo.name} from its background; use a photo on a plain "
            "background, or cut the object out and save it as a PNG with transparency"
        )
    return mask


def _by_colour(pixels: FloatArray) -> BoolArray:
    """Everything that isn't connected to the border by background-coloured pixels."""
    border = np.concatenate([pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]])
    plain = np.median(border, axis=0)
    like = np.sqrt(((pixels - plain) ** 2).sum(axis=2)) < _BACKGROUND_DISTANCE
    # Flood from a frame added around the picture, so every edge is a starting point.
    flood = Image.fromarray(np.pad(np.where(like, 0, 255), 1).astype(np.uint8)).copy()
    ImageDraw.floodfill(flood, (0, 0), 128)
    mask = np.asarray(flood)[1:-1, 1:-1] != 128  # noqa: PLR2004 (the flood colour)
    cleaned = Image.fromarray(np.where(mask, 255, 0).astype(np.uint8))
    cleaned = cleaned.filter(ImageFilter.MedianFilter(5))
    return np.asarray(cleaned) > 0


def _framed(mask: BoolArray) -> BoolArray:
    """Crop to the object and scale it to fill the canvas."""
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    cropped = mask[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]
    height, width = cropped.shape
    scale = (_CANVAS - 2 * _MARGIN) / max(height, width)
    size = max(1, round(width * scale)), max(1, round(height * scale))
    image = Image.fromarray(np.where(cropped, 255, 0).astype(np.uint8)).resize(size)
    canvas = Image.new("L", (_CANVAS, _CANVAS))
    canvas.paste(image, ((_CANVAS - size[0]) // 2, (_CANVAS - size[1]) // 2))
    return np.asarray(canvas) >= _OPAQUE


def _outline(points: FloatArray, azimuth: int, elevation: int) -> BoolArray:
    """The model's outline from one direction, scaled like the photo's."""
    turn, tilt = np.radians(azimuth), np.radians(elevation)
    right = np.array([np.cos(turn), np.sin(turn), 0.0])
    up = np.array([np.sin(turn) * np.sin(tilt), -np.cos(turn) * np.sin(tilt), np.cos(tilt)])
    flat = np.stack([points @ right, -(points @ up)], axis=1)
    low, high = flat.min(axis=0), flat.max(axis=0)
    span = _CANVAS - 2 * _MARGIN - 1
    scaled = (flat - (low + high) / 2) * span / float((high - low).max()) + (_CANVAS - 1) / 2
    cells = np.round(scaled).astype(np.int64)
    canvas: NDArray[np.uint8] = np.zeros((_CANVAS, _CANVAS), dtype=np.uint8)
    canvas[cells[:, 1], cells[:, 0]] = 255
    # The dots are dense; closing joins the last gaps without growing the outline.
    image = Image.fromarray(canvas).filter(ImageFilter.MaxFilter(3))
    return np.asarray(image.filter(ImageFilter.MinFilter(3))) > 0
