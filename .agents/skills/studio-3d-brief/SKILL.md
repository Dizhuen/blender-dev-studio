---
name: studio-3d-brief
description: Phase 0-1 intake for any 3D asset (character, prop, environment, architecture): captures proportions, scale in meters, silhouette, poly/UV budgets, materials, and explicit Out-of-Scope before writing Blender code.
---

# Studio 3D Brief (Phase 0–1)

Run this skill before writing `assets/<slug>/build.py`. Do not generate geometry until the brief and `spec.json` are approved by the user.

## Phase 0: Discovery Interview (5–8 Questions)

If the user's request is underspecified, ask concise, concrete questions covering:
1. **Asset Class & Starter Template**: `hard_surface_prop`, `stylized_character`, `environment_asset`, or `architectural_piece`.
2. **Physical Dimensions (meters) & Pivot**: exact `W × D × H` in meters and origin rule (`bottom_center` at `Z=0`, or `grid_corner` for modular architecture).
3. **Silhouette & Massing**: primary forms, secondary functional parts, symmetry axes, and key recognizable features from thumbnail distance.
4. **Visual Style & Material Contrast**: stylized vs realistic, 3-value color palette + 1 accent, matte vs metallic roughness contrast.
5. **Target Engine & Budgets**: target triangle cap (`max_tris`), unique `[0,1]` UV vs tiling trim sheet, material slot cap, export format (`GLB` for Godot 4.8 / web, `FBX`, `USD`), rigged or static.
6. **Out-of-Scope**: what must NOT be built in v1 (e.g., interior cavity, facial shapekeys, cloth sim, baked lightmaps).

## Phase 1: Deliverables

After user answers, scaffold the workspace (`make new-asset SLUG=<slug> TEMPLATE=<template>`) and write:

1. `assets/<slug>/brief.md` — concise 1-page specification containing all 6 sections above plus acceptance criteria for the visual inspection pass.
2. `assets/<slug>/spec.json` — machine-readable thresholds consumed by `tools/render_inspect.py`:
   ```json
   {
     "asset": "<slug>",
     "category": "hard_surface_prop",
     "target_dimensions_m": [0.8, 0.5, 0.5],
     "dimension_tolerance_ratio": 0.15,
     "pivot_rule": "bottom_center",
     "max_tris": 10000,
     "allow_open_shells": false,
     "allow_tiling_uvs": false,
     "require_rig": false,
     "export_formats": ["glb"]
   }
   ```

Stop and request user approval of `brief.md` and `spec.json` before starting Phase 2 (Blockout & Iterative Loop).
