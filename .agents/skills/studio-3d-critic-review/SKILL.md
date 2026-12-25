---
name: studio-3d-critic-review
description: 4-lens adversarial visual and geometry audit (Silhouette & Proportions, Topology & UVs, Shading & Lighting, Engine/Export Readiness) using contact_sheet.png and mesh_audit.json with a strict P0/P1/P2 rubric.
---

# Studio 3D Critic Review

Run this skill after `make inspect ASSET=<slug>` and pair it with `3d-review` for lighting/value critique. Ground every finding in visible pixels from `contact_sheet.png` or exact numbers from `mesh_audit.json`.

## 4 Audit Lenses

1. **Silhouette & Proportions (Thumbnail → Detail)**
   - Is the subject immediately recognizable from Front, Side, Top, and 3/4 views?
   - Do dimensions match `spec.json` (`target_dimensions_m`) within tolerance?
   - Are any sub-parts floating above `Z = 0`, sinking into the floor, or intersecting unintentionally?
2. **Topology & UVs**
   - Check `mesh_audit.json`: triangle count vs `max_tris`, quad ratio, n-gons, non-manifold edges, loose verts/edges, interior faces, inverted normals.
   - Inspect tile 8 (Clay + Wireframe): is edge density balanced, or are bevels/curves faceted or wasted on flat planes?
   - Are all meshes unwrapped (`objects_missing_uv == []`) with UVs inside `[0, 1]` and zero degenerate UV faces?
3. **Shading & Material Readability**
   - Do distinct materials (metal, matte paint, rubber, wood, stone, emissive) separate clearly by value and roughness in the 3/4 Hero and 3/4 Rear tiles?
   - Are there dark shading pinches, faceted normals on curved surfaces, or flat plastic-looking uniformity?
4. **Engine & Export Readiness (Godot 4.8 / glTF 2.0)**
   - Unapplied scale/rotation (`unapplied_scale_objects == []`, `negative_scale_objects == []`)?
   - Correct pivot (`ground_z_error_m <= 0.005 m`) and clean named material slots?
   - For rigged characters: zero unweighted vertices and valid Armature modifier?

## Severity Rubric

- **P0 (Blocker — must fix before delivery)**:
  - `mesh_audit.json` `overall_status == "FAIL"`
  - Floating/disconnected parts, inside-out normals, blank/clipped render, scale off by >15%, unapplied or negative scale.
- **P1 (Major — fix in next iteration)**:
  - `WARN` in `mesh_audit.json` on topology/UVs, unreadable silhouette from an orthographic view, obvious shading artifacts, missing primary/secondary feature from `brief.md`.
- **P2 (Polish — optional after P0/P1 clear)**:
  - Subtle bevel width balance, micro-roughness breakup, edge wear accents, texel density optimization.

## Output Format (`assets/<slug>/CRITIQUE.md`)

For each finding state: **[Severity] [Lens] Evidence (tile/metric) → Likely Cause → Exact Smallest Fix → Verification Check**.
Do not modify code during a pure review pass unless instructed to refine.
