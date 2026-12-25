#!/usr/bin/env python3
"""Live offline Blender 5.x Python API (`bpy`) documentation & RNA introspector.

Queries the installed Blender binary directly so agents never guess stale 3.x/4.x APIs.

Usage:
  python3 tools/bpy_docs.py type ShaderNodeBsdfPrincipled
  python3 tools/bpy_docs.py op export_scene.gltf
  python3 tools/bpy_docs.py search "smooth"
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from run_blender import find_blender

INTROSPECT_SNIPPET = r"""
import json, sys, bpy

mode, query = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2]

def dump_type(name):
    cls = getattr(bpy.types, name, None)
    if cls is None:
        return {"error": f"bpy.types.{name} not found"}
    rna = cls.bl_rna
    props = []
    for p in rna.properties:
        if p.identifier == "rna_type":
            continue
        item = {"id": p.identifier, "type": p.type, "desc": p.description}
        if p.type == "ENUM":
            item["items"] = [e.identifier for e in p.enum_items][:20]
        props.append(item)
    funcs = [{"id": f.identifier, "desc": f.description} for f in rna.functions]
    result = {
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "type": name,
        "description": rna.description,
        "properties": props[:60],
        "functions": funcs[:40],
    }
    if name.startswith("ShaderNode"):
        mat = bpy.data.materials.new("__doc_tmp")
        mat.use_nodes = True
        try:
            node = mat.node_tree.nodes.new(name)
            result["inputs"] = [{"name": s.name, "type": s.type} for s in node.inputs]
            result["outputs"] = [{"name": s.name, "type": s.type} for s in node.outputs]
        except Exception:
            pass
        bpy.data.materials.remove(mat)
    return result

def dump_op(name):
    if "." not in name:
        return {"error": "Operator must be formatted as '<category>.<op>' e.g. export_scene.gltf"}
    cat, op_name = name.split(".", 1)
    mod = getattr(bpy.ops, cat, None)
    op = getattr(mod, op_name, None) if mod else None
    if op is None:
        return {"error": f"bpy.ops.{name} not found"}
    rna = op.get_rna_type()
    params = []
    for p in rna.properties:
        if p.identifier == "rna_type":
            continue
        entry = {"id": p.identifier, "type": p.type, "desc": p.description}
        if p.type == "ENUM":
            entry["items"] = [e.identifier for e in p.enum_items][:20]
        params.append(entry)
    return {
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "operator": f"bpy.ops.{name}",
        "description": rna.description,
        "parameters": params[:60],
    }

def search_api(q):
    ql = q.lower()
    types_hit = [n for n in dir(bpy.types) if ql in n.lower()][:40]
    ops_hit = []
    for cat in dir(bpy.ops):
        if cat.startswith("_"):
            continue
        sub = getattr(bpy.ops, cat, None)
        if sub is None:
            continue
        for op_name in dir(sub):
            if op_name.startswith("_"):
                continue
            full = f"{cat}.{op_name}"
            if ql in full.lower():
                ops_hit.append(full)
                if len(ops_hit) >= 40:
                    break
        if len(ops_hit) >= 40:
            break
    return {
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "query": q,
        "matching_types": types_hit,
        "matching_operators": ops_hit,
    }

if mode == "type":
    out = dump_type(query)
elif mode == "op":
    out = dump_op(query)
else:
    out = search_api(query)

print("BPY_DOCS_JSON_START")
print(json.dumps(out, indent=2))
print("BPY_DOCS_JSON_END")
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect live Blender 5.x bpy API offline.")
    parser.add_argument("mode", choices=["type", "op", "search"], help="Lookup mode")
    parser.add_argument("query", help="Type name, operator (cat.op), or search substring")
    args = parser.parse_args()

    blender_bin = find_blender()
    cmd = [
        blender_bin,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python-expr",
        INTROSPECT_SNIPPET,
        "--",
        args.mode,
        args.query,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return proc.returncode

    stdout = proc.stdout
    start = stdout.find("BPY_DOCS_JSON_START")
    end = stdout.find("BPY_DOCS_JSON_END")
    if start == -1 or end == -1:
        print("ERROR: Failed to parse bpy_docs output.", file=sys.stderr)
        print(stdout, file=sys.stderr)
        return 1

    payload = stdout[start + len("BPY_DOCS_JSON_START") : end].strip()
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
