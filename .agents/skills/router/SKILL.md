---
name: router
description: Routes any Blender 5.3 / 5.2 LTS 3D modeling, lookdev, inspection, critique, or export task to the exact studio and vendored skills in .agents/skills/.
---

# Blender Dev Studio Router (Blender 5.3.1 / 5.2 LTS)

Read this router first on any 3D modeling task, then load only the 1–3 specialist skills required for the active phase.

## Routing Table

| Phase / Intent | Primary Studio Skill | Complementary Vendored Skills |
|---|---|---|
| New asset idea, art direction, dimensions, budget | `studio-3d-brief` | `blender-scene-setup` |
| Generate → Inspect → Critique → Refine loop | `studio-iterative-loop` | `blender-core`, `blender-asset-qa` |
| Writing `build.py` or `blender_kit/` code | `studio-blender-quality` | `blender-hardsurface-modeling`, `blender-sculpting`, `blender-geometry-nodes` |
| Character, rigging, clothing, hair, shapekeys | `studio-blender-quality` | `blender-character-rigging`, `blender-facial-shapekeys`, `blender-clothing`, `blender-hair-grooming`, `blender-animation` |
| Environment, terrain, modular kits, weather | `studio-blender-quality` | `blender-environment-kits`, `blender-weather-fx`, `blender-simulation` |
| UVs, retopology, PBR materials, baking, NPR | `studio-blender-quality` | `blender-retopology-uv`, `blender-pbr-materials`, `blender-texture-baking`, `blender-stylized-npr` |
| Studio lighting, camera framing, rendering | `studio-iterative-loop` | `3d-lighting`, `3d-composition`, `blender-camera-framing`, `blender-lighting-lookdev`, `blender-rendering`, `blender-compositing` |
| Adversarial visual + geometry critique | `studio-3d-critic-review` | `3d-review`, `blender-asset-qa` |
| Game-ready optimization & GLB/FBX/USD export | `studio-3d-critic-review` | `blender-export-pipelines`, `blender-game-optimization` |

## Mandatory Rules

1. Never guess unfamiliar Blender 5.3 APIs — query live RNA/operators via `python3 tools/bpy_docs.py`.
2. Never report an asset complete after only running `build.py`; always run `make inspect ASSET=<slug>`, read `contact_sheet.png` visually, and check `mesh_audit.json`.
3. Keep `AGENTS.md` and `studio-*` skills authoritative for repo conventions; do not edit vendored `blender-*` or `3d-*` files.
