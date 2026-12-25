#!/usr/bin/env python3
"""Procedural Environment Asset template: Stylized Boulder & Crystal Cluster."""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_kit import export, materials, mesh, placement, scene, uv  # noqa: E402


def _make_stylized_rock(name: str, radius: float, seed: int, scale_vec: tuple[float, float, float], col) -> bpy.types.Object:
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for v in bm.verts:
        jitter = 1.0 + rng.uniform(-0.18, 0.18)
        v.co.x *= scale_vec[0] * jitter
        v.co.y *= scale_vec[1] * jitter
        # Flatten bottom slightly so rock seats naturally on terrain
        if v.co.z < -radius * 0.35:
            v.co.z = -radius * 0.35
        else:
            v.co.z *= scale_vec[2] * jitter
    return mesh.create_bmesh_object(name, bm, col)


def build(out_dir: Path) -> None:
    col = scene.reset_scene(seed=42, collection_name="Asset")

    mat_rock = materials.make_pbr_material(
        "Env_GraniteRock",
        base_color=(0.30, 0.32, 0.34, 1.0),
        metallic=0.0,
        roughness=0.84,
        noise_roughness_var=0.08,
    )
    mat_moss = materials.make_pbr_material(
        "Env_MossCap",
        base_color=(0.18, 0.34, 0.14, 1.0),
        metallic=0.0,
        roughness=0.88,
    )
    mat_crystal = materials.make_pbr_material(
        "Env_ManaCrystal",
        base_color=(0.20, 0.72, 0.92, 1.0),
        metallic=0.05,
        roughness=0.14,
        coat_weight=0.5,
        emission_color=(0.18, 0.65, 0.95, 1.0),
        emission_strength=1.4,
    )

    parts: list[bpy.types.Object] = []

    # Primary boulder + 2 secondary rocks
    rock_main = _make_stylized_rock("Env_Rock_Main", 0.62, 101, (1.15, 0.92, 0.85), col)
    materials.assign_material(rock_main, mat_rock)
    parts.append(rock_main)

    rock_sub1 = _make_stylized_rock("Env_Rock_Sub1", 0.36, 202, (1.05, 0.95, 0.78), col)
    rock_sub1.location = Vector((0.55, -0.25, -0.10))
    materials.assign_material(rock_sub1, mat_rock)
    parts.append(rock_sub1)

    rock_sub2 = _make_stylized_rock("Env_Rock_Sub2", 0.28, 303, (1.2, 0.85, 0.65), col)
    rock_sub2.location = Vector((-0.52, 0.22, -0.14))
    materials.assign_material(rock_sub2, mat_moss)
    parts.append(rock_sub2)

    # 3 faceted crystal shards emerging from the cluster
    crystal_specs = [
        ("Env_Crystal_1", 0.11, 0.015, 0.62, (0.14, -0.05, 0.38), (0.12, 0.18, 0.2)),
        ("Env_Crystal_2", 0.08, 0.012, 0.44, (0.30, -0.14, 0.26), (-0.15, 0.32, 0.8)),
        ("Env_Crystal_3", 0.07, 0.010, 0.36, (-0.18, -0.12, 0.24), (0.20, -0.28, -0.5)),
    ]
    for cname, r1, r2, depth, loc, rot in crystal_specs:
        crys = mesh.make_cone(cname, radius1=r1, radius2=r2, depth=depth, segments=6, collection=col)
        crys.location = Vector(loc)
        crys.rotation_euler = rot
        materials.assign_material(crys, mat_crystal)
        parts.append(crys)

    placement.center_xy(parts)
    placement.snap_to_ground(parts, z=0.0)

    for obj in parts:
        mesh.apply_transforms(obj, location=False, rotation=True, scale=True)
        mesh.recalc_normals(obj)
        if "Crystal" in obj.name:
            mesh.shade_smooth_by_angle(obj, angle_deg=15.0)
        else:
            mesh.shade_smooth_by_angle(obj, angle_deg=45.0)
        uv.smart_unwrap(obj)

    export.save_blend(out_dir / "asset.blend")
    export.export_glb(out_dir / "asset.glb")
    export.write_manifest(out_dir / "manifest.json", {"asset": "environment_asset", "objects": len(parts)})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    args = parser.parse_args(argv)
    build(Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
