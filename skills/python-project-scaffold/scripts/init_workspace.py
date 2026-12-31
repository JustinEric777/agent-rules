"""Compatibility forwarding bridge to sibling engineering-workspace.

Preserves seamless 0.7.0 -> 0.8.0 upgrades when an existing 0.7.0 project's
plan/tools/workspace.py delegates to python-project-scaffold/scripts/init_workspace.py.
"""

import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TARGET = BASE.parent / "engineering-workspace/scripts/init_workspace.py"


def main():
    if not TARGET.is_file():
        sys.exit(
            "missing sibling engineering-workspace skill; "
            "install engineering-workspace or pass --kit"
        )
    cmd = [
        sys.executable,
        "-I",
        "-B",
        str(TARGET),
        *sys.argv[1:],
    ]
    if "--python-kit" not in sys.argv[1:]:
        cmd.extend(["--python-kit", str(BASE)])
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
