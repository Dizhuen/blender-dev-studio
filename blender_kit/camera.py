"""World-AABB auto-framing cameras for 8-view orthographic and perspective inspection."""

from __future__ import annotations

import math
import bpy
from mathutils import Vector

from .scene import ensure_collection, link_to_collection

# 8 canonical inspection views: (label, mode, azimuth_deg, elevation_deg, clay_wire)
INSPECTION_VIEWS: list[tuple[str, str, float, float, bool]] = [
    ("FRONT", "ORTHO", 0.0, 0.0, False),
    ("BACK", "ORTHO", 180.0, 0.0, False),
    ("LEFT", "ORTHO", -90.0, 0.0, False),
    ("RIGHT", "ORTHO", 90.0, 0.0, False),
    ("TOP", "ORTHO", 0.0, 89.5, False),
    ("3/4 HERO", "PERSP", 35.0, 24.0, False),
    ("3/4 REAR", "PERSP", 215.0, 22.0, False),
    ("CLAY+WIRE", "PERSP", 35.0, 24.0, True),
]


def _direction_from_az_el(azimuth_deg: float, elevation_deg: float) -> Vector:
    """Return unit vector FROM target TO camera. Azimuth 0 = -Y (front), +90 = +X (right)."""
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    cos_el = math.cos(el)
    return Vector((math.sin(az) * cos_el, -math.cos(az) * cos_el, math.sin(el))).normalized()


def look_at(cam_obj: bpy.types.Object, target: Vector) -> None:
    """Orient camera to look directly at target with stable Z-up roll."""
    direction = target - cam_obj.location
    if direction.length < 1e-6:
        return
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()


def create_framed_camera(
    name: str,
    bbox_min: Vector,
    bbox_max: Vector,
    mode: str = "PERSP",
    azimuth_deg: float = 35.0,
    elevation_deg: float = 24.0,
    margin: float = 1.18,
    lens_mm: float = 50.0,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a camera dynamically framed to the asset's world-space AABB with zero clipping."""
    col = collection or ensure_collection("__studio_rig")
    center = (bbox_min + bbox_max) * 0.5
    extents = bbox_max - bbox_min
    radius = max(extents.length * 0.5, 0.05)

    cam_data = bpy.data.cameras.new(name=name)
    cam_data.sensor_width = 36.0
    cam_obj = bpy.data.objects.new(name=name, object_data=cam_data)
    link_to_collection(cam_obj, col)

    cam_dir = _direction_from_az_el(azimuth_deg, elevation_deg)

    if mode == "ORTHO":
        cam_data.type = "ORTHO"
        dist = max(extents.length * 2.5, 1.0)
        cam_obj.location = center + cam_dir * dist
        look_at(cam_obj, center)
        bpy.context.view_layer.update()

        # Project all 8 AABB corners onto camera right/up axes for tight square framing
        mat = cam_obj.matrix_world.to_3x3()
        right = mat @ Vector((1.0, 0.0, 0.0))
        up = mat @ Vector((0.0, 1.0, 0.0))
        corners = [
            Vector((x, y, z)) - center
            for x in (bbox_min.x, bbox_max.x)
            for y in (bbox_min.y, bbox_max.y)
            for z in (bbox_min.z, bbox_max.z)
        ]
        span_r = max(abs(c.dot(right)) for c in corners) * 2.0
        span_u = max(abs(c.dot(up)) for c in corners) * 2.0
        cam_data.ortho_scale = max(span_r, span_u, 0.1) * margin
        cam_data.clip_start = 0.001
        cam_data.clip_end = max(100.0, dist * 4.0)
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens_mm
        fov = 2.0 * math.atan(cam_data.sensor_width / (2.0 * lens_mm))
        dist = (radius / math.sin(fov * 0.5)) * margin
        cam_obj.location = center + cam_dir * dist
        look_at(cam_obj, center)
        cam_data.clip_start = max(0.001, dist - radius * 3.0)
        cam_data.clip_end = max(100.0, dist + radius * 4.0)

    return cam_obj
