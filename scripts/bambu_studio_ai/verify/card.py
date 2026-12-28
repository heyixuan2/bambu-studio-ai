"""The print card: what the user asked for, written down before modelling starts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from bambu_studio_ai import _json

SIZE_TOLERANCE_MM = 0.2
_KEYS = frozenset(
    {"name", "purpose", "printer", "nozzle", "material", "size_mm", "longest_mm", "tolerance_mm",
     "holes", "bodies", "min_wall_mm", "loads", "photo", "notes"}
)  # fmt: skip
_HOLE_KEYS = frozenset({"diameter_mm", "count", "tolerance_mm", "through"})
_AXES = 3


class CardError(ValueError):
    """The print card can't be used; the message says which entry is wrong."""


@dataclass(frozen=True)
class HoleRequest:
    """Round holes the part must have."""

    diameter_mm: float
    count: int
    tolerance_mm: float
    through: bool | None
    """``None`` if the card doesn't say whether they go all the way through."""


@dataclass(frozen=True)
class PrintCard:
    """The entries of a print card that can be checked on a model."""

    name: str
    size_mm: tuple[float, float, float] | None
    longest_mm: float | None
    """For shapes where only the overall size matters."""
    tolerance_mm: float
    holes: tuple[HoleRequest, ...]
    bodies: int
    min_wall_mm: float | None
    printer: str
    nozzle: float | None
    material: str


def read_card(path: Path) -> PrintCard:
    """Read a print card (JSON).

    Raises:
        CardError: it can't be read, or an entry is missing, misspelt or not possible.
    """
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
        return _parse(_json.obj(data, path.name), path.name)
    except (OSError, ValueError) as error:
        message = str(error) if isinstance(error, _json.DataFileError) else f"{path.name}: {error}"
        raise CardError(message) from error


def _parse(data: _json.JsonObject, where: str) -> PrintCard:
    _refuse_unknown(data, _KEYS, where)
    size = _json.numbers(data, "size_mm", where, _AXES) if "size_mm" in data else None
    for edge in size or ():
        _positive(edge, f"{where}: size_mm")
    tolerance = _optional(data, "tolerance_mm", where) or SIZE_TOLERANCE_MM
    bodies = _json.integer(data, "bodies", where) if "bodies" in data else 1
    if bodies < 1:
        raise CardError(f"{where}: bodies must be at least 1")
    holes = _json.items(data["holes"], f"{where}: holes") if "holes" in data else []
    return PrintCard(
        name=_text(data, "name", where) or "part",
        size_mm=(size[0], size[1], size[2]) if size else None,
        longest_mm=_optional(data, "longest_mm", where),
        tolerance_mm=tolerance,
        holes=tuple(_hole(_json.obj(hole, f"{where}: holes"), where) for hole in holes),
        bodies=bodies,
        min_wall_mm=_optional(data, "min_wall_mm", where),
        printer=_text(data, "printer", where),
        nozzle=_optional(data, "nozzle", where),
        material=_text(data, "material", where),
    )


def _hole(data: _json.JsonObject, where: str) -> HoleRequest:
    where = f"{where}: holes"
    _refuse_unknown(data, _HOLE_KEYS, where)
    diameter = _positive(_json.number(_json.field(data, "diameter_mm", where), where), where)
    count = _json.integer(data, "count", where) if "count" in data else 1
    if count < 1:
        raise CardError(f"{where}: count must be at least 1")
    return HoleRequest(
        diameter_mm=diameter,
        count=count,
        tolerance_mm=_optional(data, "tolerance_mm", where) or SIZE_TOLERANCE_MM,
        through=_json.flag(data, "through", where) if "through" in data else None,
    )


def _refuse_unknown(data: _json.JsonObject, known: frozenset[str], where: str) -> None:
    unknown = sorted(set(data) - known)
    if unknown:
        raise CardError(
            f"{where}: unknown entry {', '.join(map(repr, unknown))}; "
            f"possible entries: {', '.join(sorted(known))}"
        )


def _positive(value: float, where: str) -> float:
    if not 0 < value < float("inf"):
        raise CardError(f"{where}: {value:g} must be above 0")
    return value


def _optional(data: _json.JsonObject, key: str, where: str) -> float | None:
    if data.get(key) is None:
        return None
    return _positive(_json.number(data[key], f"{where}: {key}"), f"{where}: {key}")


def _text(data: _json.JsonObject, key: str, where: str) -> str:
    return _json.text(data, key, where) if key in data else ""
