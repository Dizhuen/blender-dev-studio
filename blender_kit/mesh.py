"""Context-free bmesh construction, transforms, normals, and non-destructive modifiers."""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .scene import link_to_collection


def create_bmesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Convert a BMesh into a Mesh object, recalc normals, free BMesh, and link to collection."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_data = bpy.data.meshes.new(name)
    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()

    obj = bpy.data.objects.new(name, mesh_data)
    target_col = collection if collection is not None else bpy.context.scene.collection
    link_to_collection(obj, target_col)
    return obj


def make_box(
    name: str,
    size: tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a clean manifold box centered at origin with exact (W, D, H) meters."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    return create_bmesh_object(name, bm, collection)


def make_cylinder(
    name: str,
    radius: float = 0.25,
    depth: float = 1.0,
    segments: int = 24,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a clean capped manifold cylinder centered at origin."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    return create_bmesh_object(name, bm, collection)


def make_cone(
    name: str,
    radius1: float = 0.3,
    radius2: float = 0.1,
    depth: float = 0.8,
    segments: int = 24,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a clean capped frustum/cone centered at origin."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    return create_bmesh_object(name, bm, collection)


def make_uv_sphere(
    name: str,
    radius: float = 0.5,
    u_segments: int = 24,
    v_segments: int = 16,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a clean UV sphere centered at origin."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm,
        u_segments=u_segments,
        v_segments=v_segments,
        radius=radius,
    )
    return create_bmesh_object(name, bm, collection)


def make_icosphere(
    name: str,
    radius: float = 0.5,
    subdivisions: int = 2,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a clean icosphere centered at origin."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    return create_bmesh_object(name, bm, collection)


def recalc_normals(obj: bpy.types.Object) -> None:
    """Recalculate outward-facing normals on a mesh object using bmesh."""
    if obj.type != "MESH" or obj.data is None:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_transforms(
    obj: bpy.types.Object,
    location: bool = False,
    rotation: bool = True,
    scale: bool = True,
) -> None:
    """Bake rotation/scale (and optionally location) directly into mesh data (context-free)."""
    if obj.type != "MESH" or obj.data is None:
        return
    loc_mat = Matrix.Translation(obj.location) if location else Matrix.Identity(4)
    rot_mat = obj.rotation_euler.to_matrix().to_4x4() if rotation else Matrix.Identity(4)
    scale_mat = (
        Matrix.Diagonal((obj.scale.x, obj.scale.y, obj.scale.z, 1.0))
        if scale
        else Matrix.Identity(4)
    )
    mat = loc_mat @ rot_mat @ scale_mat
    if mat != Matrix.Identity(4):
        obj.data.transform(mat)
        obj.data.update()
        if location:
            obj.location = Vector((0.0, 0.0, 0.0))
        if rotation:
            obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        if scale:
            obj.scale = Vector((1.0, 1.0, 1.0))
        if mat.determinant() < 0.0:
            recalc_normals(obj)


def shade_smooth_by_angle(obj: bpy.types.Object, angle_deg: float = 35.0) -> None:
    """Blender 5.x safe smooth shading by angle (replaces removed legacy auto-smooth)."""
    if obj.type != "MESH" or obj.data is None:
        return
    threshold = math.radians(angle_deg)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            angle = edge.calc_face_angle(0.0)
            edge.smooth = angle < threshold
        else:
            edge.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def add_bevel(
    obj: bpy.types.Object,
    width: float = 0.015,
    segments: int = 2,
    angle_limit_deg: float = 30.0,
    name: str = "Bevel",
) -> bpy.types.Modifier:
    """Add a clean angle-limited Bevel modifier with clamp overlap enabled."""
    mod = obj.modifiers.new(name=name, type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_limit_deg)
    mod.use_clamp_overlap = True
    mod.harden_normals = False
    return mod


def add_weighted_normal(obj: bpy.types.Object, name: str = "WeightedNormal") -> bpy.types.Modifier:
    """Add a WeightedNormal modifier for crisp hard-surface shading."""
    mod = obj.modifiers.new(name=name, type="WEIGHTED_NORMAL")
    mod.keep_sharp = True
    return mod


def add_mirror(
    obj: bpy.types.Object,
    axis: str = "X",
    use_clip: bool = True,
    merge_threshold: float = 0.001,
    name: str = "Mirror",
) -> bpy.types.Modifier:
    """Add a Mirror modifier along X, Y, or Z."""
    mod = obj.modifiers.new(name=name, type="MIRROR")
    mod.use_axis = (axis == "X", axis == "Y", axis == "Z")
    mod.use_clip = use_clip
    mod.merge_threshold = merge_threshold
    return mod
