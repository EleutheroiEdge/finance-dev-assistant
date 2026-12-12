"""Build/install in a disposable native venv on every supported OS.

FINASSIST_HISTORICAL_WHEELS, when set, names an absolute folder kept between runs for the pinned
historical wheels, which CI restores from its cache. Every wheel there is still checked against the
manifest's size and SHA-256 before use, so a stale or altered file fails the check.
"""

import os
from pathlib import Path
import sys
import tempfile
import venv

from ci_install import build_wheel, install_requirements, install_wheel, run
from upgrade_smoke import exercise_upgrades

kept = os.environ.get("FINASSIST_HISTORICAL_WHEELS", "")
if kept and not Path(kept).is_absolute():  # On Windows a path needs its drive, on every Python version.
    raise SystemExit("FINASSIST_HISTORICAL_WHEELS must be an absolute path")

with tempfile.TemporaryDirectory(prefix="finassist-install-") as directory:
    root = Path(directory)
    wheel = build_wheel(root / "wheels")
    environment = root / "environment"
    venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    install_requirements(python)
    install_wheel(python, wheel)
    run(python, "scripts/package_smoke.py", "examples")
    run(python, "scripts/model_gate_smoke.py")
    exercise_upgrades(wheel, root / "upgrades", cache=Path(kept) if kept else None)
