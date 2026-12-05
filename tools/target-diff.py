#!/usr/bin/env python3
"""Classify and check a current-vs-target architecture proposal.

A proposal project holds a vendored, byte-identical current model
(see vendor-baseline.py) plus a delta that uses LikeC4 `extend`, status tags
(`new`, `changed`, `removed`), one `adr-nnnn` tag per marked item, and
`field`/`was`/`becomes`/`change` metadata on Changed items. This tool compares
the current model with the target model structurally, so the marks cannot
drift from the models.

Usage:
  python3 tools/target-diff.py validate-current [proposal-dir]
  python3 tools/target-diff.py classify [proposal-dir]
  python3 tools/target-diff.py check [proposal-dir]

validate-current  `likec4 validate` of the vendored current model in a
                  temporary project, and of $DEMERZEL_ROOT/docs/architecture
                  when DEMERZEL_ROOT is set.
classify          Writes <proposal>/generated/diff-classification.json.
check             Fails on any inconsistency listed in check_all(), including
                  a committed classification that differs from a fresh run.

Only views whose id starts with `target_` or `diff_` are published.
Words and label formats come from the theme map's `diff` block.
Exit codes: 0 pass, 1 check failures, 2 usage or tool errors.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROPOSAL = ROOT / "proposals/demerzel-target"
THEME_CONFIG = ROOT / "themes/demerzel/likec4.config.json"
THEME_MAP = ROOT / "themes/demerzel/theme-map.json"
LIKEC4 = ROOT / "node_modules/.bin/likec4"
STATUSES = ("new", "removed", "changed")
PUBLISHED_PREFIXES = ("target_", "diff_")
ADR_TAG = re.compile(r"^adr-(\d{4})$")
ELEMENT_FIELDS = ("kind", "title", "technology", "description", "shape")
# Fields a Changed element may declare: exactly those a target view projects
# (text through the node, shape through a view style). A kind cannot be shown
# in a view nor changed by extend, so a kind change is not a Changed mark.
CHANGEABLE_ELEMENT_FIELDS = ("title", "technology", "description", "shape")


# Identifiers shared by the classification, the checks and the text alternative.
def relation_ident(source: str, target: str, kind: str) -> str:
    return f"`{source}` → `{target}` ({kind})"


def adr_label(tag: str) -> str:
    return "ADR-" + ADR_TAG.match(tag).group(1)


def text_of(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        return value.get("txt") if "txt" in value else value.get("md")
    return str(value)


def endpoint(value) -> str:
    return value["model"] if isinstance(value, dict) else value


def is_published(view_id: str) -> bool:
    return view_id.startswith(PUBLISHED_PREFIXES)


def view_mode(view_id: str) -> str | None:
    if view_id.startswith("target_"):
        return "target"
    if view_id.startswith("diff_"):
        return "diff"
    return None


def load_words(theme: dict | None = None) -> dict:
    theme = theme or json.loads(THEME_MAP.read_text())
    return theme["diff"]


def fmt(template: str, **values) -> str:
    return template.format(**values)


def node_value(node: dict, field: str):
    """What a view node shows for a changeable field."""
    if field == "shape":
        return node.get("shape")
    return text_of(node.get(field))


def element_value(element: dict, field: str):
    if field == "shape":
        return (element.get("style") or {}).get("shape") or element.get("shape")
    if field in ("description", "technology"):
        return text_of(element.get(field))
    return element.get(field)


def marks(item: dict) -> tuple[list[str], list[str]]:
    tags = item.get("tags") or []
    return [t for t in tags if t in STATUSES], [t for t in tags if t.startswith("adr-")]


class Model:
    """Model-level view of one LikeC4 JSON export."""

    def __init__(self, data: dict):
        self.data = data
        self.elements = data.get("elements") or {}
        self.relations = data.get("relations") or {}
        self.views = data.get("views") or {}

    def relation_key(self, rel: dict) -> tuple[str, str, str, str]:
        return (endpoint(rel["source"]), endpoint(rel["target"]), rel.get("kind") or "", rel.get("title") or "")

    def relation_by_key(self) -> dict:
        return {self.relation_key(rel): rel for rel in self.relations.values()}


def item_status(item: dict, ident: str, problems: list[str]) -> tuple[str | None, str | None]:
    statuses, adrs = marks(item)
    if len(statuses) > 1:
        problems.append(f"{ident} has more than one status tag: {statuses}")
    if statuses and len(adrs) != 1:
        problems.append(f"{ident} is {statuses[0]} but has {len(adrs)} ADR tags; exactly one is required")
    if adrs and not statuses:
        problems.append(f"{ident} has ADR tag {adrs} but no status tag")
    for tag in adrs:
        if not ADR_TAG.match(tag):
            problems.append(f"{ident} has malformed ADR tag {tag!r}; use adr-nnnn")
    status = statuses[0] if statuses else None
    adr = adr_label(adrs[0]) if len(adrs) == 1 and ADR_TAG.match(adrs[0]) else None
    return status, adr


def normalized(value) -> str:
    return " ".join(str(value or "").split())


def change_text_problem(change: str) -> str | None:
    """A change text states `was → becomes`: one U+2192 with words on both sides."""
    parts = change.split("→")
    if len(parts) != 2:
        return "must contain exactly one → (U+2192) between the was and becomes parts"
    before, after = (normalized(part) for part in parts)
    if not re.search(r"\w", before) or not re.search(r"\w", after):
        return "needs a non-empty was part and becomes part on both sides of →"
    if before == after:
        return "states the same text on both sides of →"
    return None


def changed_metadata(item: dict, ident: str, current_value, problems: list[str]) -> str | None:
    meta = item.get("metadata") or {}
    missing = [key for key in ("field", "was", "becomes", "change") if not normalized(meta.get(key))]
    if missing:
        problems.append(f"{ident} is changed but lacks metadata {', '.join(missing)}")
        return None
    if meta["was"] != current_value:
        problems.append(f"{ident} metadata was {meta['was']!r} differs from the current {meta['field']} {current_value!r}")
    if normalized(meta["becomes"]) == normalized(meta["was"]):
        problems.append(f"{ident} is changed but becomes does not differ from was")
    if normalized(meta["becomes"]) == normalized(current_value):
        problems.append(f"{ident} is changed but becomes equals the current {meta['field']}")
    problem = change_text_problem(meta["change"])
    if problem:
        problems.append(f"{ident} change text {meta['change']!r} {problem}")
    return meta["change"]


def classify(current: dict, target: dict) -> tuple[list[dict], list[str]]:
    """Structural classification plus model-level consistency problems."""
    cur, tgt = Model(current), Model(target)
    items: list[dict] = []
    problems: list[str] = []

    for eid in sorted(set(cur.elements) - set(tgt.elements)):
        problems.append(f"element {eid} exists in current but not in target; mark it removed instead of deleting it")
    for eid, element in sorted(tgt.elements.items()):
        status, adr = item_status(element, eid, problems)
        before = cur.elements.get(eid)
        entry = {"id": eid, "type": "element", "kind": element.get("kind"),
                 "title": element.get("title"), "status": status, "adr": adr}
        if before is None:
            if status != "new":
                problems.append(f"element {eid} is not in current but is tagged {status or 'with no status'}; tag it new")
            entry["change"] = "absent → present"
        else:
            for field in ELEMENT_FIELDS:
                if element_value(before, field) != element_value(element, field):
                    problems.append(
                        f"element {eid} {field} differs from current at model level; the vendored model "
                        "must not be edited, and extend cannot change it")
            if status == "new":
                problems.append(f"element {eid} is tagged new but exists in current")
            elif status == "changed":
                field = (element.get("metadata") or {}).get("field")
                if field not in CHANGEABLE_ELEMENT_FIELDS:
                    problems.append(
                        f"element {eid} changed field {field!r} is not one of {CHANGEABLE_ELEMENT_FIELDS}; "
                        "a target view cannot show any other field")
                    entry["change"] = None
                else:
                    entry["change"] = changed_metadata(element, f"element {eid}", element_value(before, field), problems)
            elif status == "removed":
                entry["change"] = "present → absent"
        if status:
            items.append(entry)

    current_keys = cur.relation_by_key()
    target_keys = tgt.relation_by_key()
    for key in sorted(set(current_keys) - set(target_keys)):
        problems.append(f"relation {relation_ident(*key[:3])} '{key[3]}' exists in current but not in target")
    for key, rel in sorted(target_keys.items()):
        ident = relation_ident(*key[:3])
        status, adr = item_status(rel, ident, problems)
        entry = {"id": ident, "type": "relation", "kind": key[2], "title": key[3],
                 "relationId": rel["id"], "status": status, "adr": adr}
        if key not in current_keys:
            if status != "new":
                problems.append(f"relation {ident} '{key[3]}' is not in current but is tagged {status or 'with no status'}; tag it new")
            entry["change"] = "absent → present"
        elif status == "new":
            problems.append(f"relation {ident} is tagged new but exists in current")
        elif status == "changed":
            meta = rel.get("metadata") or {}
            if meta.get("field") != "title":
                problems.append(f"relation {ident} changed field must be 'title', got {meta.get('field')!r}")
            entry["change"] = changed_metadata(rel, f"relation {ident}", key[3], problems)
        elif status == "removed":
            entry["change"] = "present → absent"
        if status:
            items.append(entry)
    return items, problems


def edge_status(edge: dict, model: Model) -> tuple[str | None, list[str], str | None]:
    """Edge status rule. Returns (status, shown relation ids, problem).

    1. A direct relation (same endpoints as the edge) decides the status.
    2. Otherwise all rolled-up relations must share one status.
    3. A pure roll-up with mixed statuses is a problem.
    """
    rel_ids = edge.get("relations") or []
    rels = [(rid, model.relations[rid]) for rid in rel_ids if rid in model.relations]
    direct = [(rid, r) for rid, r in rels
              if endpoint(r["source"]) == edge["source"] and endpoint(r["target"]) == edge["target"]]
    chosen = direct or rels
    statuses = {(marks(r)[0] or [None])[0] for _, r in chosen}
    if len(statuses) > 1:
        names = ", ".join(sorted(str(s) for s in statuses))
        rule = "direct relations" if direct else "rolled-up relations"
        return None, [rid for rid, _ in chosen], (
            f"edge {edge['source']} -> {edge['target']} mixes statuses ({names}) across its {rule}; "
            "exclude the lower-level relation from this view")
    return statuses.pop() if statuses else None, [rid for rid, _ in chosen], None


def relation_status(rel: dict) -> tuple[str | None, str | None]:
    statuses, adrs = marks(rel)
    status = statuses[0] if statuses else None
    adr = adr_label(adrs[0]) if adrs and ADR_TAG.match(adrs[0]) else None
    return status, adr


def expected_edge_label(mode: str, status: str | None, rel: dict, words: dict) -> str | None:
    """Exact label for a marked edge; None means the unmarked rules apply."""
    _, adr = relation_status(rel)
    meta = rel.get("metadata") or {}
    title = rel.get("title") or ""
    w, f = words["words"], words["formats"]
    if mode == "target":
        if status == "new":
            return fmt(f["targetLabel"], word=w["proposed"], text=title)
        if status == "changed":
            return meta.get("becomes")
        return None
    if status == "new":
        return fmt(f["diffLabel"], word=w["new"], adr=adr, text=title)
    if status == "removed":
        return fmt(f["diffLabel"], word=w["removed"], adr=adr, text=title)
    if status == "changed":
        return fmt(f["diffLabel"], word=w["changed"], adr=adr, text=meta.get("change"))
    return None


def label_prefixes(words: dict) -> tuple[str, ...]:
    w = words["words"]
    return (f"{w['proposed']}:", f"{w['new']} ·", f"{w['removed']} ·", f"{w['changed']} ·")


def inherited_overrides(current: dict) -> dict[tuple[str, str], set[str]]:
    """Edge labels that the current model's own views already set with `with`."""
    allowed: dict[tuple[str, str], set[str]] = {}
    model = Model(current)
    for view in model.views.values():
        for edge in view.get("edges") or []:
            label = edge.get("label")
            titles = {model.relations[r].get("title") for r in edge.get("relations") or [] if r in model.relations}
            if label and label not in titles:
                allowed.setdefault((edge["source"], edge["target"]), set()).add(label)
    return allowed


