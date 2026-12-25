"""Headless-safe UV unwrapping with pure-bmesh box projection fallback."""

from __future__ import annotations

import math
import bmesh
import bpy


def box_unwrap(obj: bpy.types.Object, margin: float = 0.02) -> None:
    """Context-free pure-bmesh tri-planar box UV unwrap normalized cleanly into [0, 1]."""
    if obj.type != "MESH" or obj.data is None:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()

    # Compute overall extent for normalization
    if not bm.verts:
        bm.free()
        return

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1e-5)

    # Project each face onto its dominant normal plane, then pack into a 3x2 grid by axis sign
    # Grid cells: 3 columns (X, Y, Z) x 2 rows (+, -)
    cell_w = (1.0 - 4.0 * margin) / 3.0
    cell_h = (1.0 - 3.0 * margin) / 2.0

    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if ax >= ay and ax >= az:
            col = 0
            row = 0 if n.x >= 0 else 1
            coords = [((l.vert.co.y - min(ys)) / span, (l.vert.co.z - min(zs)) / span) for l in face.loops]
        elif ay >= ax and ay >= az:
            col = 1
            row = 0 if n.y >= 0 else 1
            coords = [((l.vert.co.x - min(xs)) / span, (l.vert.co.z - min(zs)) / span) for l in face.loops]
        else:
            col = 2
            row = 0 if n.z >= 0 else 1
            coords = [((l.vert.co.x - min(xs)) / span, (l.vert.co.y - min(ys)) / span) for l in face.loops]

        ox = margin + col * (cell_w + margin)
        oy = margin + row * (cell_h + margin)
        for loop, (u, v) in zip(face.loops, coords):
            loop[uv_layer].uv = (
                max(0.001, min(0.999, ox + u * cell_w)),
                max(0.001, min(0.999, oy + v * cell_h)),
            )

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def smart_unwrap(obj: bpy.types.Object, angle_limit_deg: float = 66.0, island_margin: float = 0.02) -> None:
    """Attempt Blender Smart UV Project in headless mode, falling back to box_unwrap."""
    if obj.type != "MESH" or obj.data is None or len(obj.data.polygons) == 0:
        return
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")

    try:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(angle_limit_deg),
            island_margin=island_margin,
            correct_aspect=True,
            scale_to_bounds=True,
        )
        bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        if bpy.context.mode != "OBJECT":
            try:
                bpy.ops.object.mode_set(mode="OBJECT")
            except Exception:
                pass
        box_unwrap(obj, margin=island_margin)
