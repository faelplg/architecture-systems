#!/usr/bin/env python3
"""Measure the generated LikeC4 Demerzel theme against WCAG 2.2 contrast.

Reads the theme-map.json emitted by
tools/generate-theme.mjs
(token names already resolved to hex). Does not invent colors.

Contrast method matches cdo-audit/scripts/contrast.py and
demerzel-design-system/test/states.test.mjs (WCAG 2.2 relative luminance).

Protanopia and deuteranopia: Viénot, Brettel and Mollon 1999 as adapted to
sRGB by DaltonLens - the exact 3x3 linear-RGB matrices in states.test.mjs
and in failed-protan.py. Simulated contrast is computed on clamped
linear-RGB (no sRGB round-trip).

Thresholds:
  graphics / UI (SC 1.4.11): 3:1  - element fill vs canvas, stroke vs fill,
                                    relationship line vs canvas, legend
                                    swatch vs legend panel; all three
                                    simulations (normal, protanopia,
                                    deuteranopia) must pass.
  text (SC 1.4.3): 4.5:1        - title and description vs element fill,
                                    relationship label vs label background,
                                    legend text vs legend panel; all three
                                    simulations must pass.

Usage:
  python3 tools/likec4-theme-contrast.py
  python3 tools/likec4-theme-contrast.py path/to/theme-map.json

Exits 0 only when every row PASSes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

DEFAULT_MAP = Path(__file__).resolve().parents[1] / "themes/demerzel/theme-map.json"

VIENOT = {
    "protanopia": [
        [0.11238, 0.88762, 0.0],
        [0.11238, 0.88762, 0.0],
        [0.00401, -0.00401, 1.0],
    ],
    "deuteranopia": [
        [0.29275, 0.70725, 0.0],
        [0.29275, 0.70725, 0.0],
        [-0.02234, 0.02234, 1.0],
    ],
}


def hex_to_srgb(h: str) -> list[float]:
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]


def to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum_hex(h: str) -> float:
    r, g, b = [to_linear(c) for c in hex_to_srgb(h)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def lum_linear(lin: list[float]) -> float:
    r, g, b = lin
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(la: float, lb: float) -> float:
    hi, lo = (la, lb) if la > lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def contrast_hex(a: str, b: str) -> float:
    return contrast_ratio(lum_hex(a), lum_hex(b))


def mul(matrix: list[list[float]], vec: list[float]) -> list[float]:
    return [
        max(0.0, min(1.0, row[0] * vec[0] + row[1] * vec[1] + row[2] * vec[2]))
        for row in matrix
    ]


def simulate(name: str, hex_color: str) -> list[float]:
    lin = [to_linear(c) for c in hex_to_srgb(hex_color)]
    if name == "normal":
        return lin
    return mul(VIENOT[name], lin)


def contrast_sim(fg: str, bg: str, sim: str) -> float:
    return contrast_ratio(
        lum_linear(simulate(sim, fg)), lum_linear(simulate(sim, bg))
    )


def token_hex(obj: dict) -> tuple[str, str]:
    return obj["token"], obj["hex"]


def check(rows: list, label: str, fg_tok: str, fg: str, bg_tok: str, bg: str, kind: str) -> None:
    need = 4.5 if kind == "text" else 3.0
    ratios = {
        "normal": contrast_hex(fg, bg),
        "protanopia": contrast_sim(fg, bg, "protanopia"),
        "deuteranopia": contrast_sim(fg, bg, "deuteranopia"),
    }
    minimum = min(ratios.values())
    status = "PASS" if minimum >= need else "FAIL"
    rows.append(
        {
            "status": status,
            "label": label,
            "fg_token": fg_tok,
            "fg": fg,
            "bg_token": bg_tok,
            "bg": bg,
            "kind": kind,
            "need": need,
            **ratios,
            "min": minimum,
        }
    )


def measure(theme: dict) -> list[dict]:
    rows: list[dict] = []
    canvas_tok, canvas = token_hex(theme["canvas"])
    panel_tok, panel = token_hex(theme["legendPanel"])
    legend_text_tok, legend_text = token_hex(theme["legendText"])
    legend_muted_tok, legend_muted = token_hex(theme["legendMuted"])

    for name, el in theme["elements"].items():
        ft, fh = token_hex(el["fill"])
        st, sh = token_hex(el["stroke"])
        ht, hh = token_hex(el["hiContrast"])
        lt, lh = token_hex(el["loContrast"])
        check(rows, f"element {name} fill vs canvas", ft, fh, canvas_tok, canvas, "graphic")
        check(rows, f"element {name} title vs fill", ht, hh, ft, fh, "text")
        check(rows, f"element {name} description vs fill", lt, lh, ft, fh, "text")
        check(rows, f"element {name} stroke vs fill", st, sh, ft, fh, "graphic")
        check(rows, f"element {name} swatch vs legend panel", ft, fh, panel_tok, panel, "graphic")

    for name, rel in theme["relationships"].items():
        lt, lh = token_hex(rel["line"])
        labt, labh = token_hex(rel["label"])
        bgt, bgh = token_hex(rel["labelBg"])
        check(rows, f"relationship {name} line vs canvas", lt, lh, canvas_tok, canvas, "graphic")
        check(rows, f"relationship {name} label vs labelBg", labt, labh, bgt, bgh, "text")

    check(rows, "legend title vs legend panel", legend_text_tok, legend_text, panel_tok, panel, "text")
    check(rows, "legend muted vs legend panel", legend_muted_tok, legend_muted, panel_tok, panel, "text")

    # Group boundary stroke (dashed system/container frame) vs canvas.
    if "group" in theme and "stroke" in theme["group"]:
        gt, gh = token_hex(theme["group"]["stroke"])
        check(rows, "group boundary stroke vs canvas", gt, gh, canvas_tok, canvas, "graphic")

    # Proposal and diff marks (Cdo Part 5), when the map carries them.
    diff = theme.get("diff")
    if diff:
        ot, oh = token_hex(diff["removedOutline"])
        bft, bfh = token_hex(diff["badgeFill"])
        btt, bth = token_hex(diff["badgeText"])
        bbt, bbh = token_hex(diff["badgeBorder"])
        check(rows, "diff removed outline vs canvas", ot, oh, canvas_tok, canvas, "graphic")
        check(rows, "diff badge text vs badge fill", btt, bth, bft, bfh, "text")
        check(rows, "diff badge border vs canvas", bbt, bbh, canvas_tok, canvas, "graphic")
        for name, el in theme["elements"].items():
            ft, fh = token_hex(el["fill"])
            st, sh = token_hex(el["stroke"])
            # The inner ring is drawn in the kind's stroke, inside the fill.
            check(rows, f"diff ring {name} vs fill", st, sh, ft, fh, "graphic")
            # The badge straddles the element edge: its fill must separate from the kind fill.
            check(rows, f"diff badge fill vs {name} fill", bft, bfh, ft, fh, "graphic")

    return rows


def print_table(rows: list[dict]) -> None:
    print(
        f"{'status':5}  {'pair':48}  {'fg':20} {'bg':20}  "
        f"{'normal':6} {'protan':6} {'deutan':6}  {'min':5}  need  kind"
    )
    for r in rows:
        print(
            f"{r['status']:5}  {r['label'][:48]:48}  "
            f"{r['fg_token']:20} {r['bg_token']:20}  "
            f"{r['normal']:6.2f} {r['protanopia']:6.2f} {r['deuteranopia']:6.2f}  "
            f"{r['min']:5.2f}  {r['need']:<4} {r['kind']}"
        )
    failed = [r for r in rows if r["status"] == "FAIL"]
    print()
    print(f"Rows: {len(rows)}  PASS: {len(rows) - len(failed)}  FAIL: {len(failed)}")
    if failed:
        print("Failed:")
        for r in failed:
            print(f"  - {r['label']} min={r['min']:.2f}:1 need {r['need']}:1")


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MAP
    theme = json.loads(path.read_text())
    print(f"# LikeC4 Demerzel theme contrast")
    print(f"# map: {path}")
    print(f"# pending crimson applied: {theme.get('meta', {}).get('pendingCrimsonApplied')}")
    print(f"# canvas: {theme['canvas']['token']} {theme['canvas']['hex']}")
    print()
    rows = measure(theme)
    print_table(rows)
    return 0 if all(r["status"] == "PASS" for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
