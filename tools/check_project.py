#!/usr/bin/env python3
"""Static integrity validator for Dizhuen/blender-dev-studio.

Checks:
1. Python syntax of all scripts in blender_kit/, tools/, templates/, tests/.
2. Required root multi-agent files (AGENTS.md, CLAUDE.md, GEMINI.md, .gemini/settings.json, .github/copilot-instructions.md).
3. Valid YAML frontmatter (`name` matching folder + non-empty `description`) for all skills in .agents/skills/.
4. Template completeness (build.py, brief.md, spec.json valid JSON).
5. Absence of removed legacy Blender 3.x/4.x APIs in blender_kit/, tools/, templates/.
"""

from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

BANNED_LEGACY_PATTERNS = [
    (r"\.use_auto_smooth\b", "mesh.use_auto_smooth was removed in Blender 4.1"),
    (r"['\"]BLENDER_EEVEE_NEXT['\"]", "BLENDER_EEVEE_NEXT was renamed back to BLENDER_EEVEE in Blender 5.0"),
    (r"\bscene\.node_tree\b", "scene.node_tree was replaced by scene.compositing_node_group in Blender 5.0"),
    (r"\bimport\s+bgl\b", "bgl module was removed in Blender 4.x/5.x"),
]


def parse_frontmatter(skill_md: Path) -> tuple[str | None, str | None]:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, None
    end = text.find("\n---", 3)
    if end == -1:
        return None, None
    block = text[3:end]
    name_m = re.search(r"^name:\s*(.+)$", block, re.MULTILINE)
    desc_m = re.search(r"^description:\s*(.+)$", block, re.MULTILINE)
    name = name_m.group(1).strip().strip("\"'") if name_m else None
    desc = desc_m.group(1).strip().strip("\"'") if desc_m else None
    return name, desc


def main() -> int:
    errors: list[str] = []

    # 1. Required root multi-agent files
    required_files = [
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        ".gemini/settings.json",
        ".github/copilot-instructions.md",
        "docs/START_NEW_ASSET.md",
        "Makefile",
        "README.md",
    ]
    for rel in required_files:
        if not (REPO_ROOT / rel).is_file():
            errors.append(f"Missing required file: {rel}")

    # 2. Python syntax & banned legacy API scan
    py_dirs = ["blender_kit", "tools", "templates", "tests"]
    py_files: list[Path] = []
    for d in py_dirs:
        p = REPO_ROOT / d
        if p.is_dir():
            py_files.extend(sorted(p.rglob("*.py")))

    for pyf in py_files:
        try:
            py_compile.compile(str(pyf), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Syntax error in {pyf.relative_to(REPO_ROOT)}: {exc}")

        if pyf.name == "check_project.py":
            continue
        content = pyf.read_text(encoding="utf-8")
        for pattern, reason in BANNED_LEGACY_PATTERNS:
            if re.search(pattern, content):
                errors.append(f"Banned legacy API in {pyf.relative_to(REPO_ROOT)}: {reason}")

    # 3. Skills YAML frontmatter check
    skills_root = REPO_ROOT / ".agents" / "skills"
    skill_dirs = sorted(d for d in skills_root.iterdir() if d.is_dir()) if skills_root.is_dir() else []
    if len(skill_dirs) == 0:
        errors.append("No skills found in .agents/skills/")

    for sdir in skill_dirs:
        sfile = sdir / "SKILL.md"
        if not sfile.is_file():
            errors.append(f"Missing SKILL.md in {sdir.relative_to(REPO_ROOT)}")
            continue
        name, desc = parse_frontmatter(sfile)
        if name != sdir.name:
            errors.append(f"Skill frontmatter name '{name}' != folder '{sdir.name}' in {sfile.relative_to(REPO_ROOT)}")
        if not desc:
            errors.append(f"Missing frontmatter description in {sfile.relative_to(REPO_ROOT)}")

    # 4. Template completeness check
    templates_root = REPO_ROOT / "templates"
    template_dirs = sorted(d for d in templates_root.iterdir() if d.is_dir()) if templates_root.is_dir() else []
    for tdir in template_dirs:
        for req in ("build.py", "brief.md", "spec.json"):
            f = tdir / req
            if not f.is_file():
                errors.append(f"Template {tdir.name} missing {req}")
            elif req == "spec.json":
                try:
                    json.loads(f.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    errors.append(f"Invalid JSON in {f.relative_to(REPO_ROOT)}: {exc}")

    if errors:
        print("FAILED static checks:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"OK: Blender 5.3 studio verified ({len(py_files)} Python files, "
        f"{len(template_dirs)} templates, {len(skill_dirs)} skills)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
