"""World-space bounding box queries and parametric part placement (zero floating parts)."""

from __future__ import annotations

import bpy
from mathutils import Vector


def world_bbox(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    """Return evaluated world-space (min_v, max_v) bounding box for a single object."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    corners = [eval_obj.matrix_world @ Vector(c) for c in eval_obj.bound_box]
    min_v = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    max_v = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return min_v, max_v


def combined_world_bbox(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    """Return combined world-space (min_v, max_v) bounding box across multiple objects."""
    if not objs:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for obj in objs:
        if obj.type != "MESH" or len(obj.bound_box) == 0:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            wc = eval_obj.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if not xs:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def snap_to_ground(objs: bpy.types.Object | list[bpy.types.Object], z: float = 0.0) -> float:
    """Translate object(s) vertically so their lowest world Z equals z. Returns delta Z."""
    obj_list = [objs] if isinstance(objs, bpy.types.Object) else list(objs)
    if not obj_list:
        return 0.0
    bpy.context.view_layer.update()
    min_v, _ = combined_world_bbox(obj_list)
    dz = z - min_v.z
    for obj in obj_list:
        if obj.parent is None or obj.parent not in obj_list:
            obj.location.z += dz
    bpy.context.view_layer.update()
    return dz


def stack_on(
    top_obj: bpy.types.Object,
    base_obj: bpy.types.Object,
    overlap: float = 0.0,
) -> float:
    """Place top_obj directly on top of base_obj's world AABB max Z (minus optional overlap)."""
    bpy.context.view_layer.update()
    _, base_max = world_bbox(base_obj)
    top_min, _ = world_bbox(top_obj)
    dz = (base_max.z - overlap) - top_min.z
    top_obj.location.z += dz
    bpy.context.view_layer.update()
    return dz


def center_xy(objs: bpy.types.Object | list[bpy.types.Object]) -> tuple[float, float]:
    """Center object(s) on world X=0, Y=0 based on their combined bounding box."""
    obj_list = [objs] if isinstance(objs, bpy.types.Object) else list(objs)
    if not obj_list:
        return 0.0, 0.0
    bpy.context.view_layer.update()
    min_v, max_v = combined_world_bbox(obj_list)
    dx = -0.5 * (min_v.x + max_v.x)
    dy = -0.5 * (min_v.y + max_v.y)
    for obj in obj_list:
        if obj.parent is None or obj.parent not in obj_list:
            obj.location.x += dx
            obj.location.y += dy
    bpy.context.view_layer.update()
    return dx, dy
