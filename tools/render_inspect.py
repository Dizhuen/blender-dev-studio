#!/usr/bin/env python3
"""Visual Inspection & Geometry Audit Engine for headless Blender 5.2+ / 5.3.1.

Run via:
  python3 tools/run_blender.py tools/render_inspect.py --blend asset.blend -- --out out_dir [--spec spec.json]

Produces:
  - <out>/mesh_audit.json      (comprehensive evaluated geometry, transform, UV, material, rigging audit)
  - <out>/contact_sheet.png    (2x4 multi-angle Cycles CPU grid: Front/Back/Left/Right/Top/3-4 Hero/3-4 Rear/Clay+Wire)
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_kit import camera, lighting, materials, placement, scene  # noqa: E402

# Minimal 5x7 uppercase/digit/symbol bitmap font for dependency-free tile labels
FONT_5X7: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_label(img: np.ndarray, text: str, x0: int = 8, y0: int = 8, scale: int = 2) -> None:
    """Draw a crisp dark-backed label onto an RGBA float32 image (top-down row order)."""
    h, w, _ = img.shape
    text = text.upper()
    tw = len(text) * 6 * scale + 10
    th = 7 * scale + 8
    y1 = min(h, y0 + th)
    x1 = min(w, x0 + tw)
    # Dark translucent banner
    img[y0:y1, x0:x1, :3] *= 0.22
    img[y0:y1, x0:x1, 3] = 1.0

    cx = x0 + 5
    cy = y0 + 4
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    py = cy + ry * scale
                    px = cx + rx * scale
                    if py + scale <= h and px + scale <= w:
                        img[py : py + scale, px : px + scale, :3] = 0.96
                        img[py : py + scale, px : px + scale, 3] = 1.0
        cx += 6 * scale


def audit_scene(spec: dict | None = None, asset_name: str = "asset") -> dict:
    """Run full evaluated geometry, transform, UV, material, and rigging audit."""
    spec = spec or {}
    mesh_objs = scene.get_mesh_objects()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    total_verts = 0
    total_edges = 0
    total_faces = 0
    total_tris = 0
    quads = 0
    tris = 0
    ngons = 0

    non_manifold_edges = 0
    boundary_edges = 0
    loose_verts = 0
    loose_edges = 0
    interior_faces = 0
    zero_area_faces = 0
    inverted_normal_objects: list[str] = []

    unapplied_scale_objects: list[str] = []
    unapplied_rotation_objects: list[str] = []
    negative_scale_objects: list[str] = []

    objects_missing_uv: list[str] = []
    out_of_bounds_uv_faces = 0
    zero_area_uv_faces = 0

    empty_material_slots: list[str] = []
    unassigned_mesh_objects: list[str] = []
    missing_image_textures: list[str] = []
    material_names: set[str] = set()

    armature_objs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    bone_count = sum(len(a.data.bones) for a in armature_objs if a.data)
    unweighted_vertices = 0
    orphan_armature_modifiers: list[str] = []

    for obj in mesh_objs:
        # Transform checks
        sx, sy, sz = obj.scale
        if sx < 0 or sy < 0 or sz < 0:
            negative_scale_objects.append(obj.name)
        if abs(sx - 1.0) > 1e-3 or abs(sy - 1.0) > 1e-3 or abs(sz - 1.0) > 1e-3:
            unapplied_scale_objects.append(obj.name)
        rx, ry, rz = obj.rotation_euler
        if abs(rx) > 1e-3 or abs(ry) > 1e-3 or abs(rz) > 1e-3:
            unapplied_rotation_objects.append(obj.name)

        # Material checks
        if len(obj.material_slots) == 0:
            unassigned_mesh_objects.append(obj.name)
        for slot in obj.material_slots:
            if slot.material is None:
                empty_material_slots.append(obj.name)
            else:
                material_names.add(slot.material.name)

        # Armature checks
        has_valid_armature = False
        for mod in obj.modifiers:
            if mod.type == "ARMATURE":
                if mod.object is None:
                    orphan_armature_modifiers.append(obj.name)
                else:
                    has_valid_armature = True
        if has_valid_armature and obj.data:
            for v in obj.data.vertices:
                if len(v.groups) == 0:
                    unweighted_vertices += 1

        # Evaluated mesh checks
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        try:
            bm = bmesh.new()
            bm.from_mesh(eval_mesh)
            bm.verts.ensure_lookup_table()
            bm.edges.ensure_lookup_table()
            bm.faces.ensure_lookup_table()

            total_verts += len(bm.verts)
            total_edges += len(bm.edges)
            total_faces += len(bm.faces)

            obj_non_manifold = 0
            obj_boundary = 0
            for v in bm.verts:
                if len(v.link_edges) == 0:
                    loose_verts += 1
            for e in bm.edges:
                lf = len(e.link_faces)
                if lf == 0:
                    loose_edges += 1
                elif lf == 1:
                    obj_boundary += 1
                elif lf > 2:
                    obj_non_manifold += 1
                elif not e.is_manifold:
                    obj_non_manifold += 1

            non_manifold_edges += obj_non_manifold
            boundary_edges += obj_boundary

            for f in bm.faces:
                n = len(f.verts)
                if n == 3:
                    tris += 1
                    total_tris += 1
                elif n == 4:
                    quads += 1
                    total_tris += 2
                else:
                    ngons += 1
                    total_tris += max(1, n - 2)
                if f.calc_area() < 1e-9:
                    zero_area_faces += 1
                if all(len(e.link_faces) > 2 for e in f.edges):
                    interior_faces += 1

            # Signed volume check for closed manifold meshes (detects inside-out normals)
            if obj_non_manifold == 0 and obj_boundary == 0 and len(bm.faces) >= 4:
                vol = bm.calc_volume(signed=True)
                if vol < -1e-7:
                    inverted_normal_objects.append(obj.name)

            # UV checks
            uv_layer = bm.loops.layers.uv.active
            if uv_layer is None:
                objects_missing_uv.append(obj.name)
            else:
                for f in bm.faces:
                    uvs = [l[uv_layer].uv for l in f.loops]
                    if any(u.x < -1e-3 or u.x > 1.001 or u.y < -1e-3 or u.y > 1.001 for u in uvs):
                        out_of_bounds_uv_faces += 1
                    # 2D polygon area in UV space
                    area2 = 0.0
                    for i in range(len(uvs)):
                        a = uvs[i]
                        b = uvs[(i + 1) % len(uvs)]
                        area2 += a.x * b.y - b.x * a.y
                    if abs(area2) * 0.5 < 1e-8:
                        zero_area_uv_faces += 1

            bm.free()
        finally:
            eval_obj.to_mesh_clear()

    # Check missing image textures
    for img in bpy.data.images:
        if img.source == "FILE" and img.packed_file is None and img.filepath:
            resolved = Path(bpy.path.abspath(img.filepath))
            if not resolved.exists():
                missing_image_textures.append(img.filepath)

    min_v, max_v = placement.combined_world_bbox(mesh_objs)
    dims = max_v - min_v
    bottom_center = Vector(((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, min_v.z))
    ground_z_error = abs(min_v.z)

    # Evaluate pass/warn/fail checks
    max_tris = int(spec.get("max_tris", 25000))
    allow_open_shells = bool(spec.get("allow_open_shells", False))
    allow_tiling_uvs = bool(spec.get("allow_tiling_uvs", False))
    pivot_rule = str(spec.get("pivot_rule", "bottom_center"))
    require_rig = bool(spec.get("require_rig", False))

    checks: list[dict] = []

    def add_check(cid: str, status: str, value, threshold: str) -> None:
        checks.append({"id": cid, "status": status, "value": value, "threshold": threshold})

    add_check("mesh_objects_present", "PASS" if len(mesh_objs) > 0 else "FAIL", len(mesh_objs), "> 0")

    if total_tris <= max_tris:
        add_check("triangles", "PASS", total_tris, f"<= {max_tris}")
    elif total_tris <= int(max_tris * 1.15):
        add_check("triangles", "WARN", total_tris, f"<= {max_tris} (warn <= 115%)")
    else:
        add_check("triangles", "FAIL", total_tris, f"<= {max_tris}")

    add_check("non_manifold_edges", "PASS" if non_manifold_edges == 0 else "FAIL", non_manifold_edges, "== 0")
    if not allow_open_shells:
        add_check("boundary_edges", "PASS" if boundary_edges == 0 else "WARN", boundary_edges, "== 0 (closed)")
    add_check("loose_vertices", "PASS" if loose_verts == 0 else "FAIL", loose_verts, "== 0")
    add_check("loose_edges", "PASS" if loose_edges == 0 else "FAIL", loose_edges, "== 0")
    add_check("interior_faces", "PASS" if interior_faces == 0 else "FAIL", interior_faces, "== 0")
    add_check(
        "degenerate_zero_area_faces",
        "PASS" if zero_area_faces == 0 else ("WARN" if zero_area_faces <= 3 else "FAIL"),
        zero_area_faces,
        "== 0",
    )
    add_check(
        "inverted_normal_objects",
        "PASS" if not inverted_normal_objects else "FAIL",
        inverted_normal_objects,
        "[]",
    )
    add_check(
        "negative_scale_objects",
        "PASS" if not negative_scale_objects else "FAIL",
        negative_scale_objects,
        "[]",
    )
    add_check(
        "unapplied_scale_objects",
        "PASS" if not unapplied_scale_objects else "FAIL",
        unapplied_scale_objects,
        "[]",
    )
    if pivot_rule == "bottom_center":
        gz_status = "PASS" if ground_z_error <= 0.005 else ("WARN" if ground_z_error <= 0.02 else "FAIL")
        add_check("ground_z_error_m", gz_status, round(ground_z_error, 5), "<= 0.005 m")

    add_check("objects_missing_uv", "PASS" if not objects_missing_uv else "FAIL", objects_missing_uv, "[]")
    if not allow_tiling_uvs:
        add_check(
            "out_of_bounds_uv_faces",
            "PASS" if out_of_bounds_uv_faces == 0 else "WARN",
            out_of_bounds_uv_faces,
            "== 0 (in [0, 1])",
        )
    add_check(
        "unassigned_mesh_objects",
        "PASS" if not unassigned_mesh_objects else "FAIL",
        unassigned_mesh_objects,
        "[]",
    )
    add_check(
        "missing_image_textures",
        "PASS" if not missing_image_textures else "FAIL",
        missing_image_textures,
        "[]",
    )
    if require_rig:
        add_check("armature_present", "PASS" if len(armature_objs) > 0 else "FAIL", len(armature_objs), "> 0")
        add_check("unweighted_vertices", "PASS" if unweighted_vertices == 0 else "FAIL", unweighted_vertices, "== 0")

    n_pass = sum(1 for c in checks if c["status"] == "PASS")
    n_warn = sum(1 for c in checks if c["status"] == "WARN")
    n_fail = sum(1 for c in checks if c["status"] == "FAIL")
    overall = "FAIL" if n_fail > 0 else ("WARN" if n_warn > 0 else "PASS")

    return {
        "schema_version": "1.0.0",
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "asset": asset_name,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overall_status": overall,
        "summary": {"pass": n_pass, "warn": n_warn, "fail": n_fail},
        "metrics": {
            "geometry": {
                "object_count": len(mesh_objs),
                "vertices": total_verts,
                "edges": total_edges,
                "faces": total_faces,
                "triangles": total_tris,
                "face_types": {
                    "quads": quads,
                    "tris": tris,
                    "ngons": ngons,
                    "quad_ratio": round(quads / max(1, total_faces), 4),
                },
            },
            "integrity": {
                "non_manifold_edges": non_manifold_edges,
                "boundary_edges": boundary_edges,
                "loose_vertices": loose_verts,
                "loose_edges": loose_edges,
                "interior_faces": interior_faces,
                "degenerate_zero_area_faces": zero_area_faces,
                "inverted_normal_objects": inverted_normal_objects,
            },
            "transforms": {
                "unapplied_scale_objects": unapplied_scale_objects,
                "unapplied_rotation_objects": unapplied_rotation_objects,
                "negative_scale_objects": negative_scale_objects,
            },
            "spatial": {
                "world_bbox_min_m": [round(min_v.x, 4), round(min_v.y, 4), round(min_v.z, 4)],
                "world_bbox_max_m": [round(max_v.x, 4), round(max_v.y, 4), round(max_v.z, 4)],
                "dimensions_m": [round(dims.x, 4), round(dims.y, 4), round(dims.z, 4)],
                "bottom_center_m": [round(bottom_center.x, 4), round(bottom_center.y, 4), round(bottom_center.z, 4)],
                "ground_z_error_m": round(ground_z_error, 5),
            },
            "uvs": {
                "objects_missing_uv": objects_missing_uv,
                "out_of_bounds_uv_faces": out_of_bounds_uv_faces,
                "zero_area_uv_faces": zero_area_uv_faces,
            },
            "materials": {
                "slot_count": len(material_names),
                "names": sorted(material_names),
                "empty_material_slots": empty_material_slots,
                "unassigned_mesh_objects": unassigned_mesh_objects,
                "missing_image_textures": missing_image_textures,
            },
            "rigging": {
                "is_rigged": len(armature_objs) > 0,
                "armature_count": len(armature_objs),
                "bone_count": bone_count,
                "unweighted_vertices": unweighted_vertices,
                "orphan_armature_modifiers": orphan_armature_modifiers,
            },
        },
        "checks": checks,
    }


def render_contact_sheet(
    out_png: Path,
    audit_status: str,
    tile_size: int = 384,
    ortho_samples: int = 12,
    hero_samples: int = 20,
) -> Path:
    """Render 8 auto-framed Cycles CPU views and composite into a 2x4 labeled contact_sheet.png."""
    mesh_objs = scene.get_mesh_objects()
    if not mesh_objs:
        raise RuntimeError("No mesh objects found in scene to inspect.")

    min_v, max_v = placement.combined_world_bbox(mesh_objs)
    center = (min_v + max_v) * 0.5
    radius = max((max_v - min_v).length * 0.5, 0.1)

    rig_col = scene.ensure_collection("__studio_rig")
    lighting.setup_studio_world(strength=0.55)
    lighting.setup_three_point_lighting(center, radius, collection=rig_col)
    ground = lighting.create_ground_plane((center.x, center.y), radius, z=min(0.0, min_v.z), collection=rig_col)

    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.render.threads_mode = "AUTO"
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.max_bounces = 3
    scn.cycles.diffuse_bounces = 2
    scn.cycles.glossy_bounces = 1
    scn.cycles.transmission_bounces = 0
    scn.cycles.volume_bounces = 0
    scn.cycles.transparent_max_bounces = 2

    try:
        scn.cycles.use_denoising = True
        scn.cycles.denoiser = "OPENIMAGEDENOISE"
        scn.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        scn.cycles.use_denoising = False

    scn.render.resolution_x = tile_size
    scn.render.resolution_y = tile_size
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGBA"

    clay_mat = materials.make_clay_wireframe_material()
    view_layer = bpy.context.view_layer

    grid = np.zeros((tile_size * 2, tile_size * 4, 4), dtype=np.float32)

    with tempfile.TemporaryDirectory(prefix="studio_inspect_") as tmpdir:
        tmp_path = Path(tmpdir)
        for idx, (label, mode, az, el, is_clay) in enumerate(camera.INSPECTION_VIEWS):
            cam_obj = camera.create_framed_camera(
                name=f"__studio_cam_{idx}",
                bbox_min=min_v,
                bbox_max=max_v,
                mode=mode,
                azimuth_deg=az,
                elevation_deg=el,
                collection=rig_col,
            )
            scn.camera = cam_obj
            scn.cycles.samples = hero_samples if mode == "PERSP" and not is_clay else ortho_samples
            scn.cycles.adaptive_threshold = 0.05 if mode == "PERSP" else 0.08

            # Hide ground in TOP and CLAY+WIRE for crisp silhouette/wireframe clarity
            ground.hide_render = label in ("TOP", "CLAY+WIRE")
            view_layer.material_override = clay_mat if is_clay else None

            tile_file = tmp_path / f"tile_{idx}.png"
            scn.render.filepath = str(tile_file)
            bpy.ops.render.render(write_still=True)

            # Read rendered tile back via bpy.data.images (bottom-up -> flip to top-down)
            img_data = bpy.data.images.load(str(tile_file), check_existing=False)
            pixels = np.array(img_data.pixels[:], dtype=np.float32).reshape((tile_size, tile_size, 4))
            bpy.data.images.remove(img_data)
            tile_top_down = np.flipud(pixels).copy()

            banner = f"{label} {audit_status}" if idx == 7 else label
            _draw_label(tile_top_down, banner, x0=8, y0=8, scale=2)

            # Subtle 2px dark border between tiles
            tile_top_down[0:2, :, :3] = 0.08
            tile_top_down[-2:, :, :3] = 0.08
            tile_top_down[:, 0:2, :3] = 0.08
            tile_top_down[:, -2:, :3] = 0.08

            row = idx // 4
            col = idx % 4
            grid[row * tile_size : (row + 1) * tile_size, col * tile_size : (col + 1) * tile_size] = tile_top_down

    view_layer.material_override = None

    # Save composited grid back via bpy.data.images (flip back to bottom-up)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_img = bpy.data.images.new("__studio_contact_sheet", width=tile_size * 4, height=tile_size * 2, alpha=True)
    out_img.pixels.foreach_set(np.flipud(grid).ravel())
    out_img.filepath_raw = str(out_png.resolve())
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
    return out_png


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 8-view contact sheet and mesh_audit.json.")
    parser.add_argument("--out", required=True, help="Output directory for contact_sheet.png and mesh_audit.json")
    parser.add_argument("--spec", default=None, help="Optional spec.json with budget/threshold overrides")
    parser.add_argument("--asset", default="asset", help="Asset name for audit metadata")
    parser.add_argument("--tile-size", type=int, default=384, help="Per-tile square pixel size (default 384)")
    parser.add_argument("--samples", type=int, default=12, help="Cycles samples for ortho/clay tiles")
    parser.add_argument("--hero-samples", type=int, default=20, help="Cycles samples for 3/4 hero tiles")
    parser.add_argument("--audit-only", action="store_true", help="Skip rendering and only write mesh_audit.json")
    parser.add_argument("--require-pass", action="store_true", help="Exit with code 3 if overall_status == FAIL")
    args = parser.parse_args(argv)

    spec_data = {}
    if args.spec:
        spec_path = Path(args.spec)
        if spec_path.is_file():
            spec_data = json.loads(spec_path.read_text(encoding="utf-8"))

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    audit = audit_scene(spec=spec_data, asset_name=args.asset)
    audit_file = out_dir / "mesh_audit.json"
    audit_file.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"AUDIT_SUMMARY: status={audit['overall_status']} tris={audit['metrics']['geometry']['triangles']} "
          f"dims={audit['metrics']['spatial']['dimensions_m']} file={audit_file}")

    if not args.audit_only:
        sheet_file = render_contact_sheet(
            out_png=out_dir / "contact_sheet.png",
            audit_status=audit["overall_status"],
            tile_size=args.tile_size,
            ortho_samples=args.samples,
            hero_samples=args.hero_samples,
        )
        print(f"CONTACT_SHEET: {sheet_file}")

    if args.require_pass and audit["overall_status"] == "FAIL":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
