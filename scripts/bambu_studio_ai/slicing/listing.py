"""What a printer can be sliced with: its qualities, layer heights, materials and presets."""

from __future__ import annotations

from bambu_studio_ai.slicing.profiles import ProfileLibrary
from bambu_studio_ai.slicing.resolve import (
    PRINTER_FAMILIES,
    QUALITIES,
    compatible,
    find_filament,
    find_machine,
    find_process,
    layer_heights,
    material_types,
)


def printer_options(library: ProfileLibrary, printer: str, nozzle_mm: float) -> dict[str, object]:
    """The choices ``slice.py`` accepts for one printer (a key of ``PRINTER_FAMILIES``).

    Raises:
        ResolveError: this Bambu Studio has no such printer or nozzle.
    """
    machine = find_machine(library, PRINTER_FAMILIES[printer], nozzle_mm)
    processes = compatible(library, "process", machine[0])
    filaments = compatible(library, "filament", machine[0])
    return {
        "printer": printer,
        "machine_profile": machine[0],
        "qualities": {q: find_process(library, machine, q)[0] for q in QUALITIES},
        "layer_heights_mm": [float(h) for h in layer_heights(processes)],
        "materials": material_types(filaments),
        "default_filament": find_filament(library, machine, None)[0],
    }
