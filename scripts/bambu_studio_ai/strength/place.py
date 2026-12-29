"""Say where a point of the part is, in words someone holding the print understands."""

from __future__ import annotations

import numpy as np

from bambu_studio_ai.strength._sparse import FloatArray

_THIRD = 1 / 3


def describe_place(point: FloatArray, triangles: FloatArray) -> str:
    """``"at the right, near the front, 4 mm up (x +52, y -31 from the middle)"``.

    Sides are seen from the front of the printer, with the part standing as it is printed.
    ``point`` and ``triangles`` use the same coordinates.
    """
    corners = triangles.reshape(-1, 3)
    low, high = corners.min(axis=0), corners.max(axis=0)
    size = np.maximum(high - low, 1e-9)
    across, deep = ((point - low) / size)[:2]
    x, y = (point - (low + high) / 2)[:2]
    side = _word(across, "at the left", "at the right")
    end = _word(deep, "near the front", "near the back")
    words = ", ".join(filter(None, (side, end))) or "in the middle"
    up = max(0.0, float(point[2] - low[2]))
    return f"{words}, {up:.0f} mm up (x {_signed(x)}, y {_signed(y)} from the middle)"


def _word(share: float, low: str, high: str) -> str:
    return low if share < _THIRD else high if share > 1 - _THIRD else ""


def _signed(value: float) -> str:
    return f"{round(float(value)):+d}" if round(float(value)) else "0"
