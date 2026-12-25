# AGENTS.md — Dizhuen/blender-dev-studio

Single source of truth for AI coding and 3D-modeling agents working in this repository.

## Engine & Repository Ground Truth

- **Engine**: **Blender 5.3.1** (latest stable, embedded **Python 3.13**; compatible with **Blender 5.2 LTS**, `bpy.app.version >= (5, 2, 0)`).
- **Execution Mode**: Headless-first (`blender -b --factory-startup --disable-autoexec --python-exit-code 1`). Zero GUI or BlenderMCP requirement.
- **Core Loop**: `Brief (Phase 0-1) -> Blockout -> Build (.blend + .glb) -> Visual Inspect (8-view contact_sheet.png + mesh_audit.json) -> Visual Read & 4-Lens Critique -> Targeted Refine -> Repeat until PASS`.
- **Workspace Layout**:
  - `blender_kit/` — reusable pure-Python modeling, placement, UV, PBR material, studio lighting, camera auto-framing, and export helpers.
  - `tools/` — `setup_blender.sh`, `run_blender.py`, `render_inspect.py`, `bpy_docs.py`, `check_project.py`.
  - `templates/` — 4 runnable procedural starters (`hard_surface_prop`, `stylized_character`, `environment_asset`, `architectural_piece`).
  - `assets/<slug>/` — active asset workspaces (`brief.md`, `spec.json`, `build.py`, `CRITIQUE.md`, `out/`).
  - `.agents/skills/` — **36 Agent Skills** (`router`, 4 custom `studio-*`, 28 MIT `blender-*` from `EL4CTEO/blender-skills`, 3 MIT `3d-*` from `digitalkeed/blender-agent-skills`).

## Essential Commands

```bash
# 1. Install/verify official Blender 5.3.1 (Linux x86_64) into .blender/5.3.1
make setup

# 2. Static validation (Python syntax, AGENTS/wrappers, 36 skills frontmatter, banned legacy 4.x APIs)
make check

# 3. Query live Blender 5.3.1 Python API (ALWAYS verify unfamiliar APIs before guessing)
python3 tools/bpy_docs.py type ShaderNodeBsdfPrincipled
python3 tools/bpy_docs.py op export_scene.gltf
python3 tools/bpy_docs.py search "smooth"

# 4. Scaffold a new asset from a template
make new-asset SLUG=my_prop TEMPLATE=hard_surface_prop

# 5. Build an asset (.blend + .glb) headlessly
make build ASSET=my_prop

# 6. Render 8-view contact_sheet.png + mesh_audit.json (Cycles CPU, zero Xvfb/GPU required)
make inspect ASSET=my_prop

# 7. Run headless Blender unit tests & template smoke suite
make test
```

## Skill Routing

Always read `.agents/skills/router/SKILL.md` first, then load only the specialist skills needed for the current phase:

- **Phase 0–1 (Brief & Scope)**: `studio-3d-brief`
- **Core Generate → Inspect → Critique → Refine Loop**: `studio-iterative-loop`
- **Code & Geometry Conventions**: `studio-blender-quality` + relevant `blender-*` specialist (`blender-hardsurface-modeling`, `blender-sculpting`, `blender-retopology-uv`, `blender-pbr-materials`, `blender-geometry-nodes`, `blender-character-rigging`, `blender-environment-kits`, etc.)
- **Visual Lookdev & Critique**: `studio-3d-critic-review`, `3d-review`, `3d-lighting`, `3d-composition`, `blender-asset-qa`
- **Export & Engine Verification**: `blender-export-pipelines`, `blender-game-optimization`

## Blender 5.3 / 5.2 LTS Invariants

1. **Units & Transforms**: Always start `build.py` with `blender_kit.scene.reset_scene(seed=42)` (Metric, `1 BU = 1 m`). Apply scale/rotation (`blender_kit.mesh.apply_transforms`) before UVs, bevels, or export. Never leave negative scales.
2. **Smooth Shading**: `mesh.use_auto_smooth` was removed in 4.1. Use `blender_kit.mesh.shade_smooth_by_angle()` (or `bpy.ops.object.shade_smooth()` + `WeightedNormal` modifier).
3. **Principled BSDF Sockets (5.x)**: Use `Subsurface Weight`, `Specular IOR Level`, `Transmission Weight`, `Coat Weight`, `Coat Roughness`, `Sheen Weight`, `Emission Color`, `Emission Strength`. Legacy names (`Specular`, `Subsurface`, `Clearcoat`, `Transmission`, `Emission`) raise `KeyError`.
4. **Headless Rendering**: Default to `CYCLES` on `CPU` (`scene.cycles.device = 'CPU'`, `OPENIMAGEDENOISE`, `AgX` view transform). If EEVEE is ever used, its enum in 5.x is `'BLENDER_EEVEE'` (NOT `'BLENDER_EEVEE_NEXT'`).
5. **Compositor & Actions (5.0+)**: `scene.node_tree` is replaced by `scene.compositing_node_group`. `action.fcurves` is removed; use `bpy_extras.anim_utils.action_get_channelbag_for_slot()`.
6. **glTF / Godot 4.8 Export**: Use `export_format='GLB'`, `export_yup=True`, `export_apply=True`, `export_normals=True`, `export_materials='EXPORT'`.
7. **Placement**: Never hard-code fragile absolute Z coordinates for stacked parts; use `blender_kit.placement.snap_to_ground()` and `stack_on()`.

## Verification Gates (Required Before Claiming Done)

1. `python3 tools/check_project.py` exits `0`.
2. `make build ASSET=<slug>` exits `0` under `--python-exit-code 1`.
3. `make inspect ASSET=<slug>` produces both `contact_sheet.png` and `mesh_audit.json`.
4. You **MUST** visually inspect `contact_sheet.png` (all 8 views: Front, Back, Left, Right, Top, 3/4 Hero, 3/4 Rear, Clay+Wireframe) AND verify `mesh_audit.json` has `overall_status == "PASS"` (zero P0 blockers).

## NEVER Do

- NEVER declare a 3D model "done" after only a passing Python script — script success is not visual success.
- NEVER edit vendored third-party skills in `.agents/skills/blender-*` or `.agents/skills/3d-*` for repo-specific rules; put repo conventions in `studio-*` skills or `AGENTS.md`.
- NEVER use removed legacy APIs (`use_auto_smooth`, `BLENDER_EEVEE_NEXT`, `scene.node_tree`, `action.fcurves`, `bgl`).
- NEVER run Blender scripts without `--python-exit-code 1` before `-P` (otherwise Python exceptions silently exit `0`).
