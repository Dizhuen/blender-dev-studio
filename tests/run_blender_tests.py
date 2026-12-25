#!/usr/bin/env python3
"""Headless Blender 5.2+ / 5.3.1 test suite for blender_kit and mesh_audit defect detection."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_kit  # noqa: E402
from blender_kit import materials, mesh, placement, scene, uv  # noqa: E402
import render_inspect  # noqa: E402


def test_version_and_scene_reset() -> None:
    ver = blender_kit.check_blender_version()
    assert ver >= (5, 2, 0), f"Expected Blender >= 5.2.0, got {ver}"
    col = scene.reset_scene(seed=123, collection_name="Asset")
    assert col.name == "Asset"
    assert bpy.context.scene.unit_settings.system == "METRIC"
    assert abs(bpy.context.scene.unit_settings.scale_length - 1.0) < 1e-6


def test_placement_and_clean_audit() -> None:
    col = scene.reset_scene(seed=42)
    base = mesh.make_box("Base", (1.0, 1.0, 0.5), col)
    top = mesh.make_box("Top", (0.5, 0.5, 0.5), col)
    placement.stack_on(top, base, overlap=0.0)
    placement.center_xy([base, top])
    placement.snap_to_ground([base, top], z=0.0)

    mat = materials.make_pbr_material("CleanMat", base_color=(0.4, 0.5, 0.6, 1.0))
    for obj in (base, top):
        mesh.apply_transforms(obj)
        mesh.recalc_normals(obj)
        mesh.shade_smooth_by_angle(obj, 35.0)
        uv.smart_unwrap(obj)
        materials.assign_material(obj, mat)

    min_v, max_v = placement.combined_world_bbox([base, top])
    assert abs(min_v.z) < 1e-4, f"Expected ground Z=0, got {min_v.z}"
    assert abs((max_v.z - min_v.z) - 1.0) < 1e-4, f"Expected stacked height 1.0m, got {max_v.z - min_v.z}"

    audit = render_inspect.audit_scene(spec={"max_tris": 1000}, asset_name="clean_stack")
    assert audit["overall_status"] == "PASS", f"Expected PASS, got {audit['overall_status']}: {audit['checks']}"


def test_audit_catches_inverted_normals() -> None:
    col = scene.reset_scene(seed=42)
    box = mesh.make_box("InvertedBox", (1.0, 1.0, 1.0), col)
    placement.snap_to_ground(box, 0.0)
    uv.smart_unwrap(box)
    materials.assign_material(box, materials.make_pbr_material("M1"))

    # Deliberately flip all face normals inward
    bm = bmesh.new()
    bm.from_mesh(box.data)
    for f in bm.faces:
        f.normal_flip()
    bm.to_mesh(box.data)
    bm.free()
    box.data.update()

    audit = render_inspect.audit_scene(asset_name="inverted")
    assert audit["overall_status"] == "FAIL"
    assert "InvertedBox" in audit["metrics"]["integrity"]["inverted_normal_objects"]


def test_audit_catches_unapplied_and_negative_scale() -> None:
    col = scene.reset_scene(seed=42)
    box = mesh.make_box("BadScaleBox", (1.0, 1.0, 1.0), col)
    box.scale = Vector((2.0, -1.0, 1.0))
    uv.smart_unwrap(box)
    materials.assign_material(box, materials.make_pbr_material("M2"))

    audit = render_inspect.audit_scene(asset_name="bad_scale")
    assert audit["overall_status"] == "FAIL"
    assert "BadScaleBox" in audit["metrics"]["transforms"]["unapplied_scale_objects"]
    assert "BadScaleBox" in audit["metrics"]["transforms"]["negative_scale_objects"]


def test_audit_catches_missing_uv_and_material() -> None:
    col = scene.reset_scene(seed=42)
    box = mesh.make_box("BareBox", (1.0, 1.0, 1.0), col)
    placement.snap_to_ground(box, 0.0)

    audit = render_inspect.audit_scene(asset_name="bare")
    assert audit["overall_status"] == "FAIL"
    assert "BareBox" in audit["metrics"]["uvs"]["objects_missing_uv"]
    assert "BareBox" in audit["metrics"]["materials"]["unassigned_mesh_objects"]


def main() -> int:
    tests = [
        test_version_and_scene_reset,
        test_placement_and_clean_audit,
        test_audit_catches_inverted_normals,
        test_audit_catches_unapplied_and_negative_scale,
        test_audit_catches_missing_uv_and_material,
    ]
    passed = 0
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"PASS: {fn.__name__}")
            passed += 1
        except Exception:
            print(f"FAIL: {fn.__name__}", file=sys.stderr)
            traceback.print_exc()
            failed += 1

    print(f"BLENDER_TESTS_SUMMARY: {passed} passed, {failed} failed")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
