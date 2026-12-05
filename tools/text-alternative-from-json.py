#!/usr/bin/env python3
"""Derive a text alternative for each LikeC4 view from the JSON export.

The alternative is generated from the model, not hand-written:
  - view title and description
  - elements (stable id, kind, title, description, technology, shape)
  - relationships (source, target, title, kind, line style, arrow)
  - for dynamic views, numbered steps in `view.flow` order

Usage:
  python3 text-alternative-from-json.py .generated/likec4.json [output.md] [theme-map.json]
      [--views-prefix target_,diff_ --adr-dir proposals/<name>/adr]

With --views-prefix, only views whose id starts with a listed prefix are
written. Proposal views gain a `## Proposed` section (target_* views, New items)
or a `## Diff` section (diff_* views, New, Removed and Changed items with ADR
links), derived from model tags and metadata through tools/target-diff.py, and a
proposal-marks block in the legend. Without the flags the output is unchanged.
"""
from __future__ import annotations

import importlib.util
import json
import os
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
_TARGET_DIFF = None


def target_diff():
    """tools/target-diff.py owns the edge status rule and the identifiers."""
    global _TARGET_DIFF
    if _TARGET_DIFF is None:
        spec = importlib.util.spec_from_file_location(
            "target_diff", Path(__file__).resolve().parent / "target-diff.py")
        _TARGET_DIFF = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_TARGET_DIFF)
    return _TARGET_DIFF


def adr_link(adr: str, adr_dir: Path | None, out_dir: Path | None) -> str:
    if adr_dir is None:
        return adr
    files = sorted(adr_dir.glob(f"adr-{adr.split('-')[1]}-*.md"))
    if len(files) != 1:
        raise ValueError(f"{adr} needs exactly one file in {adr_dir}")
    target = os.path.relpath(files[0], out_dir) if out_dir else files[0].as_posix()
    return f"[{adr}]({Path(target).as_posix()})"


def proposal_lines(view: dict, model: dict, theme: dict, adr_dir: Path | None, out_dir: Path | None) -> list[str]:
    """`## Proposed` (target_*: New only) or `## Diff` (diff_*: New, Removed, Changed)."""
    td = target_diff()
    mode = td.view_mode(view["id"])
    words = theme["diff"]["words"]
    tm = td.Model(model)
    entries = []
    for node in view.get("nodes") or []:
        element = tm.elements.get(node.get("modelRef") or node["id"])
        if not element:
            continue
        status, adr = td.relation_status(element)
        if status:
            text = element.get("title")
            if status == "changed":
                text = (element.get("metadata") or {}).get("change")
            entries.append((status, f"`{element['id']}` ({element.get('kind')})", text, adr))
    shown, problems = td.shown_relations(view, tm)
    if problems:
        raise ValueError("; ".join(problems))
    for rid, status in shown.items():
        rel = tm.relations[rid]
        if not status:
            continue
        _, adr = td.relation_status(rel)
        text = (rel.get("metadata") or {}).get("change") if status == "changed" else rel.get("title")
        ident = td.relation_ident(td.endpoint(rel["source"]), td.endpoint(rel["target"]), rel.get("kind"))
        entries.append((status, ident, text, adr))
    if mode == "target":
        entries = [e for e in entries if e[0] == "new"]
    order = {status: index for index, status in enumerate(td.STATUSES)}
    entries = sorted(set(entries), key=lambda e: (order[e[0]], e[1]))
    heading = "## Proposed" if mode == "target" else "## Diff"
    lines = ["", heading, ""]
    if not entries:
        lines.append("- None.")
    for status, ident, text, adr in entries:
        word = words["proposed"] if mode == "target" else words[status]
        lines.append(f"- {word}: {ident} - {text}. {adr_link(adr, adr_dir, out_dir)}")
    return lines


def proposal_legend(view: dict, theme: dict) -> list[str]:
    mode = target_diff().view_mode(view["id"])
    keys = ("unchanged", "proposed") if mode == "target" else ("unchanged", "new", "removed", "changed")
    return ["", "### Proposal marks", ""] + [f"- {theme['diff']['notation'][key]}." for key in keys]


def view_text(view: dict, theme: dict, model: dict | None = None,
              adr_dir: Path | None = None, out_dir: Path | None = None) -> str:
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
    proposal = model is not None and target_diff().view_mode(view["id"]) is not None
    if proposal:
        lines += proposal_lines(view, model, theme, adr_dir, out_dir)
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
    if proposal:
        lines += proposal_legend(view, theme)
    lines += ["", "## Relationship key", ""]
    for rel in theme["relationships"].values():
        lines.append(f"- `{rel['sample']}` {rel['notation']}.")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> tuple[list[str], dict]:
    positional, options = [], {}
    i = 0
    while i < len(argv):
        if argv[i] in ("--views-prefix", "--adr-dir"):
            if i + 1 >= len(argv):
                raise ValueError(f"{argv[i]} needs a value")
            options[argv[i]] = argv[i + 1]
            i += 2
        else:
            positional.append(argv[i])
            i += 1
    return positional, options


def main() -> int:
    args, options = parse_args(sys.argv[1:])
    path = Path(args[0] if args else ".generated/likec4.json")
    data = json.loads(path.read_text())
    theme_path = Path(args[2]) if len(args) > 2 else DEFAULT_THEME
    theme = json.loads(theme_path.read_text())
    out = Path(args[1]) if len(args) > 1 else path.parent / "text-alternatives.md"
    prefixes = tuple(p for p in options.get("--views-prefix", "").split(",") if p)
    adr_dir = Path(options["--adr-dir"]) if "--adr-dir" in options else None
    parts = []
    models = data if isinstance(data, list) else [data]
    for model in models:
        for view in model["views"].values():
            if prefixes and not view["id"].startswith(prefixes):
                continue
            if view.get("nodes"):
                if prefixes:
                    parts.append(view_text(view, theme, model, adr_dir, out.parent))
                else:
                    parts.append(view_text(view, theme))
    if not parts:
        raise ValueError("No populated views in JSON export")
    text = "<!-- Generated from LikeC4 JSON. Do not edit. -->\n\n" + "\n".join(parts)
    out.write_text(text)
    print(text)
    print(f"\n# wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
