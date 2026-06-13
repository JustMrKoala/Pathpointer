#!/usr/bin/env python3
"""Build a standalone Windows executable with PyInstaller."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "Pathpointer.spec"


def main() -> None:
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)]
    print(">", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

    exe = ROOT / "dist" / "Pathpointer.exe"
    if not exe.exists():
        raise SystemExit("Build finished but Pathpointer.exe was not found.")
    print(f"\nBuild complete: {exe} ({exe.stat().st_size / 1_048_576:.1f} MB)")


if __name__ == "__main__":
    main()