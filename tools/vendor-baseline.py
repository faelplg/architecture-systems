#!/usr/bin/env python3
"""Vendor a product's current-state LikeC4 model at a pinned commit.

The proposal reuses the current model's ids without hand copies: this tool
writes a byte-identical copy of the pinned file, and the proposal adds its
changes in a separate `extend` delta.

Usage:
  python3 tools/vendor-baseline.py --check [proposal-dir]
  python3 tools/vendor-baseline.py --write [proposal-dir]

The proposal directory (default proposals/demerzel-target) holds
baseline.json: repository, pullRequest, commit, path, sha256, vendoredPath.

--check   Offline: the vendored file's sha256 equals baseline.json. When
          DEMERZEL_ROOT is set, the file must also equal `git show
          <commit>:<path>` in that checkout.
--write   Needs DEMERZEL_ROOT. Writes the pinned file and records its
          sha256 in baseline.json. To re-pin, change `commit` first.

Exits 0 on success, 1 on a mismatch, 2 on usage or environment errors.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROPOSAL = ROOT / "proposals/demerzel-target"
FIELDS = ("repository", "pullRequest", "commit", "path", "sha256", "vendoredPath")


def load_baseline(proposal: Path) -> dict:
    baseline = json.loads((proposal / "baseline.json").read_text())
    missing = [field for field in FIELDS if field not in baseline]
    if missing:
        raise ValueError(f"baseline.json lacks {', '.join(missing)}")
    if len(baseline["commit"]) != 40:
        raise ValueError("baseline.json commit must be a full 40-character SHA")
    return baseline


def pinned_bytes(root: Path, baseline: dict) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{baseline['commit']}:{baseline['path']}"],
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git show {baseline['commit'][:7]}:{baseline['path']} failed in {root}: "
            + result.stderr.decode(errors="replace").strip())
    return result.stdout


def shown(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(proposal: Path, demerzel_root: str | None) -> list[str]:
    baseline = load_baseline(proposal)
    vendored = proposal / baseline["vendoredPath"]
    if not vendored.is_file():
        return [f"missing vendored model {shown(vendored)}"]
    data = vendored.read_bytes()
    problems = []
    if sha256(data) != baseline["sha256"]:
        problems.append(
            f"{shown(vendored)} sha256 {sha256(data)} differs from baseline.json "
            f"{baseline['sha256']}; the vendored copy must stay byte-identical")
    if demerzel_root:
        if pinned_bytes(Path(demerzel_root), baseline) != data:
            problems.append(
                f"{shown(vendored)} differs from {baseline['path']} at "
                f"{baseline['commit'][:7]} in DEMERZEL_ROOT")
    return problems


def write(proposal: Path, demerzel_root: str) -> Path:
    baseline = load_baseline(proposal)
    data = pinned_bytes(Path(demerzel_root), baseline)
    vendored = proposal / baseline["vendoredPath"]
    vendored.parent.mkdir(parents=True, exist_ok=True)
    vendored.write_bytes(data)
    baseline["sha256"] = sha256(data)
    (proposal / "baseline.json").write_text(json.dumps(baseline, indent=2) + "\n")
    return vendored


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("--check", "--write") or len(argv) > 2:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    proposal = Path(argv[1]).resolve() if len(argv) == 2 else DEFAULT_PROPOSAL
    demerzel_root = os.environ.get("DEMERZEL_ROOT") or None
    try:
        if argv[0] == "--write":
            if not demerzel_root:
                print("--write needs DEMERZEL_ROOT", file=sys.stderr)
                return 2
            path = write(proposal, demerzel_root)
            print(f"Wrote {shown(path)}")
            return 0
        problems = check(proposal, demerzel_root)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"vendor-baseline: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"FAIL: {problem}")
    if problems:
        return 1
    source = "sha256 and DEMERZEL_ROOT" if demerzel_root else "sha256 (offline)"
    print(f"Baseline OK by {source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
