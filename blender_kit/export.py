"""Clean .blend, glTF 2.0 (.glb for Godot 4.8 / Web / Unity), FBX, and OBJ exporters."""

from __future__ import annotations

import json
from pathlib import Path
import bpy


def save_blend(filepath: str | Path) -> Path:
    """Save the current Blender scene to filepath, creating parent directories."""
    out = Path(filepath).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    return out


def export_glb(
    filepath: str | Path,
    use_selection: bool = False,
    export_tangents: bool = False,
) -> Path:
    """Export clean glTF 2.0 binary (.glb) compatible with Godot 4.8, Unity, Unreal, and Web."""
    out = Path(filepath).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        use_selection=use_selection,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=export_tangents,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    return out


def export_fbx(filepath: str | Path, use_selection: bool = False) -> Path:
    """Export FBX with applied modifiers and standard scale."""
    out = Path(filepath).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(out),
        use_selection=use_selection,
        use_mesh_modifiers=True,
        bake_space_transform=True,
        object_types={"MESH", "ARMATURE"},
    )
    return out


def export_obj(filepath: str | Path, use_selection: bool = False) -> Path:
    """Export Wavefront OBJ using Blender 4.x/5.x native wm.obj_export operator."""
    out = Path(filepath).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.obj_export(
        filepath=str(out),
        export_selected_objects=use_selection,
        apply_modifiers=True,
        export_uv=True,
        export_normals=True,
        export_materials=True,
    )
    return out


def write_manifest(filepath: str | Path, data: dict) -> Path:
    """Write structured JSON build/export manifest."""
    out = Path(filepath).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out
