"""Turn a sliced project into the file Bambu Studio opens as already sliced.

A project that still holds its model opens in the editor and has to be sliced again. The
same project without the model opens on the preview with the Print button enabled; it is
what the app writes for "Export plate sliced file" (bbs_3mf.cpp, SaveStrategy::SkipModel).

The command line can write that file itself (``--min-save=1``), but only by slicing again,
and Bambu Studio doesn't place tree supports identically twice. Taking the model out of
the project keeps the G-code that was checked, byte for byte.
"""

from __future__ import annotations

import re
import tempfile
import zipfile
from pathlib import Path
from typing import Final

_MODEL: Final = "3D/3dmodel.model"
_MODEL_SETTINGS: Final = "Metadata/model_settings.config"
_MODEL_FOLDERS: Final = ("3D/Objects/", "3D/_rels/")

_RESOURCES = re.compile(r"<resources>.*</resources>", re.DOTALL)
_BUILD = re.compile(r"<build\b[^>]*>.*</build>", re.DOTALL)
_MODEL_REFERENCES = (
    re.compile(r"[ \t]*<object\b[^>]*>.*?</object>\n?", re.DOTALL),
    re.compile(r"[ \t]*<model_instance>.*?</model_instance>\n?", re.DOTALL),
    re.compile(r"[ \t]*<assemble>.*?</assemble>\n?", re.DOTALL),
)


class PrintReadyError(RuntimeError):
    """The project isn't laid out the way Bambu Studio 2.7 writes it."""


def write_print_ready(project: Path, target: Path) -> None:
    """Copy the sliced ``project`` to ``target`` (a ``.gcode.3mf``) without its model.

    Raises:
        PrintReadyError: the model isn't where it should be, or there is no G-code.
        OSError: ``target`` can't be written.
    """
    with tempfile.TemporaryDirectory(prefix=".bambu-ready-", dir=target.parent) as folder:
        draft = Path(folder) / "ready.3mf"
        with zipfile.ZipFile(project) as source, zipfile.ZipFile(draft, "w") as ready:
            names = set(source.namelist())
            if not {_MODEL, _MODEL_SETTINGS} <= names or not any(
                n.endswith(".gcode") for n in names
            ):
                raise PrintReadyError(f"{project.name} is not a sliced Bambu Studio project")
            for entry in source.infolist():
                name = entry.filename
                if name.startswith(_MODEL_FOLDERS):
                    continue
                data = source.read(entry)
                if name == _MODEL:
                    data = _without_geometry(data.decode("utf-8")).encode("utf-8")
                elif name == _MODEL_SETTINGS:
                    data = _without_references(data.decode("utf-8")).encode("utf-8")
                ready.writestr(entry, data)
        draft.replace(target)


def _without_geometry(model: str) -> str:
    model, resources = _RESOURCES.subn("<resources>\n </resources>", model)
    model, build = _BUILD.subn("<build/>", model)
    if (resources, build) != (1, 1):
        raise PrintReadyError(f"unexpected layout in {_MODEL}")
    return model


def _without_references(settings: str) -> str:
    for pattern in _MODEL_REFERENCES:
        settings = pattern.sub("", settings)
    if "<object" in settings or "<model_instance" in settings:
        raise PrintReadyError(f"unexpected layout in {_MODEL_SETTINGS}")
    return settings
