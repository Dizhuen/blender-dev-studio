---
name: studio-iterative-loop
description: Core autonomous Generate -> Build -> Visual Inspect -> Critique -> Targeted Refine loop for Blender 5.3 assets using render_inspect.py, contact_sheet.png, and mesh_audit.json.
---

# Studio Iterative Loop

Use this skill for every modeling, lookdev, or refinement cycle after `brief.md` and `spec.json` are approved. Never treat a passing Python script as proof of a good 3D model.

## Loop Protocol (Max 5 Autonomous Iterations per Milestone)

1. **Generate / Edit (`assets/<slug>/build.py`)**
   - Keep key dimensions, proportions, bevel widths, and palette colors as named constants at the top of `build.py`.
   - Structure `build.py` in clear stages: `reset_scene` → `blockout/primary` → `secondary/detail` → `apply_transforms & normals` → `UV unwrap` → `materials` → `export`.
2. **Build Headlessly**
   - Run `make build ASSET=<slug>` (executes under `blender -b --factory-startup --disable-autoexec --python-exit-code 1`).
   - Fix any syntax, runtime, or Blender 5.3 API error immediately (verify APIs via `python3 tools/bpy_docs.py`).
3. **Render & Audit**
   - Run `make inspect ASSET=<slug>` to produce:
     - `assets/<slug>/out/contact_sheet.png` (2×4 grid: Front, Back, Left, Right, Top, 3/4 Hero, 3/4 Rear, Clay+Wireframe)
     - `assets/<slug>/out/mesh_audit.json`
4. **Evidence Inspection (Mandatory)**
   - Visually inspect `contact_sheet.png` across all 8 views (check thumbnail silhouette first, then zoom details: seams, contact with Z=0 ground, bevels, wireframe density).
   - Read `mesh_audit.json` and check `overall_status`, `checks`, dimensions, triangle count, normals, UVs, and transforms.
5. **Critique (`assets/<slug>/CRITIQUE.md`)**
   - Apply `studio-3d-critic-review` + `3d-review` to list concrete P0 / P1 / P2 defects grounded in visible pixels or JSON metrics.
6. **Targeted Refine**
   - Fix **all P0** items first, then at most **3 highest-impact P1** items per iteration so regressions remain easy to isolate.
   - Re-run steps 2–5.

## Stop Criteria & Anti-Regression

- **Stop** when `mesh_audit.json` reports `overall_status == "PASS"`, zero P0/P1 visual defects remain against `brief.md`, OR after 5 iterations (present `contact_sheet.png`, `mesh_audit.json`, and remaining P2 items to the user).
- **Anti-Regression Rule**: Never trade a passing geometry/audit check (manifoldness, outward normals, applied scale, Z=0 ground contact) for visual polish. If an edit regresses `mesh_audit.json`, revert or fix the regression before continuing.
- **Stage Checkpoints**: Pause for user review after **Blockout** (proportions & silhouette) before investing in tertiary detailing and shader polish.
