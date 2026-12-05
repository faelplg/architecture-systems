#!/usr/bin/env python3
"""Derive a text alternative for each LikeC4 view from the JSON export.

The alternative is generated from the model, not hand-written:
  - view title and description
  - elements (stable id, kind, title, description, technology, shape)
  - relationships (source, target, title, kind, line style, arrow)
  - for dynamic views, numbered steps in `view.flow` order

Usage:
  python3 text-alternative-from-json.py .generated/likec4.json [output.md] [theme-map.json]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CONTAINER_BOUNDARY_RE = re.compile(r"^Container boundary(?: \([^()]+\))?$")


def txt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        return value.get("txt") or value.get("text") or ""
    return str(value)


def element_line(node: dict) -> str:
    bits = [f"- `{node['id']}` ({node.get('kind')}, shape {node.get('shape')}): {node.get('title')}"]
    desc = txt(node.get("description"))
    if desc:
        bits[0] += f". {desc}"
    if node.get("children"):
        style = node.get("style") or {}
        bits[0] += f" Parent boundary: {style.get('border')}, fill opacity {style.get('opacity')}%."
    if node.get("technology"):
        bits[0] += f" Technology: {txt(node['technology'])}."
    return bits[0]


def rel_line(edge: dict, prefix: str = "-") -> str:
    kind = edge.get("kind") or "untyped"
    line = edge.get("line") or ""
    head = edge.get("head") or ""
    label = edge.get("label") or "(no label)"
    return f"{prefix} `{edge['source']}` → `{edge['target']}` [{kind}, {line}, {head}]: {label}"


DEFAULT_THEME = Path(__file__).resolve().parents[1] / "themes/demerzel/theme-map.json"


def view_text(view: dict, theme: dict) -> str:
    lines = [f"# {view.get('title') or view['id']}", ""]
    desc = txt(view.get("description"))
    if desc:
        lines += [desc, ""]
    lines += ["## Elements", ""]
    for node in view.get("nodes") or []:
        lines.append(element_line(node))
    edges = {e["id"]: e for e in (view.get("edges") or [])}
    flow = view.get("flow")
    if flow:
        lines += ["", "## Numbered steps", ""]
        for i, step_id in enumerate(flow, 1):
            edge = edges.get(step_id)
            if edge:
                lines.append(rel_line(edge, prefix=f"{i}."))
            else:
                raise ValueError(f"Flow step {step_id} is missing from edges")
        # Still list any edges not in the flow
        leftover = [e for e in (view.get("edges") or []) if e["id"] not in flow]
        if leftover:
            lines += ["", "## Other relationships", ""]
            for e in leftover:
                lines.append(rel_line(e))
    else:
        lines += ["", "## Relationships", ""]
        for e in view.get("edges") or []:
            lines.append(rel_line(e))
    if view.get("notation"):
        lines += ["", "## Legend", ""]
        # One entry per meaning, retaining all the shapes used for that notation.
        notations = {}
        system_boundary = theme["group"]["notation"]
        container_boundary = theme["group"].get("containerNotation")
        parent_boundary_titles = set()
        for node in (view.get("nodes") or []):
            if not node.get("children"):
                continue
            notation = node.get("notation") or ""
            if (
                notation == system_boundary
                or notation == container_boundary
                or CONTAINER_BOUNDARY_RE.match(notation)
            ):
                parent_boundary_titles.add(notation)
        for n in (view["notation"].get("nodes") or []):
            entry = notations.setdefault(n["title"], {"shapes": [], "kinds": [], "is_boundary": False})
            if n["title"] in parent_boundary_titles:
                entry["is_boundary"] = True
            for key, values in (("shapes", [n.get("shape")]), ("kinds", n.get("kinds") or [])):
                for value in values:
                    if value and value not in entry[key]:
                        entry[key].append(value)
        for title, entry in notations.items():
            shapes = ', '.join(entry['shapes'])
            kinds = ', '.join(entry['kinds'])
            if entry["is_boundary"]:
                detail = f"{theme['group']['border']} group, fill opacity {theme['group']['opacity']}%"
            else:
                detail = f"kind {kinds}"
            lines.append(f"- {title} (shape {shapes}, {detail})")
    lines += ["", "## Relationship key", ""]
    for rel in theme["relationships"].values():
        lines.append(f"- `{rel['sample']}` {rel['notation']}.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else
                ".generated/likec4.json")
    data = json.loads(path.read_text())
    theme_path = Path(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_THEME
    theme = json.loads(theme_path.read_text())
    parts = []
    models = data if isinstance(data, list) else [data]
    for model in models:
        for view in model["views"].values():
            if view.get("nodes"):
                parts.append(view_text(view, theme))
    if not parts:
        raise ValueError("No populated views in JSON export")
    text = "<!-- Generated from LikeC4 JSON. Do not edit. -->\n\n" + "\n".join(parts)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else path.parent / "text-alternatives.md"
    out.write_text(text)
    print(text)
    print(f"\n# wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
