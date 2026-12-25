"""Blender 5.x safe Principled BSDF materials and diagnostic Clay+Wireframe override."""

from __future__ import annotations

import bpy


def _ensure_node_tree(mat: bpy.types.Material) -> bpy.types.NodeTree:
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    assert nt is not None
    return nt


def make_pbr_material(
    name: str,
    base_color: tuple[float, float, float, float] = (0.6, 0.6, 0.6, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.5,
    coat_weight: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    noise_roughness_var: float = 0.0,
) -> bpy.types.Material:
    """Create or update a clean Principled BSDF material using Blender 5.x socket names."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = _ensure_node_tree(mat)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if noise_roughness_var > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-500, -150)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-300, -150)
        noise.inputs["Scale"].default_value = 12.0
        noise.inputs["Detail"].default_value = 4.0

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.location = (-100, -150)
        map_r.inputs["To Min"].default_value = max(0.04, roughness - noise_roughness_var)
        map_r.inputs["To Max"].default_value = min(0.98, roughness + noise_roughness_var)

        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_clay_wireframe_material(name: str = "__studio_clay_wire") -> bpy.types.Material:
    """Create a Cycles CPU diagnostic material mixing neutral gray clay with dark wireframe lines."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = _ensure_node_tree(mat)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.location = (-180, 160)
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 1.25

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (40, 120)
    mix_col.inputs["A"].default_value = (0.56, 0.58, 0.62, 1.0)
    mix_col.inputs["B"].default_value = (0.04, 0.05, 0.07, 1.0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    bsdf.inputs["Roughness"].default_value = 0.65
    bsdf.inputs["Metallic"].default_value = 0.0

    nt.links.new(wire.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_material(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    """Assign mat cleanly as the single active material on obj."""
    if obj.type != "MESH" or obj.data is None:
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)
