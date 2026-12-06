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

    def node_json(self, script, *args):
        result = subprocess.run(['node', '--input-type=module', '-e', script, *args],
                                cwd=ROOT, check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    def test_proposal_key_rows_follow_the_view_prefix(self):
        script = (
            "import { keyHtml, proposalKeyHtml } from './tools/export-png.mjs';"
            "import { readFileSync } from 'node:fs';"
            "const out = {};"
            "for (const scheme of ['theme-map', 'theme-map-light']) {"
            "  const theme = JSON.parse(readFileSync(`./themes/demerzel/${scheme}.json`, 'utf8'));"
            "  out[scheme] = Object.fromEntries(['target_x', 'diff_x', 'index'].map(id => [id, keyHtml([], theme, id)]));"
            "  out[scheme].canvas = theme.canvas.hex; out[scheme].badge = theme.diff.badgeFill.hex;"
            "}"
            "console.log(JSON.stringify(out));"
        )
        out = self.node_json(script)
        for scheme, html in out.items():
            with self.subTest(scheme=scheme):
                self.assertIn('Proposal marks', html['target_x'])
                self.assertIn('data-mark="proposed"', html['target_x'])
                self.assertNotIn('data-mark="removed"', html['target_x'])
                for key in ('unchanged', 'new', 'removed', 'changed'):
                    self.assertIn(f'data-mark="{key}"', html['diff_x'])
                self.assertIn('New · ADR-nnnn', html['diff_x'])
                self.assertNotIn('Proposal marks', html['index'])
                self.assertEqual(html['badge'], html['canvas'])
                self.assertIn(f"background:{html['badge']}", html['diff_x'])

    def test_export_options_and_view_patterns(self):
        script = (
            "import { parseArgs, matchesViews } from './tools/export-png.mjs';"
            "import { basename } from 'node:path';"
            "const ok = parseArgs(['--source', 'p', '--scheme', 'light', '--views', 'target_*,diff_*', 'out']);"
            "const results = { ok: { source: ok.source, scheme: ok.scheme, viewPatterns: ok.viewPatterns,"
            " theme: basename(ok.theme), output: basename(ok.output) } };"
            "for (const bad of [['--scheme', 'sepia'], ['--scheme', 'light', '--project', 'p'],"
            " ['--scheme', 'light', '--theme', 't.json'], ['a', 'b'], ['--nope'],"
            " ['--scheme', 'dark', '--views', 'target_*', '--views', 'diff_*'], ['--scheme', 'dark', '--scheme', 'light'],"
            " ['--source', 'a', '--source', 'b']]) {"
            "  try { parseArgs(bad); results[bad.join(' ')] = 'accepted'; } catch (e) { results[bad.join(' ')] = 'rejected'; }"
            "}"
            "results.match = ['target_index', 'diff_containers', 'index', 'xdiff_a'].map(id => matchesViews(id, ['target_*', 'diff_*']));"
            "results.all = matchesViews('index', []);"
            "console.log(JSON.stringify(results));"
        )
        out = self.node_json(script)
        self.assertEqual(out['ok'], {'source': 'p', 'scheme': 'light',
                                     'viewPatterns': ['target_*', 'diff_*'],
                                     'theme': 'theme-map-light.json', 'output': 'out'})
        for bad in ('--scheme sepia', '--scheme light --project p',
                    '--scheme light --theme t.json', 'a b', '--nope',
                    '--scheme dark --views target_* --views diff_*', '--scheme dark --scheme light',
                    '--source a --source b'):
            self.assertEqual(out[bad], 'rejected', bad)
        self.assertEqual(out['match'], [True, True, False, False])
        self.assertTrue(out['all'])

    def test_badges_and_cues_from_the_diff_notation(self):
        script = (
            "import { badgeText, cueFor, labelFor } from './tools/proposal-renderer/diff-notation.mjs';"
            "import { readFileSync } from 'node:fs';"
            "const diff = JSON.parse(readFileSync('./themes/demerzel/theme-map.json', 'utf8')).diff;"
            "const cases = [['new','adr-0002'], ['changed','adr-0003'], ['removed','adr-0004'], []];"
            "const out = {};"
            "for (const view of ['target_v', 'diff_v', 'index']) out[view] = cases.map(tags => [badgeText(tags, view, diff), cueFor(tags, view)]);"
            "out.labels = [labelFor('new', 'target_v', diff, { title: 't' }),"
            "  labelFor('changed', 'target_v', diff, { title: 't', becomes: 'b' }),"
            "  labelFor('changed', 'diff_v', diff, { adr: 'ADR-0003', change: 'a → b' }),"
            "  labelFor('removed', 'diff_v', diff, { adr: 'ADR-0004', title: 't' })];"
            "console.log(JSON.stringify(out));"
        )
        out = self.node_json(script)
        self.assertEqual(out['target_v'], [['Proposed', 'ring'], [None, None], [None, None], [None, None]])
        self.assertEqual(out['diff_v'], [['New · ADR-0002', 'ring'], ['Changed · ADR-0003', None],
                                         ['Removed · ADR-0004', 'removed'], [None, None]])
        self.assertEqual(out['index'], [[None, None]] * 4)
        self.assertEqual(out['labels'], ['Proposed: t', 'b', 'Changed · ADR-0003: a → b', 'Removed · ADR-0004: t'])

    def test_preview_badges_link_every_marked_element_to_its_adr(self):
        script = (
            "import { adrLinkIndex, badgeLinkLabel, REPOSITORY_BLOB } from './tools/proposal-renderer/diff-notation.mjs';"
            "import { readFileSync } from 'node:fs';"
            "const path = '../../proposals/demerzel-target/generated/diff-classification.json';"
            "const doc = JSON.parse(readFileSync('./proposals/demerzel-target/generated/diff-classification.json', 'utf8'));"
            "console.log(JSON.stringify({ index: adrLinkIndex({ [path]: doc, 'other/file.json': doc }), base: REPOSITORY_BLOB,"
            "  labels: [badgeLinkLabel('Proposed', 'ADR-0002'), badgeLinkLabel('New · ADR-0002', 'ADR-0002')],"
            "  elements: doc.items.filter(i => i.type === 'element').map(i => [i.id, i.adr, i.adrFile]) }));"
        )
        out = self.node_json(script)
        self.assertTrue(out['elements'])
        expected = {f'{eid}|{adr}': f"{out['base']}proposals/demerzel-target/{adr_file}"
                    for eid, adr, adr_file in out['elements']}
        self.assertEqual(out['index'], expected)
        for url in expected.values():
            relative = url.removeprefix(out['base'])
            self.assertTrue((ROOT / relative).is_file(), relative)
        self.assertEqual(out['labels'], ['Proposed · ADR-0002: open the decision record (new tab)',
                                         'New · ADR-0002: open the decision record (new tab)'])
        source = (ROOT / 'tools/proposal-renderer/diff-renderer.tsx').read_text()
        self.assertIn('<a data-proposal-badge=""', source)
        self.assertIn('minWidth: 24, minHeight: 24', source)

    def test_simulated_copies_keep_luminance_and_follow_vienot(self):
        spec = importlib.util.spec_from_file_location('simulate', ROOT / 'tools/simulate-png.py')
        sim = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sim)
        contrast = sim.CONTRAST
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'view.png'
            colours = ((233, 230, 221), (5, 7, 15), (139, 111, 224))
            PNG.write_png(source, 3, 1, b''.join(bytes((*c, 255)) for c in colours))
            gray = PNG.read_png(sim.simulate(source, 'gray'))[2]
            protan = PNG.read_png(sim.simulate(source, 'protanopia'))[2]
            self.assertTrue((Path(tmp) / 'view-gray.png').is_file())
            self.assertTrue((Path(tmp) / 'view-protan.png').is_file())
            for index, colour in enumerate(colours):
                hex_colour = '#%02X%02X%02X' % colour
                pixel = gray[index * 4:index * 4 + 4]
                self.assertEqual(pixel[0], pixel[1])
                self.assertEqual(pixel[1], pixel[2])
                self.assertAlmostEqual(contrast.lum_linear([sim.LINEAR[pixel[0]]] * 3),
                                       contrast.lum_hex(hex_colour), delta=0.005)
                expected = contrast.simulate('protanopia', hex_colour)
                for channel in range(3):
                    self.assertAlmostEqual(sim.LINEAR[protan[index * 4 + channel]], expected[channel], delta=0.01)
            PNG.write_png(source, 1, 1, bytes((1, 2, 3, 0)))
            with self.assertRaisesRegex(ValueError, 'not opaque'):
                sim.simulate(source, 'gray')


if __name__ == '__main__':
    unittest.main()
