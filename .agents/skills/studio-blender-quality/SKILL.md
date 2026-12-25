---
name: studio-blender-quality
description: Enforces repo-specific blender_kit conventions, deterministic bmesh/modifier construction, and Blender 5.3 / 5.2 LTS API invariants for headless Python scripts.
---

# Studio Blender Quality Standards

Load this skill whenever writing or modifying `assets/<slug>/build.py`, `templates/*/build.py`, or `blender_kit/`.

## Mandatory Construction Rules

1. **Deterministic Scene Bootstrap**
   - Always begin `build()` with `blender_kit.scene.reset_scene(seed=42)`. This clears default objects, sets Metric units (`1 BU = 1 m`), and seeds Python's RNG.
   - Group geometry cleanly under named collections (e.g., `Asset`, `Rig`).
2. **Prefer `bmesh` + Non-Destructive Modifiers**
   - Build geometry with `bmesh` (`blender_kit.mesh.create_bmesh_object`) and stack clean modifiers (`BEVEL` with `limit_method='ANGLE'`, `MIRROR`, `SOLIDIFY`, `WEIGHTED_NORMAL`, `SUBSURF`).
   - Avoid fragile `bpy.ops.mesh.*` Edit-Mode calls that depend on active viewport context.
3. **Parametric Placement (Zero Floating Parts)**
   - Never hard-code fragile world Z numbers for stacked components. Use `blender_kit.placement.snap_to_ground(obj, z=0.0)` and `blender_kit.placement.stack_on(top_obj, base_obj, overlap=0.002)`.
   - Finish with `blender_kit.placement.center_xy()` and `snap_to_ground()` so the asset sits cleanly on `Z = 0` with pivot at bottom-center (unless `spec.json` specifies `grid_corner`).
4. **Transforms, Normals & UVs**
   - Call `blender_kit.mesh.recalc_normals(obj)` and `blender_kit.mesh.apply_transforms(obj)` before UV unwrapping and export.
   - Unwrap every mesh via `blender_kit.uv.smart_unwrap(obj)` so no object ships without UVs.
5. **PBR Materials (Blender 5.x Safe)**
   - Use `blender_kit.materials.make_pbr_material(...)` with descriptive names (never `Material.001`).
   - Only use Blender 5.x `Principled BSDF` socket names: `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Subsurface Weight`, `Specular IOR Level`, `Transmission Weight`, `Coat Weight`, `Coat Roughness`, `Sheen Weight`, `Emission Color`, `Emission Strength`.
6. **Blender 5.3 / 5.2 LTS API Guardrails**
   - Never use `mesh.use_auto_smooth` (removed in 4.1) — use `blender_kit.mesh.shade_smooth_by_angle()`.
   - Never use `'BLENDER_EEVEE_NEXT'` (use `'BLENDER_EEVEE'`), `scene.node_tree` (use `scene.compositing_node_group`), `action.fcurves` (use `bpy_extras.anim_utils.action_get_channelbag_for_slot()`), or `bgl`.
   - Always verify uncertain operators or properties via `python3 tools/bpy_docs.py`.
7. **Clean Export**
   - Save `.blend` via `blender_kit.export.save_blend()` and export `.glb` via `blender_kit.export.export_glb()` (`export_yup=True`, `export_apply=True`, `export_normals=True`, `export_materials='EXPORT'`).
