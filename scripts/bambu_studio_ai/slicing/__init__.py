"""Slice models with the Bambu Studio command line, using Bambu Studio's own profiles.

Profiles are read from the installed Bambu Studio, flattened (the command line does
not follow ``inherits``) and chosen from the profile graph for the printer, nozzle,
quality and material. The printer's start and filament-change G-code are passed
through untouched; print settings can be changed on top. The result is a Bambu Studio
project with G-code, optionally a second file that opens ready to print, and the
slicer's own time and filament estimate.
"""

from bambu_studio_ai.slicing.discovery import Host, find_cli, find_profiles_dir
from bambu_studio_ai.slicing.estimate import Estimate, EstimateError, FilamentUse
from bambu_studio_ai.slicing.listing import printer_options
from bambu_studio_ai.slicing.print_ready import PrintReadyError
from bambu_studio_ai.slicing.profiles import ProfileError, ProfileLibrary
from bambu_studio_ai.slicing.resolve import (
    PLATES,
    PRINTER_FAMILIES,
    QUALITIES,
    PrintRequest,
    ProfileChoice,
    ResolveError,
    printer_key,
    resolve_profiles,
)
from bambu_studio_ai.slicing.runner import (
    GUI_ONLY_SUFFIXES,
    MODEL_SUFFIXES,
    SliceError,
    SliceJob,
    SliceResult,
    run_slice,
)
from bambu_studio_ai.slicing.settings import SettingsError, check_names, parse_settings

__all__ = [
    "GUI_ONLY_SUFFIXES",
    "MODEL_SUFFIXES",
    "PLATES",
    "PRINTER_FAMILIES",
    "QUALITIES",
    "Estimate",
    "EstimateError",
    "FilamentUse",
    "Host",
    "PrintReadyError",
    "PrintRequest",
    "ProfileChoice",
    "ProfileError",
    "ProfileLibrary",
    "ResolveError",
    "SettingsError",
    "SliceError",
    "SliceJob",
    "SliceResult",
    "check_names",
    "find_cli",
    "find_profiles_dir",
    "parse_settings",
    "printer_key",
    "printer_options",
    "resolve_profiles",
    "run_slice",
]
