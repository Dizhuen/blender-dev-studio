#!/usr/bin/env python3
"""Procedural Stylized Character template: Modular Robot Mascot with basic Armature."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_kit import export, materials, mesh, placement, scene, uv  # noqa: E402


def build(out_dir: Path) -> None:
    col = scene.reset_scene(seed=42, collection_name="Asset")
    rig_col = scene.ensure_collection("Rig")

    mat_shell = materials.make_pbr_material(
        "Bot_CeramicWhite",
        base_color=(0.82, 0.84, 0.87, 1.0),
        metallic=0.05,
        roughness=0.32,
        coat_weight=0.35,
    )
    mat_joint = materials.make_pbr_material(
        "Bot_DarkJoint",
        base_color=(0.12, 0.14, 0.17, 1.0),
        metallic=0.75,
        roughness=0.40,
    )
    mat_accent = materials.make_pbr_material(
        "Bot_OrangeAccent",
        base_color=(0.88, 0.34, 0.08, 1.0),
        metallic=0.10,
        roughness=0.38,
    )
    mat_visor = materials.make_pbr_material(
        "Bot_VisorGlow",
        base_color=(0.05, 0.08, 0.12, 1.0),
        metallic=0.10,
        roughness=0.12,
        emission_color=(0.12, 0.72, 1.0, 1.0),
        emission_strength=2.8,
    )

    parts: list[bpy.types.Object] = []

    # Feet & Legs (symmetric L/R)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        foot = mesh.make_box(f"Bot_Foot_{tag}", (0.14, 0.24, 0.08), col)
        foot.location = Vector((sx * 0.14, -0.02, 0.04))
        mesh.add_bevel(foot, width=0.015, segments=2)
        materials.assign_material(foot, mat_joint)
        parts.append(foot)

        leg = mesh.make_cylinder(f"Bot_Leg_{tag}", radius=0.055, depth=0.42, segments=18, collection=col)
        leg.location = Vector((sx * 0.14, 0.0, 0.27))
        materials.assign_material(leg, mat_shell)
        parts.append(leg)

    # Pelvis & Torso
    pelvis = mesh.make_box("Bot_Pelvis", (0.36, 0.24, 0.14), col)
    pelvis.location = Vector((0.0, 0.0, 0.52))
    mesh.add_bevel(pelvis, width=0.02, segments=2)
    materials.assign_material(pelvis, mat_joint)
    parts.append(pelvis)

    torso = mesh.make_box("Bot_Torso", (0.46, 0.30, 0.44), col)
    placement.stack_on(torso, pelvis, overlap=0.015)
    mesh.add_bevel(torso, width=0.035, segments=2)
    materials.assign_material(torso, mat_shell)
    parts.append(torso)

    chest_plate = mesh.make_box("Bot_ChestPlate", (0.28, 0.06, 0.18), col)
    chest_plate.location = Vector((0.0, -0.15, torso.location.z + 0.04))
    mesh.add_bevel(chest_plate, width=0.01, segments=2)
    materials.assign_material(chest_plate, mat_accent)
    parts.append(chest_plate)

    # Neck & Head + Visor + Antenna
    neck = mesh.make_cylinder("Bot_Neck", radius=0.065, depth=0.09, segments=16, collection=col)
    placement.stack_on(neck, torso, overlap=0.015)
    materials.assign_material(neck, mat_joint)
    parts.append(neck)

    head = mesh.make_box("Bot_Head", (0.34, 0.30, 0.28), col)
    placement.stack_on(head, neck, overlap=0.01)
    mesh.add_bevel(head, width=0.04, segments=3)
    materials.assign_material(head, mat_shell)
    parts.append(head)

    visor = mesh.make_box("Bot_Visor", (0.26, 0.04, 0.11), col)
    visor.location = Vector((0.0, -0.145, head.location.z + 0.01))
    mesh.add_bevel(visor, width=0.012, segments=2)
    materials.assign_material(visor, mat_visor)
    parts.append(visor)

    antenna = mesh.make_cylinder("Bot_Antenna", radius=0.012, depth=0.14, segments=12, collection=col)
    placement.stack_on(antenna, head, overlap=0.01)
    materials.assign_material(antenna, mat_accent)
    parts.append(antenna)

    # Arms (A-pose)
    for tag, sx in (("L", -1.0), ("R", 1.0)):
        shoulder = mesh.make_uv_sphere(f"Bot_Shoulder_{tag}", radius=0.075, u_segments=16, v_segments=12, collection=col)
        shoulder.location = Vector((sx * 0.29, 0.0, torso.location.z + 0.14))
        materials.assign_material(shoulder, mat_accent)
        parts.append(shoulder)

        arm = mesh.make_cylinder(f"Bot_Arm_{tag}", radius=0.048, depth=0.40, segments=16, collection=col)
        arm.location = Vector((sx * 0.35, 0.0, torso.location.z - 0.04))
        arm.rotation_euler = (0.0, sx * math.radians(14.0), 0.0)
        materials.assign_material(arm, mat_shell)
        parts.append(arm)

    placement.center_xy(parts)
    placement.snap_to_ground(parts, z=0.0)

    # Finalize meshes
    for obj in parts:
        mesh.apply_transforms(obj, location=False, rotation=True, scale=True)
        mesh.recalc_normals(obj)
        mesh.shade_smooth_by_angle(obj, angle_deg=35.0)
        uv.smart_unwrap(obj)

    # Create a clean 3-bone spine Armature & bind all mesh vertices to Root/Spine/Head
    arm_data = bpy.data.armatures.new("Bot_Armature")
    arm_obj = bpy.data.objects.new("Bot_Armature", arm_data)
    scene.link_to_collection(arm_obj, rig_col)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    b_root = arm_data.edit_bones.new("Root")
    b_root.head = Vector((0.0, 0.0, 0.0))
    b_root.tail = Vector((0.0, 0.0, 0.50))

    b_spine = arm_data.edit_bones.new("Spine")
    b_spine.head = Vector((0.0, 0.0, 0.50))
    b_spine.tail = Vector((0.0, 0.0, 1.05))
    b_spine.parent = b_root

    b_head = arm_data.edit_bones.new("Head")
    b_head.head = Vector((0.0, 0.0, 1.05))
    b_head.tail = Vector((0.0, 0.0, 1.45))
    b_head.parent = b_spine

    bpy.ops.object.mode_set(mode="OBJECT")

    for obj in parts:
        bone_name = "Head" if any(k in obj.name for k in ("Head", "Visor", "Antenna", "Neck")) else (
            "Spine" if any(k in obj.name for k in ("Torso", "Chest", "Shoulder", "Arm")) else "Root"
        )
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj

    export.save_blend(out_dir / "asset.blend")
    export.export_glb(out_dir / "asset.glb")
    export.write_manifest(out_dir / "manifest.json", {"asset": "stylized_character", "objects": len(parts), "bones": 3})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    args = parser.parse_args(argv)
    build(Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
