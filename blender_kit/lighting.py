"""Neutral HDRI-free 3-point studio lighting and ground reference plane for headless inspection."""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Vector

from .materials import make_pbr_material
from .scene import ensure_collection, link_to_collection


def setup_studio_world(strength: float = 0.55) -> bpy.types.World:
    """Create a neutral light-gray gradient studio world so headless renders are never pitch black."""
    scn = bpy.context.scene
    world = bpy.data.worlds.get("__studio_world") or bpy.data.worlds.new("__studio_world")
    scn.world = world
    if not world.use_nodes:
        world.use_nodes = True
    nt = world.node_tree
    assert nt is not None
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (300, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (60, 0)
    bg.inputs["Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _point_object_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    if direction.length < 1e-6:
        return
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def setup_three_point_lighting(
    center: Vector,
    radius: float,
    collection: bpy.types.Collection | None = None,
) -> list[bpy.types.Object]:
    """Create calibrated key, fill, and rim area lights scaled automatically to asset radius."""
    col = collection or ensure_collection("__studio_rig")
    r = max(radius, 0.25)
    dist = r * 3.2
    area_size = r * 1.4
    # Inverse-square scaling so illumination stays consistent from 0.1m props to 10m buildings
    base_energy = 18.0 * (dist * dist)

    specs = [
        ("__studio_key", (0.75, -0.85, 0.95), (1.0, 0.96, 0.91), base_energy * 1.15),
        ("__studio_fill", (-0.95, -0.55, 0.55), (0.85, 0.92, 1.0), base_energy * 0.42),
        ("__studio_rim", (-0.35, 1.0, 0.85), (0.95, 0.97, 1.0), base_energy * 0.65),
    ]

    lights: list[bpy.types.Object] = []
    for name, offset_dir, color, energy in specs:
        vec = Vector(offset_dir).normalized()
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = area_size
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = center + vec * dist
        _point_object_at(lobj, center)
        link_to_collection(lobj, col)
        lights.append(lobj)

    return lights


def create_ground_plane(
    center_xy: tuple[float, float],
    radius: float,
    z: float = 0.0,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a subtle matte Z=0 ground plane with checker scale to reveal floating/sinking."""
    col = collection or ensure_collection("__studio_rig")
    size = max(radius * 8.0, 2.0)

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 0.5)
    mesh_data = bpy.data.meshes.new("__studio_ground")
    bm.to_mesh(mesh_data)
    bm.free()

    obj = bpy.data.objects.new("__studio_ground", mesh_data)
    obj.location = Vector((center_xy[0], center_xy[1], z - 0.0005))
    link_to_collection(obj, col)

    mat = bpy.data.materials.get("__studio_ground_mat") or bpy.data.materials.new("__studio_ground_mat")
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    assert nt is not None
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Metallic"].default_value = 0.0

    coord = nt.nodes.new("ShaderNodeTexCoord")
    checker = nt.nodes.new("ShaderNodeTexChecker")
    checker.inputs["Color1"].default_value = (0.14, 0.15, 0.17, 1.0)
    checker.inputs["Color2"].default_value = (0.19, 0.21, 0.24, 1.0)
    checker.inputs["Scale"].default_value = max(4.0, round(size * 2.0))

    nt.links.new(coord.outputs["Object"], checker.inputs["Vector"])
    nt.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    return obj
