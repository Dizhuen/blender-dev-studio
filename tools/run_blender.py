#!/usr/bin/env python3
"""Safe headless Blender runner enforcing CLI flag order and --python-exit-code 1."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def find_blender() -> str:
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin

    local_root = REPO_ROOT / ".blender"
    if local_root.is_dir():
        candidates = sorted(local_root.glob("*/blender"), reverse=True)
        for cand in candidates:
            if cand.is_file() and os.access(cand, os.X_OK):
                return str(cand)

    which_bin = shutil.which("blender")
    if which_bin:
        return which_bin

    raise FileNotFoundError(
        "Blender binary not found. Run 'make setup' (bash tools/setup_blender.sh) "
        "or set BLENDER_BIN=/path/to/blender."
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a Python script inside headless Blender with safe CLI ordering."
    )
    parser.add_argument("script", help="Path to Python script to execute in Blender")
    parser.add_argument("--blend", default=None, help="Optional .blend file to open before running script")
    parser.add_argument("--timeout", type=int, default=300, help="Subprocess timeout in seconds")
    parser.add_argument(
        "script_args",
        nargs=argparse.REMAINDER,
        help="Arguments forwarded to the script after '--'",
    )
    args = parser.parse_args()

    blender_bin = find_blender()
    script_path = Path(args.script).resolve()
    if not script_path.is_file():
        print(f"ERROR: Script not found: {script_path}", file=sys.stderr)
        return 2

    cmd = [
        blender_bin,
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
    ]
    if args.blend:
        blend_path = Path(args.blend).resolve()
        if not blend_path.is_file():
            print(f"ERROR: .blend file not found: {blend_path}", file=sys.stderr)
            return 2
        cmd.append(str(blend_path))

    cmd.extend(["-P", str(script_path)])

    extra = list(args.script_args)
    if extra and extra[0] == "--":
        extra = extra[1:]
    if extra:
        cmd.append("--")
        cmd.extend(extra)

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{REPO_ROOT}{os.pathsep}{existing_pp}" if existing_pp else str(REPO_ROOT)

    proc = subprocess.run(cmd, env=env, timeout=args.timeout)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
