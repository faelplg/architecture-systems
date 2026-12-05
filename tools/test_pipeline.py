"""Regression checks for token resolution, contrast failure, and accessible output."""
import importlib.util
import json
import re
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / f'{name}.py')
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class PipelineTests(unittest.TestCase):
    def test_root_export_discovers_unique_projects_with_generated_example_styles(self):
        with tempfile.TemporaryDirectory() as tmp:
            exports = {}
            for label, path in (('root', None), ('example', 'examples/standard-theme')):
                output = Path(tmp) / f'{label}.json'
                command = [str(ROOT / 'node_modules/.bin/likec4'), 'export', 'json']
                if path:
                    command.append(path)
                result = subprocess.run(
                    [*command, '--pretty', '--skip-layout', '-o', str(output)],
                    cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn('already exists', result.stdout + result.stderr)
                data = json.loads(output.read_text())
                exports[label] = data if isinstance(data, list) else [data]
            # demerzel-theme-light has no sources: an extends target only, never exported.
            self.assertEqual(
                {model['projectId'] for model in exports['root']},
                {'demerzel-theme', 'demerzel-architecture-example', 'demerzel-target'})
            self.assertEqual(len(exports['root']), 3)
            example = exports['example'][0]
            root_example = next(model for model in exports['root']
                                if model['projectId'] == example['projectId'])
            theme = next(model for model in exports['root']
                         if model['projectId'] == 'demerzel-theme')
            self.assertEqual(root_example['views'], example['views'])
            self.assertEqual(example['project']['styles'], theme['project']['styles'])
            # No ad-hoc colours: the proposal uses the generated theme unchanged.
            proposal = next(model for model in exports['root'] if model['projectId'] == 'demerzel-target')
            self.assertEqual(proposal['project']['styles'], theme['project']['styles'])
            mapping = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
            for published in example['views'].values():
                entries = published.get('notation', {}).get('nodes', [])
                titles = [entry['title'] for entry in entries]
                self.assertLessEqual(titles.count('Container'), 1, published['id'])
                for entry in entries:
                    if entry.get('color') == mapping['group']['color']:
                        if 'system' in entry['kinds']:
                            self.assertEqual(entry['title'], mapping['group']['notation'], published['id'])
                        elif 'container' in entry['kinds']:
                            self.assertNotEqual(entry['title'], mapping['group']['notation'], published['id'])
                            self.assertTrue(entry['title'].startswith('Container boundary'), published['id'])
                    elif 'container' in entry['kinds']:
                        expected = mapping['elements']['container']['shapeNotations'][entry['shape']]
                        self.assertEqual(entry['title'], expected, published['id'])
                for node in published.get('nodes', []):
                    if node.get('color') == mapping['group']['color'] and node.get('children'):
                        if node.get('kind') == 'container':
                            self.assertNotEqual(node.get('notation'), mapping['group']['notation'], published['id'])
                            self.assertTrue((node.get('notation') or '').startswith('Container boundary'), published['id'])
            container = example['views']['containers']
            titles = [entry['title'] for entry in container['notation']['nodes']]
            self.assertIn(mapping['group']['notation'], titles)
            self.assertNotIn(mapping['elements']['system']['notation'], titles)
            text = module('text-alternative-from-json').view_text(container, mapping)
            legend = text.split('## Legend')[1].split('## Relationship key')[0]
            self.assertEqual(legend.count('- Container (shape '), 1)
            self.assertIn('- Container (web app) (shape browser, kind container)', legend)
            self.assertIn('- Container (shape rectangle, kind container)', legend)
            self.assertIn(mapping['group']['notation'], legend)
            self.assertIn('System boundary (dashed group)', legend)
            self.assertIn('dashed group, fill opacity 15%', legend)
            self.assertNotIn('kind system', legend)
            components = example['views']['cockpit_components']
            comp_titles = [entry['title'] for entry in components['notation']['nodes']]
            self.assertIn(mapping['group']['notation'], comp_titles)
            self.assertIn('Container boundary (Cockpit)', comp_titles)
            comp_text = module('text-alternative-from-json').view_text(components, mapping)
            comp_legend = comp_text.split('## Legend')[1].split('## Relationship key')[0]
            self.assertIn('- Container boundary (Cockpit) (shape rectangle, dashed group, fill opacity 15%)', comp_legend)
            self.assertIn('- System boundary (dashed group) (shape rectangle, dashed group, fill opacity 15%)', comp_legend)

    def test_dynamic_relationship_labels_stay_between_elements(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'layout.json'
            subprocess.run(
                [str(ROOT / 'node_modules/.bin/likec4'), 'export', 'json',
                 'examples/standard-theme', '--pretty', '-o', str(output)],
                cwd=ROOT, check=True, capture_output=True)
            models = json.loads(output.read_text())
            model = models[0] if isinstance(models, list) else models
            view = model['views']['uc_dmz_01']
            for edge in view['edges']:
                box = edge['labelBBox']
                # Include room for the numbered badge and renderer label padding.
                left, right = box['x'] - 24, box['x'] + box['width'] + 8
                top, bottom = box['y'] - 8, box['y'] + box['height'] + 8
                for node in view['nodes']:
                    intersects = (left < node['x'] + node['width'] and right > node['x']
                                  and top < node['y'] + node['height'] and bottom > node['y'])
                    self.assertFalse(intersects, f"{edge['id']} label covers {node['id']}")

    def test_proposal_labels_clear_nodes_frames_and_other_labels(self):
        # AC7. Leaf boxes include the in-node badge. A group frame's interior is
        # free space, but its border band is a line a label must not sit on.
        band, pad = 4, 4

        def hit(a, b):
            return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'layout.json'
            subprocess.run(
                [str(ROOT / 'node_modules/.bin/likec4'), 'export', 'json',
                 'proposals/demerzel-target', '--pretty', '-o', str(output)],
                cwd=ROOT, check=True, capture_output=True)
            models = json.loads(output.read_text())
            model = models[0] if isinstance(models, list) else models
        published = [v for vid, v in model['views'].items() if vid.startswith(('target_', 'diff_'))]
        self.assertEqual(len(published), 4)
        for view in published:
            obstacles = []
            for node in view['nodes']:
                x, y, w, h = node['x'], node['y'], node['width'], node['height']
                if node.get('children'):
                    obstacles += [(f"frame {node['id']}", box) for box in (
                        (x - band, y - band, x + w + band, y + band),
                        (x - band, y + h - band, x + w + band, y + h + band),
                        (x - band, y - band, x + band, y + h + band),
                        (x + w - band, y - band, x + w + band, y + h + band))]
                else:
                    obstacles.append((node['id'], (x, y, x + w, y + h)))
            labels = []
            for edge in view['edges']:
                b = edge.get('labelBBox')
                self.assertIsNotNone(b, f"{view['id']} {edge['id']} has no label")
                box = (b['x'] - pad, b['y'] - pad, b['x'] + b['width'] + pad, b['y'] + b['height'] + pad)
                for name, other in obstacles + labels:
                    self.assertFalse(hit(box, other),
                                     f"{view['id']}: label {edge['source']} -> {edge['target']} covers {name}")
                labels.append((f"label {edge['source']} -> {edge['target']}", box))

    def test_edges_attach_to_their_nodes(self):
        # Attachment regression next to the label checks. LikeC4 1.61.1 ends
        # each edge path a few units outside the node box and draws an 8-unit
        # arrowhead into that space; routing is LikeC4's. Each end must lie
        # outside its node, close to it, and the end segment must point into it.
        reach = 12

        def box_hit(x, y, dx, dy, n, limit):
            for k in range(int(limit * 4) + 1):
                t = k / 4
                px, py = x + dx * t, y + dy * t
                if n['x'] <= px <= n['x'] + n['width'] and n['y'] <= py <= n['y'] + n['height']:
                    return t
            return None

        def check_head(view, points, node, label):
            (ax, ay), (bx, by) = points
            length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            self.assertGreater(length, 0, f"{view['id']} {label} has a zero end segment")
            ux, uy = (bx - ax) / length, (by - ay) / length
            inside = node['x'] < bx < node['x'] + node['width'] and node['y'] < by < node['y'] + node['height']
            self.assertFalse(inside, f"{view['id']}: {label} ends inside {node['id']}, under its arrowhead")
            gap = box_hit(bx, by, ux, uy, node, reach)
            self.assertIsNotNone(gap, f"{view['id']}: {label} does not reach {node['id']} within {reach}")

        def check_tail(view, start, node, label):
            # No arrowhead: the start may sit on or under the node, never away from it.
            x, y = start
            dx = max(node['x'] - x, 0, x - node['x'] - node['width'])
            dy = max(node['y'] - y, 0, y - node['y'] - node['height'])
            self.assertLessEqual((dx * dx + dy * dy) ** 0.5, 1,
                                 f"{view['id']}: {label} starts away from {node['id']}")

        with tempfile.TemporaryDirectory() as tmp:
            views = []
            for project in ('proposals/demerzel-target', 'examples/standard-theme'):
                output = Path(tmp) / (project.replace('/', '-') + '.json')
                subprocess.run(
                    [str(ROOT / 'node_modules/.bin/likec4'), 'export', 'json', project, '--pretty', '-o', str(output)],
                    cwd=ROOT, check=True, capture_output=True)
                models = json.loads(output.read_text())
                for model in (models if isinstance(models, list) else [models]):
                    views += [v for vid, v in model['views'].items()
                              if v.get('edges') and (project.startswith('examples') or vid.startswith(('target_', 'diff_')))]
        self.assertGreaterEqual(len(views), 5)
        for view in views:
            nodes = {n['id']: n for n in view['nodes']}
            for edge in view['edges']:
                points = [tuple(p) for p in edge['points']]
                distinct = [p for i, p in enumerate(points) if i == 0 or p != points[i - 1]]
                self.assertGreaterEqual(len(distinct), 2, f"{view['id']} {edge['id']} has no segment")
                label = f"{edge['source']} -> {edge['target']}"
                # A dynamic-view reply (dir back) runs its points from the target
                # to the source, with the arrowhead at the path start.
                self.assertIn(edge.get('dir'), (None, 'forward', 'back'), f"{view['id']} {label}")
                if edge.get('dir') == 'back':
                    distinct.reverse()
                check_head(view, (distinct[-2], distinct[-1]), nodes[edge['target']], label)
                check_tail(view, distinct[0], nodes[edge['source']], label)

    def test_proposal_renderer_never_moves_or_resizes_a_node(self):
        # The proposal marks draw inside the node; they must not change the box
        # LikeC4 routes edges to. CSS may only pad the text block or restyle.
        css = (ROOT / 'tools/proposal-renderer/renderer.css').read_text()
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
        geometry = re.compile(r'(^|[;{\s])(width|height|min-width|min-height|margin[\w-]*|inset|top|left|right|bottom|'
                              r'transform|translate|scale|zoom|position|border-width|border(?!-color)(?:-\w+)?-width)\s*:')
        for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
            selector = ' '.join(selector.split())
            targets_box = re.search(r'(react-flow__node|likec4-element-shape|likec4-compound-node|\[data-likec4-shape[^\]]*\])\s*$',
                                    selector.split(',')[-1].strip())
            if targets_box:
                found = geometry.search(body)
                self.assertIsNone(found, f"renderer.css sets {found and found.group(2)} on a node box: {selector}")
        source = (ROOT / 'tools/proposal-renderer/diff-renderer.tsx').read_text()
        for cue in ('data-proposal-cue="ring"', 'data-proposal-cue="removed"'):
            block = source[source.index(cue):source.index(cue) + 200]
            self.assertIn("position: 'absolute'", block, cue)
            self.assertIn("pointerEvents: 'none'", block, cue)

    def test_generator_records_the_actual_token_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            tokens = Path(tmp) / 'alternate-tokens.css'
            tokens.write_text((ROOT / 'tokens/demerzel/tokens.css').read_text())
            output = Path(tmp) / 'out'
            subprocess.run(
                ['node', str(ROOT / 'tools/generate-theme.mjs'), '--tokens',
                 str(tokens), '--out', str(output)], check=True, capture_output=True)
            theme = json.loads((output / 'theme-map.json').read_text())
            self.assertEqual(theme['meta']['sourceTokens'], str(tokens))
        committed = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        self.assertEqual(committed['meta']['sourceTokens'], 'tokens/demerzel/tokens.css')

    def test_mapping_changes_update_all_generated_relationship_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            generator = Path(tmp) / 'generate-theme.mjs'
            source = (ROOT / 'tools/generate-theme.mjs').read_text()
            source = source.replace("lineStyle: 'solid'", "lineStyle: 'dashed'", 1)
            source = source.replace("arrow: 'normal'", "arrow: 'open'", 1)
            generator.write_text(source)
            output = Path(tmp) / 'out'
            subprocess.run(
                ['node', str(generator), '--tokens', str(ROOT / 'tokens/demerzel/tokens.css'),
                 '--out', str(output)], check=True, capture_output=True)
            theme = json.loads((output / 'theme-map.json').read_text())
            rel = theme['relationships']['sync']
            self.assertEqual(rel['sample'], '----▷')
            self.assertEqual(rel['notation'], 'Synchronous call (dashed, open arrow)')
            self.assertIn('line dashed', (output / 'specification.c4').read_text())
            self.assertIn(rel['sample'], (output / 'relationship-key.md').read_text())
            self.assertIn(rel['notation'], (output / 'relationship-key.md').read_text())
            view = {'id': 'mutation', 'nodes': []}
            text = module('text-alternative-from-json').view_text(view, theme)
            self.assertIn(f"`{rel['sample']}` {rel['notation']}", text)

    def test_light_map_uses_tokens_and_derives_the_diff_block(self):
        dark = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        light = json.loads((ROOT / 'themes/demerzel/theme-map-light.json').read_text())
        self.assertEqual(dark['meta']['theme'], 'dark')
        self.assertEqual(light['meta']['theme'], 'light')
        self.assertEqual(light['canvas']['token'], '--dz-parchment')
        self.assertEqual(light['group']['stroke']['token'], '--dz-graphite-2')
        # Same schema and vocabulary in both schemes; only colours differ.
        self.assertEqual(set(light['elements']), set(dark['elements']))
        for kind, el in dark['elements'].items():
            for key in ('shape', 'notation', 'border'):
                self.assertEqual(light['elements'][kind].get(key), el.get(key), kind)
        for kind, rel in dark['relationships'].items():
            for key in ('lineStyle', 'arrow', 'notation', 'sample'):
                self.assertEqual(light['relationships'][kind][key], rel[key], kind)
        for theme in (dark, light):
            diff = theme['diff']
            self.assertEqual(diff['badgeFill'], theme['canvas'])
            self.assertEqual(diff['badgeText'], theme['legendText'])
            self.assertEqual(diff['badgeBorder'], theme['legendText'])
            self.assertEqual(diff['removedOutline']['hex'], theme['group']['stroke']['hex'])
            self.assertEqual(diff['ring'], {'source': 'element stroke', 'width': 3, 'inset': 3, 'style': 'solid'})
        config = json.loads((ROOT / 'themes/demerzel/light/likec4.config.json').read_text())
        self.assertEqual(config['name'], 'demerzel-theme-light')
        self.assertEqual(config['styles']['theme']['colors']['container']['elements']['fill'],
                         light['elements']['container']['fill']['hex'])
        self.assertIn(light['group']['stroke']['hex'],
                      (ROOT / 'themes/demerzel/light/notation.css').read_text())

    def test_light_scheme_rejects_a_literal_hex(self):
        with tempfile.TemporaryDirectory() as tmp:
            generator = Path(tmp) / 'generate-theme.mjs'
            source = (ROOT / 'tools/generate-theme.mjs').read_text()
            mutated = source.replace("canvas: 'dz-parchment'", "canvas: '#E9E6DD'", 1)
            self.assertNotEqual(mutated, source)
            generator.write_text(mutated)
            result = subprocess.run(
                ['node', str(generator), '--tokens', str(ROOT / 'tokens/demerzel/tokens.css'),
                 '--out', str(Path(tmp) / 'out')], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('must name a token', result.stderr)

    def test_contrast_command_fails_for_a_low_contrast_badge(self):
        theme = json.loads((ROOT / 'themes/demerzel/theme-map-light.json').read_text())
        theme['diff']['badgeText'] = theme['diff']['badgeFill']
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'map.json'
            path.write_text(json.dumps(theme))
            result = subprocess.run(
                ['python3', str(ROOT / 'tools/likec4-theme-contrast.py'), str(path)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('diff badge text vs badge fill', result.stdout)

    def test_generator_rejects_missing_and_cyclic_tokens(self):
        source = (ROOT / 'tokens/demerzel/tokens.css').read_text()
        for value in ('var(--dz-missing)', 'var(--dz-bg)'):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                tokens = Path(tmp) / 'tokens.css'
                tokens.write_text(source.replace('--dz-bg: var(--dz-abyss)', f'--dz-bg: {value}'))
                result = subprocess.run(
                    ['node', str(ROOT / 'tools/generate-theme.mjs'), '--tokens',
                     str(tokens), '--out', str(Path(tmp) / 'out')], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((Path(tmp) / 'out/theme-map.json').exists())

    def test_contrast_command_fails_for_low_contrast(self):
        theme = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        theme['elements']['container']['loContrast'] = theme['elements']['container']['fill']
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'map.json'
            path.write_text(json.dumps(theme))
            result = subprocess.run(
                ['python3', str(ROOT / 'tools/likec4-theme-contrast.py'), str(path)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('FAIL: 1', result.stdout)

    def test_text_preserves_dynamic_order_and_technology(self):
        generator = module('text-alternative-from-json')
        view = {
            'id': 'test',
            'nodes': [{'id': 'service', 'kind': 'container', 'shape': 'rectangle',
                       'title': 'Service', 'technology': 'Python'}],
            'edges': [
                {'id': 'step-02', 'source': 'service', 'target': 'user', 'kind': 'sync'},
                {'id': 'step-01', 'source': 'user', 'target': 'service', 'kind': 'sync'}],
            'flow': ['step-01', 'step-02'],
        }
        theme = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        text = generator.view_text(view, theme)
        self.assertIn('Technology: Python', text)
        self.assertLess(text.index('1. `user`'), text.index('2. `service`'))
        self.assertIn('Relationship key', text)
        view['flow'].append('step-missing')
        with self.assertRaises(ValueError):
            generator.view_text(view, theme)

    def test_leaf_lookalike_and_leaf_boundary_color_are_not_grouped_in_legend(self):
        generator = module('text-alternative-from-json')
        theme = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        for label, notation in (
            ('lookalike title', 'Container boundary checker'),
            ('leaf with boundary color', 'Container boundary'),
        ):
            with self.subTest(label=label):
                view = {
                    'id': 'leaf_check',
                    'nodes': [{
                        'id': 'leaf',
                        'kind': 'container',
                        'shape': 'rectangle',
                        'color': 'boundary',
                        'title': 'Leaf',
                        'notation': notation,
                        'children': [],
                    }],
                    'notation': {
                        'nodes': [{
                            'title': notation,
                            'shape': 'rectangle',
                            'color': 'boundary',
                            'kinds': ['container'],
                        }],
                    },
                }
                text = generator.view_text(view, theme)
                legend = text.split('## Legend')[1].split('## Relationship key')[0]
                self.assertIn(f'- {notation} (shape rectangle, kind container)', legend)
                self.assertNotIn('dashed group, fill opacity', legend)


if __name__ == '__main__':
    unittest.main()
