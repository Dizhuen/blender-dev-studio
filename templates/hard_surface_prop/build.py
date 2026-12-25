#!/usr/bin/env python3
"""Procedural Hard-Surface Prop template: Bevelled Sci-Fi Supply Crate."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_kit import export, materials, mesh, placement, scene, uv  # noqa: E402

# Parametric dimensions (meters)
BODY_W = 0.80
BODY_D = 0.52
BODY_H = 0.42
LID_H = 0.08
BUMPER_T = 0.05


def build(out_dir: Path) -> None:
    col = scene.reset_scene(seed=42, collection_name="Asset")

    # Materials (3-value contrast + 1 emissive accent)
    mat_paint = materials.make_pbr_material(
        "Crate_PaintedSteel",
        base_color=(0.18, 0.27, 0.34, 1.0),
        metallic=0.25,
        roughness=0.45,
        noise_roughness_var=0.08,
    )
    mat_rubber = materials.make_pbr_material(
        "Crate_CornerRubber",
        base_color=(0.06, 0.07, 0.08, 1.0),
        metallic=0.0,
        roughness=0.78,
    )
    mat_metal = materials.make_pbr_material(
        "Crate_LatchMetal",
        base_color=(0.55, 0.57, 0.60, 1.0),
        metallic=0.88,
        roughness=0.30,
    )
    mat_led = materials.make_pbr_material(
        "Crate_StatusLED",
        base_color=(0.10, 0.85, 0.55, 1.0),
        metallic=0.0,
        roughness=0.20,
        emission_color=(0.15, 0.95, 0.60, 1.0),
        emission_strength=4.0,
    )

    parts: list[bpy.types.Object] = []

    # 1. Main body
    body = mesh.make_box("Crate_Body", (BODY_W, BODY_D, BODY_H), col)
    mesh.add_bevel(body, width=0.018, segments=2)
    materials.assign_material(body, mat_paint)
    parts.append(body)

    # 2. Lid stacked cleanly on body
    lid = mesh.make_box("Crate_Lid", (BODY_W * 0.96, BODY_D * 0.94, LID_H), col)
    placement.stack_on(lid, body, overlap=0.004)
    mesh.add_bevel(lid, width=0.014, segments=2)
    materials.assign_material(lid, mat_paint)
    parts.append(lid)

    # 3. Four corner bumpers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tag = f"{'R' if sx > 0 else 'L'}{'B' if sy > 0 else 'F'}"
            bumper = mesh.make_box(f"Crate_Bumper_{tag}", (0.12, 0.12, BODY_H + 0.02), col)
            bumper.location = Vector((
                sx * (BODY_W * 0.5 - 0.045),
                sy * (BODY_D * 0.5 - 0.045),
                0.0,
            ))
            mesh.add_bevel(bumper, width=0.012, segments=2)
            materials.assign_material(bumper, mat_rubber)
            parts.append(bumper)

    # 4. Front twin metal latches
    for idx, lx in enumerate((-0.20, 0.20)):
        latch = mesh.make_box(f"Crate_Latch_{idx}", (0.06, 0.035, 0.13), col)
        latch.location = Vector((lx, -BODY_D * 0.5 - 0.01, BODY_H * 0.5 - 0.01))
        mesh.add_bevel(latch, width=0.005, segments=2)
        materials.assign_material(latch, mat_metal)
        parts.append(latch)

    # 5. Side carry handles
    for side, sx in (("L", -1.0), ("R", 1.0)):
        handle = mesh.make_box(f"Crate_Handle_{side}", (0.035, 0.18, 0.04), col)
        handle.location = Vector((sx * (BODY_W * 0.5 + 0.012), 0.0, BODY_H * 0.15))
        mesh.add_bevel(handle, width=0.006, segments=2)
        materials.assign_material(handle, mat_metal)
        parts.append(handle)

    # 6. Front status LED bar
    led = mesh.make_box("Crate_LED", (0.14, 0.015, 0.022), col)
    led.location = Vector((0.0, -BODY_D * 0.5 - 0.004, BODY_H * 0.22))
    materials.assign_material(led, mat_led)
    parts.append(led)

    # Align cleanly to world X=0, Y=0, Z=0
    placement.center_xy(parts)
    placement.snap_to_ground(parts, z=0.0)

    # Finalize transforms, normals, smooth shading, and UVs
    for obj in parts:
        mesh.apply_transforms(obj, location=False, rotation=True, scale=True)
        mesh.recalc_normals(obj)
        mesh.shade_smooth_by_angle(obj, angle_deg=35.0)
        uv.smart_unwrap(obj)

    export.save_blend(out_dir / "asset.blend")
    export.export_glb(out_dir / "asset.glb")
    export.write_manifest(out_dir / "manifest.json", {"asset": "hard_surface_prop", "objects": len(parts)})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    args = parser.parse_args(argv)
    build(Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
