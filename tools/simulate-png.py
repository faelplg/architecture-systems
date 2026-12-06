#!/usr/bin/env python3
"""Write grayscale, protanopia and deuteranopia review copies of a PNG.

Review aids for Cdo, not gates. Uses the Vienot, Brettel and Mollon 1999
matrices of tools/likec4-theme-contrast.py (simulated on linear RGB, then
re-encoded to sRGB) and the standard-library PNG codec of
tools/flatten-png-background.py. Grayscale keeps WCAG relative luminance.

Usage:
  python3 tools/simulate-png.py input.png [gray|protanopia|deuteranopia ...]

Writes input-gray.png, input-protan.png and input-deutan.png next to the
input (all three when no mode is given). The input must be opaque.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CONTRAST = load("contrast", "likec4-theme-contrast.py")
PNG = load("png", "flatten-png-background.py")
SUFFIX = {"gray": "gray", "protanopia": "protan", "deuteranopia": "deutan"}
LINEAR = [CONTRAST.to_linear(value / 255) for value in range(256)]


def encode(linear: float) -> int:
    linear = min(1.0, max(0.0, linear))
    srgb = linear * 12.92 if linear <= 0.0031308 else 1.055 * linear ** (1 / 2.4) - 0.055
    return round(srgb * 255)


def converter(mode: str):
    if mode == "gray":
        def convert(r: int, g: int, b: int) -> tuple[int, int, int]:
            value = encode(CONTRAST.lum_linear([LINEAR[r], LINEAR[g], LINEAR[b]]))
            return value, value, value
        return convert
    matrix = CONTRAST.VIENOT[mode]

    def convert(r: int, g: int, b: int) -> tuple[int, int, int]:
        lin = CONTRAST.mul(matrix, [LINEAR[r], LINEAR[g], LINEAR[b]])
        return encode(lin[0]), encode(lin[1]), encode(lin[2])
    return convert


def simulate(source: Path, mode: str) -> Path:
    width, height, pixels = PNG.read_png(source)
    if any(alpha != 255 for alpha in pixels[3::4]):
        raise ValueError(f"{source} is not opaque; flatten it first")
    convert = converter(mode)
    cache: dict[bytes, bytes] = {}
    out = bytearray(len(pixels))
    view = memoryview(pixels)
    for offset in range(0, len(pixels), 4):
        key = bytes(view[offset:offset + 3])
        mapped = cache.get(key)
        if mapped is None:
            mapped = bytes((*convert(*key), 255))
            cache[key] = mapped
        out[offset:offset + 4] = mapped
    destination = source.with_name(f"{source.stem}-{SUFFIX[mode]}.png")
    PNG.write_png(destination, width, height, bytes(out))
    return destination


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip().split("\n\n")[2], file=sys.stderr)
        return 2
    source = Path(argv[0])
    modes = argv[1:] or list(SUFFIX)
    unknown = [mode for mode in modes if mode not in SUFFIX]
    if unknown:
        print(f"Unknown mode(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    for mode in modes:
        print(simulate(source, mode))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