def shown_relations(view: dict, model: Model) -> tuple[dict[str, str | None], list[str]]:
    shown: dict[str, str | None] = {}
    problems = []
    for edge in view.get("edges") or []:
        status, rel_ids, problem = edge_status(edge, model)
        if problem:
            problems.append(f"{view['id']}: {problem}")
        for rid in rel_ids:
            shown[rid] = status
    return shown, problems


def check_views(current: dict, target: dict, words: dict) -> list[str]:
    tgt = Model(target)
    problems: list[str] = []
    allowed = inherited_overrides(current)
    prefixes = label_prefixes(words)
    published = [v for vid, v in sorted(tgt.views.items()) if is_published(vid)]
    if not any(v["id"].startswith("target_") for v in published):
        problems.append("no target_* view is published")
    if not any(v["id"].startswith("diff_") for v in published):
        problems.append("no diff_* view is published")
    for view in published:
        vid, mode = view["id"], view_mode(view["id"])
        for node in view.get("nodes") or []:
            element = tgt.elements.get(node.get("modelRef") or node["id"])
            if element is None:
                continue
            statuses, _ = marks(element)
            status = statuses[0] if statuses else None
            meta = element.get("metadata") or {}
            if mode == "target" and status == "removed":
                problems.append(f"{vid}: removed element {element['id']} must not appear in a target view")
            if mode == "target" and status == "changed" and meta.get("field") in CHANGEABLE_ELEMENT_FIELDS:
                # A target view projects the target state: the changed field shows becomes.
                shown = node_value(node, meta["field"])
                if shown != meta.get("becomes"):
                    problems.append(
                        f"{vid}: changed element {element['id']} shows {meta['field']} {shown!r}; "
                        f"a target view must show its becomes value {meta.get('becomes')!r}")
            for field in ("title", "technology", "description"):
                shown = text_of(node.get(field))
                model_value = element_value(element, field)
                if mode == "target" and status == "changed" and field == meta.get("field"):
                    continue
                if shown == model_value or (shown is None and not model_value):
                    if mode == "diff" and status == "changed" and field == "description":
                        problems.append(f"{vid}: changed element {element['id']} lacks its change line in the description")
                    continue
                if status == "changed" and field == "description" and mode == "diff" and shown == meta.get("change"):
                    continue
                problems.append(
                    f"{vid}: node {element['id']} {field} {shown!r} differs from the model and is not a "
                    "declared becomes or change value")
        for edge in view.get("edges") or []:
            status, rel_ids, problem = edge_status(edge, tgt)
            if problem:
                problems.append(f"{vid}: {problem}")
                continue
            label = edge.get("label") or ""
            rels = [tgt.relations[r] for r in rel_ids if r in tgt.relations]
            if mode == "target" and status == "removed":
                problems.append(f"{vid}: removed relation {edge['source']} -> {edge['target']} must not appear in a target view")
                continue
            if status and len(rels) == 1:
                expected = expected_edge_label(mode, status, rels[0], words)
                if label != expected:
                    problems.append(f"{vid}: edge {edge['source']} -> {edge['target']} label {label!r}, expected {expected!r}")
                continue
            if status:
                expected = {expected_edge_label(mode, status, r, words) for r in rels}
                if label not in expected:
                    problems.append(f"{vid}: edge {edge['source']} -> {edge['target']} label {label!r}, expected one of {sorted(expected)}")
                continue
            if label.startswith(prefixes):
                problems.append(f"{vid}: unmarked edge {edge['source']} -> {edge['target']} has a status prefix: {label!r}")
                continue
            titles = {r.get("title") for r in rels}
            if label in titles or label in allowed.get((edge["source"], edge["target"]), set()):
                continue
            problems.append(
                f"{vid}: unmarked edge {edge['source']} -> {edge['target']} label {label!r} is neither a relation "
                "title nor an override inherited from a current view")
    return problems


