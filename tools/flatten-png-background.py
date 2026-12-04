#!/usr/bin/env python3
"""Flatten LikeC4's 8-bit RGB/RGBA PNGs and append a separate key strip.

Uses Python's standard library only. Interlaced/other-depth PNGs fail explicitly.
The final image is decoded again to verify that every output pixel is opaque.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import zlib

SIGNATURE = b'\x89PNG\r\n\x1a\n'
DEFAULT_THEME = Path(__file__).resolve().parents[1] / 'themes/demerzel/theme-map.json'


def read_png(path):
    data = Path(path).read_bytes()
    if not data.startswith(SIGNATURE):
        raise ValueError(f'Not a PNG: {path}')
    offset, compressed, header = 8, bytearray(), None
    while offset < len(data):
        length, = struct.unpack_from('>I', data, offset)
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + length]
        crc, = struct.unpack_from('>I', data, offset + 8 + length)
        if zlib.crc32(kind + payload) != crc:
            raise ValueError(f'Invalid PNG checksum: {path}')
        offset += length + 12
        if kind == b'IHDR':
            header = struct.unpack('>IIBBBBB', payload)
        elif kind == b'IDAT':
            compressed.extend(payload)
        elif kind == b'tRNS':
            raise ValueError('PNG tRNS transparency is unsupported; use RGBA')
        elif kind == b'IEND':
            break
    else:
        raise ValueError('Missing PNG IEND')
    if header is None:
        raise ValueError('Missing PNG IHDR')
    width, height, depth, color, compression, filtering, interlace = header
    if depth != 8 or color not in (2, 6) or compression or filtering or interlace:
        raise ValueError('Expected a non-interlaced 8-bit RGB/RGBA PNG')
    channels = 4 if color == 6 else 3
    stride = width * channels
    raw = zlib.decompress(compressed)
    if not width or not height or len(raw) != height * (stride + 1):
        raise ValueError('Invalid PNG dimensions or scanline length')
    pixels = bytearray()
    previous = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        filter_type = raw[start]
        row = bytearray(raw[start + 1:start + 1 + stride])
        if filter_type not in range(5):
            raise ValueError(f'Unsupported PNG filter: {filter_type}')
        if filter_type:
            for x in range(stride):
                left = row[x - channels] if x >= channels else 0
                up = previous[x]
                upper_left = previous[x - channels] if x >= channels else 0
                if filter_type == 1:
                    predictor = left
                elif filter_type == 2:
                    predictor = up
                elif filter_type == 3:
                    predictor = (left + up) // 2
                else:
                    estimate = left + up - upper_left
                    distances = (abs(estimate - left), abs(estimate - up), abs(estimate - upper_left))
                    predictor = (left, up, upper_left)[distances.index(min(distances))]
                row[x] = (row[x] + predictor) & 255
        if channels == 4:
            pixels.extend(row)
        else:
            for x in range(0, stride, 3):
                pixels.extend(row[x:x + 3])
                pixels.append(255)
        previous = row
    return width, height, pixels


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def write_png(path, width, height, pixels):
    if len(pixels) != width * height * 4:
        raise ValueError('RGBA pixel count does not match dimensions')
    stride = width * 4
    raw = b''.join(b'\0' + pixels[y * stride:(y + 1) * stride] for y in range(height))
    header = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    Path(path).write_bytes(SIGNATURE + chunk(b'IHDR', header) +
                           chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def canvas_rgb(theme_path):
    color = json.loads(Path(theme_path).read_text())['canvas']['hex']
    if len(color) != 7 or not color.startswith('#'):
        raise ValueError('Expected canvas.hex in six-digit hex format')
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def composite(pixels, background):
    result = bytearray(pixels)
    for offset in range(0, len(result), 4):
        alpha = result[offset + 3]
        if alpha != 255:
            for channel, ground in enumerate(background):
                result[offset + channel] = (result[offset + channel] * alpha +
                                            ground * (255 - alpha) + 127) // 255
            result[offset + 3] = 255
    return result


def check_opaque(path):
    width, height, pixels = read_png(path)
    if any(alpha != 255 for alpha in pixels[3::4]):
        raise ValueError(f'Non-opaque output pixel: {path}')
    return width, height


def flatten_png(source, output, theme_path=DEFAULT_THEME, strip=None):
    width, height, pixels = read_png(source)
    background = canvas_rgb(theme_path)
    pixels = composite(pixels, background)
    if strip is not None:
        strip_width, strip_height, strip_pixels = read_png(strip)
        if strip_width != width:
            raise ValueError('Key strip width must equal diagram width; refusing to crop')
        # Append rows. No key pixel can replace any pixel in the diagram.
        pixels.extend(composite(strip_pixels, background))
        height += strip_height
    write_png(output, width, height, pixels)
    return check_opaque(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--theme', type=Path, default=DEFAULT_THEME)
    parser.add_argument('--append', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        width, height = check_opaque(args.source)
    else:
        if args.output is None:
            parser.error('output is required unless --check is used')
        width, height = flatten_png(args.source, args.output, args.theme, args.append)
    print(f'{args.output or args.source}: {width}x{height}; every pixel opaque')


if __name__ == '__main__':
    main()
