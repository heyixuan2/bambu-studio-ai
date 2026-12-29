"""The environment Bambu Studio's command line runs in.

On macOS the command line is the app itself, and the system treats it as such: if Bambu
Studio last ended in a crash or was force quit, macOS asks whether to reopen its windows
before any of its code runs. From a script nobody sees the question, and the process waits
for ever. Giving each run a home folder of its own avoids that: there is no earlier session
to restore. It also keeps command-line runs away from the user's own app settings. The
presets are always passed as files, so nothing is needed from the real home folder.
"""

from __future__ import annotations

import os
import platform
from pathlib import Path

_HOME_VARIABLE = "CFFIXED_USER_HOME"  # read by CoreFoundation, so only macOS looks at it


def cli_environment(scratch: Path) -> dict[str, str]:
    """Environment variables for one command-line run that may use ``scratch`` freely."""
    environment = dict(os.environ)
    if platform.system() == "Darwin":
        home = scratch / "home"
        home.mkdir(parents=True, exist_ok=True)
        environment[_HOME_VARIABLE] = str(home)
    return environment
