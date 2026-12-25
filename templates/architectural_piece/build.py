#!/usr/bin/env python3
"""Procedural Architectural Piece template: Modular 2.0m x 0.5m x 3.0m Stone Archway."""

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

TOTAL_W = 2.00
TOTAL_D = 0.50
TOTAL_H = 3.00
PILLAR_W = 0.42
BASE_H = 0.30
LINTEL_H = 0.45


def build(out_dir: Path) -> None:
    col = scene.reset_scene(seed=42, collection_name="Asset")

    mat_stone = materials.make_pbr_material(
        "Arch_Limestone",
        base_color=(0.64, 0.61, 0.55, 1.0),
        metallic=0.0,
        roughness=0.82,
        noise_roughness_var=0.07,
    )
    mat_trim = materials.make_pbr_material(
        "Arch_DarkTrim",
        base_color=(0.34, 0.33, 0.32, 1.0),
        metallic=0.0,
        roughness=0.72,
    )
    mat_bronze = materials.make_pbr_material(
        "Arch_BronzeKeystone",
        base_color=(0.56, 0.42, 0.22, 1.0),
        metallic=0.82,
        roughness=0.36,
    )

    parts: list[bpy.types.Object] = []
    pillar_h = TOTAL_H - BASE_H - LINTEL_H

    # Left & Right plinths + pillars + capitals
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        px = sx * (TOTAL_W * 0.5 - PILLAR_W * 0.5)

        plinth = mesh.make_box(f"Arch_Plinth_{tag}", (PILLAR_W + 0.08, TOTAL_D, BASE_H), col)
        plinth.location = Vector((px, 0.0, BASE_H * 0.5))
        mesh.add_bevel(plinth, width=0.015, segments=2)
        materials.assign_material(plinth, mat_trim)
        parts.append(plinth)

        pillar = mesh.make_box(f"Arch_Pillar_{tag}", (PILLAR_W, TOTAL_D - 0.06, pillar_h), col)
        pillar.location = Vector((px, 0.0, 0.0))
        placement.stack_on(pillar, plinth, overlap=0.005)
        mesh.add_bevel(pillar, width=0.015, segments=2)
        materials.assign_material(pillar, mat_stone)
        parts.append(pillar)

        capital = mesh.make_box(f"Arch_Capital_{tag}", (PILLAR_W + 0.10, TOTAL_D + 0.02, 0.16), col)
        capital.location = Vector((px, 0.0, 0.0))
        placement.stack_on(capital, pillar, overlap=0.04)
        mesh.add_bevel(capital, width=0.012, segments=2)
        materials.assign_material(capital, mat_trim)
        parts.append(capital)

    # Top lintel beam + cornice + central keystone emblem
    lintel = mesh.make_box("Arch_Lintel", (TOTAL_W, TOTAL_D, LINTEL_H * 0.72), col)
    lintel.location = Vector((0.0, 0.0, TOTAL_H - LINTEL_H * 0.64))
    mesh.add_bevel(lintel, width=0.015, segments=2)
    materials.assign_material(lintel, mat_stone)
    parts.append(lintel)

    cornice = mesh.make_box("Arch_Cornice", (TOTAL_W + 0.12, TOTAL_D + 0.08, LINTEL_H * 0.28), col)
    placement.stack_on(cornice, lintel, overlap=0.004)
    mesh.add_bevel(cornice, width=0.012, segments=2)
    materials.assign_material(cornice, mat_trim)
    parts.append(cornice)

    keystone = mesh.make_box("Arch_Keystone", (0.28, TOTAL_D + 0.04, 0.34), col)
    keystone.location = Vector((0.0, 0.0, lintel.location.z - 0.02))
    mesh.add_bevel(keystone, width=0.012, segments=2)
    materials.assign_material(keystone, mat_bronze)
    parts.append(keystone)

    placement.center_xy(parts)
    placement.snap_to_ground(parts, z=0.0)

    for obj in parts:
        mesh.apply_transforms(obj, location=False, rotation=True, scale=True)
        mesh.recalc_normals(obj)
        mesh.shade_smooth_by_angle(obj, angle_deg=35.0)
        uv.smart_unwrap(obj)

    export.save_blend(out_dir / "asset.blend")
    export.export_glb(out_dir / "asset.glb")
    export.write_manifest(out_dir / "manifest.json", {"asset": "architectural_piece", "objects": len(parts)})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    args = parser.parse_args(argv)
    build(Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
