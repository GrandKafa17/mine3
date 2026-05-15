"""
main.py — Entry point for Who Wants to Be a Millionaire.

Auto-installs missing Python dependencies (pygame, Pillow) the first time
the game is launched. Bundled .exe / .app builds skip this step.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path


# Map import-name → pip package name (they differ for Pillow → PIL).
_REQUIRED = {
    "pygame": "pygame>=2.5",
    "PIL":    "Pillow>=10.0",
}


def _running_frozen() -> bool:
    """True when running from a PyInstaller .exe / .app — deps are already
    embedded so we must NOT try to call pip."""
    return getattr(sys, "frozen", False)


def _missing_packages() -> list[str]:
    missing: list[str] = []
    for import_name, pip_spec in _REQUIRED.items():
        try:
            importlib.import_module(import_name)
        except ImportError:
            missing.append(pip_spec)
    return missing


def _install(specs: list[str]) -> bool:
    print(f"[setup] Installing missing dependencies: {', '.join(specs)}")
    req_file = Path(__file__).parent / "requirements.txt"
    cmd = [sys.executable, "-m", "pip", "install"]
    if req_file.exists():
        cmd += ["-r", str(req_file)]
    else:
        cmd += specs
    try:
        subprocess.check_call(cmd)
        return True
    except subprocess.CalledProcessError as exc:
        print(f"[setup] pip install failed: {exc}", file=sys.stderr)
        print("[setup] Please run manually:\n"
              f"    {sys.executable} -m pip install -r requirements.txt",
              file=sys.stderr)
        return False


def _bootstrap() -> None:
    if _running_frozen():
        return
    missing = _missing_packages()
    if not missing:
        return
    if not _install(missing):
        sys.exit(1)
    # Verify after install
    still_missing = _missing_packages()
    if still_missing:
        print(f"[setup] Still missing after install: {still_missing}",
              file=sys.stderr)
        sys.exit(1)


def main() -> None:
    _bootstrap()
    # Imports happen AFTER bootstrap so the modules exist on first run.
    from database import initialise_database
    from ui_manager import App
    initialise_database()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
