"""Deterministic scene bootstrap, metric unit lock, and collection management."""

from __future__ import annotations

import random
import bpy


def reset_scene(seed: int = 42, collection_name: str = "Asset") -> bpy.types.Collection:
    """Clear the scene, lock metric units (1 BU = 1 m), seed RNG, and return main collection."""
    random.seed(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scn = bpy.context.scene
    scn.unit_settings.system = "METRIC"
    scn.unit_settings.scale_length = 1.0
    scn.unit_settings.length_unit = "METERS"

    # Set AgX color management safely when available
    try:
        scn.view_settings.view_transform = "AgX"
    except TypeError:
        scn.view_settings.view_transform = "Standard"
    scn.view_settings.look = "None"
    scn.view_settings.exposure = 0.0
    scn.view_settings.gamma = 1.0

    return ensure_collection(collection_name)


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    """Get or create a collection linked under parent (or scene root)."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target_parent = parent if parent is not None else bpy.context.scene.collection
        target_parent.children.link(col)
    return col


def link_to_collection(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    """Ensure obj is linked exclusively to col."""
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def get_mesh_objects(collection: bpy.types.Collection | None = None) -> list[bpy.types.Object]:
    """Return all MESH objects in the scene or a specific collection."""
    objs = collection.all_objects if collection is not None else bpy.context.scene.objects
    return [o for o in objs if o.type == "MESH" and not o.name.startswith("__studio_")]