COLOR_PROPERTY = re.compile(r"\bcolor\s+([A-Za-z0-9_#-]+)")
HEX_LITERAL = re.compile(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b|\b(?:rgb|hsl)a?\(")


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def check_colours(sources: dict[str, str]) -> list[str]:
    """No ad-hoc colours (Cdo Part 5.7 item 5): only the theme's boundary."""
    problems = []
    for name, text in sources.items():
        body = strip_comments(text)
        for match in COLOR_PROPERTY.finditer(body):
            if match.group(1) != "boundary":
                problems.append(f"{name}: colour {match.group(1)!r}; proposal files may only use the theme's boundary colour")
        for match in HEX_LITERAL.finditer(body):
            problems.append(f"{name}: colour literal {match.group(0)!r}")
    return problems


def check_adr_files(items: list[dict], adr_dir: Path) -> list[str]:
    problems = []
    for item in items:
        if not item.get("adr"):
            continue
        number = item["adr"].split("-")[1]
        files = sorted(adr_dir.glob(f"adr-{number}-*.md"))
        if len(files) != 1:
            problems.append(f"{item['id']}: {item['adr']} needs exactly one file adr/adr-{number}-*.md, found {len(files)}")
        else:
            item["adrFile"] = f"adr/{files[0].name}"
    return problems


def attach_views(items: list[dict], target: dict) -> list[str]:
    model = Model(target)
    problems = []
    by_relation = {item["relationId"]: item for item in items if item["type"] == "relation"}
    by_element = {item["id"]: item for item in items if item["type"] == "element"}
    for item in items:
        item["views"] = []
    for vid, view in sorted(model.views.items()):
        if not is_published(vid):
            continue
        for node in view.get("nodes") or []:
            item = by_element.get(node.get("modelRef") or node["id"])
            if item and vid not in item["views"]:
                item["views"].append(vid)
        shown, view_problems = shown_relations(view, model)
        problems += view_problems
        for rid in shown:
            item = by_relation.get(rid)
            if item and vid not in item["views"]:
                item["views"].append(vid)
    for item in items:
        if not item["views"]:
            problems.append(f"{item['id']} is marked {item['status']} but no published view shows it")
            continue
        modes = {view_mode(vid) for vid in item["views"]}
        if "diff" not in modes:
            problems.append(f"{item['id']} is marked {item['status']} but no diff_* view shows it")
        if item["status"] in ("new", "changed") and "target" not in modes:
            problems.append(f"{item['id']} is marked {item['status']} but no target_* view shows its target state")
    return problems


ORDER = {status: index for index, status in enumerate(STATUSES)}


def classification_document(items: list[dict], baseline: dict) -> dict:
    rows = []
    for item in sorted(items, key=lambda i: (ORDER[i["status"]], i["id"])):
        rows.append({key: item.get(key) for key in
                     ("id", "type", "kind", "status", "adr", "adrFile", "title", "change", "views")})
    return {
        "generatedBy": "tools/target-diff.py classify",
        "baseline": {key: baseline[key] for key in ("repository", "pullRequest", "commit", "path")},
        "items": rows,
    }


# LikeC4 runs. Everything above is pure and tested with fixtures.

def run(command: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True)


def current_project(proposal: Path, workdir: Path) -> Path:
    """Temporary project: the vendored current model and the theme specification only."""
    baseline = json.loads((proposal / "baseline.json").read_text())
    project = workdir / "current"
    project.mkdir()
    (project / "likec4.config.json").write_text(json.dumps({
        "name": "vendored-current", "extends": str(THEME_CONFIG)}))
    (project / "model.c4").symlink_to(proposal / baseline["vendoredPath"])
    (project / "specification.c4").symlink_to(ROOT / "themes/demerzel/specification.c4")
    return project


def export_json(project: Path, output: Path) -> dict:
    result = run([str(LIKEC4), "export", "json", str(project), "--pretty", "--skip-layout", "-o", str(output)])
    if result.returncode != 0:
        raise RuntimeError(f"likec4 export json {project} failed:\n{result.stdout}{result.stderr}")
    data = json.loads(output.read_text())
    return data[0] if isinstance(data, list) else data


def validate(project: Path) -> str | None:
    result = run([str(LIKEC4), "validate", str(project)])
    if result.returncode != 0:
        return f"likec4 validate {project} exited {result.returncode}:\n{(result.stdout + result.stderr)[-800:]}"
    return None


def load_models(proposal: Path) -> tuple[dict, dict]:
    with tempfile.TemporaryDirectory(prefix="target-diff-") as tmp:
        workdir = Path(tmp)
        current = export_json(current_project(proposal, workdir), workdir / "current.json")
        target = export_json(proposal, workdir / "target.json")
    return current, target


def build(proposal: Path) -> tuple[dict, list[str], dict, dict]:
    current, target = load_models(proposal)
    items, problems = classify(current, target)
    problems += check_adr_files(items, proposal / "adr")
    problems += attach_views(items, target)
    baseline = json.loads((proposal / "baseline.json").read_text())
    return classification_document(items, baseline), problems, current, target


def shown_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def check_all(proposal: Path) -> list[str]:
    document, problems, current, target = build(proposal)
    problems += check_views(current, target, load_words())
    sources = {shown_path(p): p.read_text()
               for p in sorted(proposal.rglob("*.c4"))
               if not p.is_symlink() and "current" not in p.relative_to(proposal).parts}
    problems += check_colours(sources)
    committed = proposal / "generated/diff-classification.json"
    if not committed.is_file():
        problems.append(f"missing {shown_path(committed)}; run classify")
    elif json.loads(committed.read_text()) != document:
        problems.append(f"{shown_path(committed)} differs from a fresh classification; run classify")
    return problems


def validate_current(proposal: Path) -> list[str]:
    problems = []
    with tempfile.TemporaryDirectory(prefix="target-diff-") as tmp:
        problem = validate(current_project(proposal, Path(tmp)))
        if problem:
            problems.append(f"vendored current model: {problem}")
    root = os.environ.get("DEMERZEL_ROOT")
    if root:
        problem = validate(Path(root) / "docs/architecture")
        if problem:
            problems.append(f"DEMERZEL_ROOT current model: {problem}")
    return problems


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("validate-current", "classify", "check") or len(argv) > 2:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    proposal = Path(argv[1]).resolve() if len(argv) == 2 else DEFAULT_PROPOSAL
    try:
        if argv[0] == "validate-current":
            problems = validate_current(proposal)
            done = "current model valid (vendored" + (", DEMERZEL_ROOT)" if os.environ.get("DEMERZEL_ROOT") else ")")
        elif argv[0] == "classify":
            document, problems, _, _ = build(proposal)
            if not problems:
                output = proposal / "generated/diff-classification.json"
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
            done = f"classified {len(document['items'])} items"
        else:
            problems = check_all(proposal)
            done = "proposal consistent"
    except (OSError, RuntimeError, KeyError, ValueError) as exc:
        print(f"target-diff: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"FAIL: {problem}")
    if problems:
        print(f"{len(problems)} problem(s)")
        return 1
    print(f"OK: {done}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
