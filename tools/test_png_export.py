"""Browser-free regression checks for the PNG review post-step."""
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('png_export', ROOT / 'tools/flatten-png-background.py')
PNG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PNG)


class PngExportTests(unittest.TestCase):
    def test_flatten_uses_canvas_and_preserves_opaque_pixels(self):
        # Ignore hidden RGB in transparent pixels; composite partial alpha exactly.
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp) / 'input.png', Path(tmp) / 'output.png'
            pixels = bytes((210, 70, 10, 0, 120, 160, 200, 128, 12, 34, 56, 255))
            PNG.write_png(source, 3, 1, pixels)
            PNG.flatten_png(source, output)
            width, height, result = PNG.read_png(output)
            self.assertEqual((width, height), (3, 1))
            canvas = PNG.canvas_rgb(PNG.DEFAULT_THEME)
            self.assertEqual(tuple(result[:4]), (*canvas, 255))
            expected = tuple((fg * 128 + bg * 127 + 127) // 255
                             for fg, bg in zip((120, 160, 200), canvas))
            self.assertEqual(tuple(result[4:8]), (*expected, 255))
            self.assertEqual(tuple(result[8:]), (12, 34, 56, 255))
            self.assertTrue(all(alpha == 255 for alpha in result[3::4]))
            self.assertEqual(PNG.check_opaque(output), (3, 1))
            with self.assertRaisesRegex(ValueError, 'Non-opaque'):
                PNG.check_opaque(source)

    def test_key_strip_is_appended_without_covering_diagram_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, strip, output = (Path(tmp) / name for name in ('input.png', 'key.png', 'out.png'))
            pixels = bytes((10, 20, 30, 255, 40, 50, 60, 255))
            PNG.write_png(source, 2, 1, pixels)
            PNG.write_png(strip, 2, 1, bytes((200, 0, 0, 255)) * 2)
            PNG.flatten_png(source, output, strip=strip)
            width, height, result = PNG.read_png(output)
            self.assertEqual((width, height), (2, 2))
            self.assertEqual(result[:len(pixels)], pixels)
            self.assertEqual(result[len(pixels):], bytes((200, 0, 0, 255)) * 2)
            PNG.write_png(strip, 1, 1, bytes((200, 0, 0, 255)))
            with self.assertRaisesRegex(ValueError, 'refusing to crop'):
                PNG.flatten_png(source, output, strip=strip)

    def test_png_scanline_filters_and_rgb_input(self):
        # Independent fixture encoder exercises all filters used by browser PNGs.
        for channels, color_type in ((3, 2), (4, 6)):
            rows = [bytes((10, 20, 30, 255, 50, 60, 70, 255) if channels == 4
                          else (10, 20, 30, 50, 60, 70)) for _ in range(5)]
            raw, previous = bytearray(), bytes(len(rows[0]))
            for filter_type, row in enumerate(rows):
                raw.append(filter_type)
                for x, value in enumerate(row):
                    left = row[x - channels] if x >= channels else 0
                    up = previous[x]
                    upper_left = previous[x - channels] if x >= channels else 0
                    if filter_type == 4:
                        estimate = left + up - upper_left
                        choices = (left, up, upper_left)
                        prediction = min(choices, key=lambda candidate: abs(estimate - candidate))
                    else:
                        prediction = (0, left, up, (left + up) // 2)[filter_type]
                    raw.append((value - prediction) & 255)
                previous = row
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'filtered.png'
                header = struct.pack('>IIBBBBB', 2, 5, 8, color_type, 0, 0, 0)
                path.write_bytes(PNG.SIGNATURE + PNG.chunk(b'IHDR', header) +
                                 PNG.chunk(b'IDAT', zlib.compress(raw)) + PNG.chunk(b'IEND', b''))
                width, height, result = PNG.read_png(path)
                self.assertEqual((width, height), (2, 5))
                self.assertEqual(result, bytes((10, 20, 30, 255, 50, 60, 70, 255)) * 5)

    def test_flatten_reads_the_selected_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output, theme = (Path(tmp) / name for name in ('input.png', 'out.png', 'theme.json'))
            theme.write_text(json.dumps({'canvas': {'hex': '#112233'}}))
            PNG.write_png(source, 1, 1, bytes((1, 2, 3, 0)))
            PNG.flatten_png(source, output, theme)
            self.assertEqual(PNG.read_png(output)[2], bytes((17, 34, 51, 255)))

    def test_boundary_labels_and_key_strip_per_view(self):
        script = (
            "import { boundaryLabels, keyHtml } from './tools/export-png.mjs';"
            "import { readFileSync } from 'node:fs';"
            "const theme = JSON.parse(readFileSync('./themes/demerzel/theme-map.json', 'utf8'));"
            "const views = JSON.parse(process.argv[1]);"
            "console.log(JSON.stringify(views.map(v => ({"
            "  labels: boundaryLabels(v, theme),"
            "  html: keyHtml(boundaryLabels(v, theme), theme)"
            "}))));"
        )
        views = [
            {'nodes': [{'id': 'sys', 'kind': 'system', 'color': 'boundary', 'children': ['a'],
                        'notation': 'System boundary (dashed group)'}]},
            {'nodes': [{'id': 'con', 'kind': 'container', 'color': 'boundary', 'children': ['b'],
                        'notation': 'Container boundary (Core modules)'}]},
            {'nodes': [{'id': 'con_default', 'kind': 'container', 'color': 'boundary', 'children': ['b']}]},
            {'nodes': [
                {'id': 'sys', 'kind': 'system', 'color': 'boundary', 'children': ['con'],
                 'notation': 'System boundary (dashed group)'},
                {'id': 'con', 'kind': 'container', 'color': 'boundary', 'children': ['b'],
                 'notation': 'Container boundary (Cockpit)'},
            ]},
            {'nodes': [{'id': 'leaf', 'kind': 'container', 'color': 'container', 'children': []}]},
        ]
        result = subprocess.run(
            ['node', '--input-type=module', '-e', script, json.dumps(views)],
            cwd=ROOT, check=True, capture_output=True, text=True)
        out = json.loads(result.stdout)
        self.assertEqual(out[0]['labels'], ['System boundary (dashed group)'])
        self.assertIn('System boundary (dashed group)', out[0]['html'])
        self.assertEqual(out[1]['labels'], ['Container boundary (Core modules)'])
        self.assertIn('Container boundary (Core modules)', out[1]['html'])
        self.assertNotIn('System boundary (dashed group)', out[1]['html'])
        self.assertEqual(out[2]['labels'], ['Container boundary (dashed group)'])
        self.assertNotIn('System boundary (dashed group)', out[2]['html'])
        self.assertEqual(out[3]['labels'], ['System boundary (dashed group)', 'Container boundary (Cockpit)'])
        self.assertIn('System boundary (dashed group)', out[3]['html'])
        self.assertIn('Container boundary (Cockpit)', out[3]['html'])
        self.assertEqual(out[4]['labels'], [])
        self.assertNotIn('class="entry boundary"', out[4]['html'])


if __name__ == '__main__':
    unittest.main()
