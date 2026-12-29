"""Run macOS's own photogrammetry through a small Swift helper, compiled on first use."""

from __future__ import annotations

import hashlib
import platform
import shutil
import subprocess
import threading
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

_SOURCE = Path(__file__).with_name("capture.swift")
_COMPILE_TIMEOUT_S = 300
PHOTOS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff"}
VIDEOS = {".mov", ".mp4", ".m4v"}
#: Frames taken from a video per frame used: the sharpest of each group is kept.
_CANDIDATES = 3
_SHARPNESS_SIZE = 640


class CaptureError(RuntimeError):
    """macOS couldn't build a model from the pictures."""


class CaptureUnavailableError(RuntimeError):
    """This computer can't do it: not a Mac, no developer tools, or no support."""


def helper(cache: Path) -> Path:
    """Path of the compiled helper, built into ``cache`` if it isn't there yet.

    Raises:
        CaptureUnavailableError: with what is missing.
    """
    if platform.system() != "Darwin":
        raise CaptureUnavailableError("scanning uses macOS's photogrammetry and needs a Mac")
    source = _SOURCE.read_bytes()
    program = cache / f"capture-{hashlib.sha256(source).hexdigest()[:12]}"
    if not program.is_file():
        compiler = shutil.which("swiftc")
        if compiler is None:
            raise CaptureUnavailableError(
                "the Swift compiler is missing; run: xcode-select --install"
            )
        cache.mkdir(parents=True, exist_ok=True)
        building = program.with_suffix(".new")
        done = subprocess.run(  # noqa: S603 - fixed arguments, our own source
            [compiler, "-O", str(_SOURCE), "-o", str(building)],
            capture_output=True,
            text=True,
            timeout=_COMPILE_TIMEOUT_S,
            check=False,
        )
        if done.returncode != 0:
            raise CaptureUnavailableError(f"the Swift helper didn't compile: {done.stderr[-400:]}")
        building.replace(program)
    if _run([str(program), "check"], timeout=60).strip() != "ok":
        raise CaptureUnavailableError("this Mac's graphics chip doesn't support object capture")
    return program


def frames_from_video(program: Path, video: Path, folder: Path, count: int) -> int:
    """Write the ``count`` sharpest, evenly spread frames of ``video``; returns how many."""
    raw = folder / "all"
    raw.mkdir(parents=True)
    _run([str(program), "frames", str(video), str(raw), str(count * _CANDIDATES)], timeout=600)
    frames = sorted(raw.glob("*.jpg"))
    for start in range(0, len(frames), _CANDIDATES):
        best = max(frames[start : start + _CANDIDATES], key=_sharpness)
        best.replace(folder / best.name)
    shutil.rmtree(raw)
    return len(list(folder.glob("*.jpg")))


def build_model(  # noqa: PLR0913 - the options of one external call
    program: Path,
    pictures: Path,
    folder: Path,
    *,
    detail: str,
    isolate: bool,
    timeout: float,
    progress: Callable[[float], None],
) -> Path:
    """Build a mesh from a folder of pictures; returns the OBJ file, y up."""
    folder.mkdir(parents=True, exist_ok=True)
    # With a folder as its target, macOS writes OBJ instead of USDZ.
    command = [str(program), "model", str(pictures), f"{folder}/", detail, "1" if isolate else "0"]
    _run(command, timeout=timeout, progress=progress)
    models = sorted(folder.glob("*.obj"))
    if not models:
        raise CaptureError("macOS reported success but wrote no model")
    return models[0]


def _sharpness(picture: Path) -> float:
    with Image.open(picture) as image:
        image.thumbnail((_SHARPNESS_SIZE, _SHARPNESS_SIZE))
        edges = image.convert("L").filter(ImageFilter.FIND_EDGES)
        return float(np.asarray(edges, dtype=np.float64)[1:-1, 1:-1].var())


def _run(
    command: Sequence[str], *, timeout: float, progress: Callable[[float], None] | None = None
) -> str:
    """Run the helper; its last line says how it ended."""
    lines: list[str] = []
    with subprocess.Popen(  # noqa: S603 - our own program
        command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    ) as process:
        expired = threading.Event()
        timer = threading.Timer(timeout, lambda: (expired.set(), process.kill()))
        timer.start()
        assert process.stdout is not None  # noqa: S101 - PIPE was asked for
        for line in process.stdout:
            word, _, value = line.strip().partition(" ")
            if word == "progress" and progress:
                progress(float(value))
            elif word != "progress":
                lines.append(line.strip())
        process.wait()
        timer.cancel()
    if expired.is_set():
        raise CaptureError(f"stopped after {timeout:.0f} s; use fewer pictures or --timeout")
    errors = [line for line in lines if line.startswith("error ")]
    if errors or process.returncode != 0:
        raise CaptureError(errors[-1][6:] if errors else "macOS's object capture stopped")
    return "\n".join(lines)
