"""Reusable pure-Python modeling, lookdev, framing, and export toolkit for Blender 5.2+ / 5.3.1."""

from __future__ import annotations

import bpy

MIN_BLENDER_VERSION = (5, 2, 0)


def check_blender_version() -> tuple[int, int, int]:
    """Return current Blender version tuple and enforce >= 5.2.0 baseline."""
    ver = tuple(bpy.app.version)
    if ver < MIN_BLENDER_VERSION:
        raise RuntimeError(
            f"blender-dev-studio requires Blender >= {MIN_BLENDER_VERSION}, got {ver}"
        )
    return ver


from . import camera, export, lighting, materials, mesh, placement, scene, uv

__all__ = [
    "MIN_BLENDER_VERSION",
    "check_blender_version",
    "scene",
    "mesh",
    "placement",
    "uv",
    "materials",
    "lighting",
    "camera",
    "export",
]
