"""
build.py — Build a standalone executable of the Millionaire game.

Run this script directly with Python. It produces:
  • macOS  → Millionaire.app  (next to this script)
  • Windows → Millionaire.exe (next to this script)
  • Linux  → Millionaire       (next to this script)

Usage:
    python build.py
"""

from __future__ import annotations

import importlib
import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"
DB_FILE = ROOT / "millionaire.db"


def _ensure_pyinstaller() -> None:
    try:
        importlib.import_module("PyInstaller")
        return
    except ImportError:
        pass
    print("[build] Installing PyInstaller…")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])


def _data_arg(src: Path, dest: str) -> str:
    """PyInstaller --add-data uses ':' on macOS/Linux, ';' on Windows."""
    sep = ";" if platform.system() == "Windows" else ":"
    return f"{src}{sep}{dest}"


def _clean(*paths: Path) -> None:
    for p in paths:
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.exists():
            p.unlink()


def main() -> None:
    if not ASSETS_DIR.is_dir():
        sys.exit(f"[build] Missing assets folder: {ASSETS_DIR}")
    if not DB_FILE.is_file():
        sys.exit(f"[build] Missing database: {DB_FILE}")

    _ensure_pyinstaller()

    system = platform.system()
    print(f"[build] Building for {system}…")

    add_data = [
        _data_arg(ASSETS_DIR, "assets"),
        _data_arg(DB_FILE, "."),
    ]
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--name", "Millionaire",
        "--windowed",
        "--add-data", add_data[0],
        "--add-data", add_data[1],
        str(ROOT / "main.py"),
    ]
    subprocess.check_call(cmd, cwd=ROOT)

    dist = ROOT / "dist"

    # Pull the user-facing artefact up to ROOT and clean build leftovers.
    if system == "Darwin":
        out = dist / "Millionaire.app"
        target = ROOT / "Millionaire.app"
        _clean(target)
        shutil.move(str(out), str(target))
        print(f"[build] Done: {target}")
    elif system == "Windows":
        exe = dist / "Millionaire" / "Millionaire.exe"
        target = ROOT / "Millionaire.exe"
        _clean(target)
        shutil.move(str(exe), str(target))
        # On Windows the executable depends on the rest of the dist/Millionaire
        # folder, so move the whole folder next to the .exe.
        folder_target = ROOT / "Millionaire-runtime"
        _clean(folder_target)
        shutil.move(str(dist / "Millionaire"), str(folder_target))
        print(f"[build] Done: {target} (runtime in {folder_target})")
    else:  # Linux
        out = dist / "Millionaire" / "Millionaire"
        target = ROOT / "Millionaire"
        _clean(target)
        shutil.move(str(out), str(target))
        print(f"[build] Done: {target}")

    _clean(ROOT / "build", dist, ROOT / "Millionaire.spec")


if __name__ == "__main__":
    main()
