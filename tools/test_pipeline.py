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


def segment_hits_box(start, end, box):
    """Whether a segment crosses a box's interior; touching its edge is allowed."""
    low, high = 0, 1
    for position, finish, lower, upper in zip(start, end, box[:2], box[2:]):
        delta = finish - position
        if delta == 0:
            if not lower < position < upper:
                return False
        else:
            enter, leave = sorted(((lower - position) / delta, (upper - position) / delta))
            low, high = max(low, enter), min(high, leave)
            if low >= high:
                return False
    return low < high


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
                for line in view['edges']:
                    # Half the native resting 3-unit stroke, without the larger
                    # node/frame safety pad, so painted line overlap also fails.
                    line_pad = 1.5
                    # These proposal routes are orthogonal. Their control-point
                    # segments follow the rendered line, including label offsets.
                    for start, end in zip(line['points'], line['points'][1:]):
                        self.assertTrue(start[0] == end[0] or start[1] == end[1],
                                        'Revisit line clearance for non-orthogonal routes')
                        self.assertFalse(segment_hits_box(start, end,
                                                         (b['x'] - line_pad, b['y'] - line_pad,
                                                          b['x'] + b['width'] + line_pad,
                                                          b['y'] + b['height'] + line_pad)),
                                         f"{view['id']}: label {edge['id']} covers line {line['id']}")
                labels.append((f"label {edge['source']} -> {edge['target']}", box))

    def test_edges_attach_to_their_nodes(self):
        """AC7's native LikeC4 1.61.1 clearance exception is at most 10 units.

        Each arrow tip must stay outside its target and point into that target.
        Labels over lines or elements still fail AC7; see
        test_proposal_labels_clear_nodes_frames_and_other_labels.
        """
        reach = 10

        # Layout JSON ends at the SVG path anchor, not at the painted arrow tip.
        # Read the pinned runtime's native marker geometry and resting line width
        # rather than changing routes or relaxing the bound for an 11-unit anchor.
        package = json.loads((ROOT / 'node_modules/likec4/package.json').read_text())
        self.assertEqual(package['version'], '1.61.1', 'Revisit the native clearance exception')
        runtime = (ROOT / 'node_modules/likec4/react/index.mjs').read_text()
        width = re.search(r'likec4-edge-label-container\)\{--xy-edge-stroke-width:(\d+);', runtime)
        self.assertIsNotNone(width, 'Native resting edge width changed')
        advances = {'none': 0}
        for head, symbol in (('normal', 'Arrow'), ('open', 'Open'), ('crow', 'Crow')):
            marker = re.search(rf'\b{symbol}=e=>.*?m\(`marker`,\{{(.*?)children:', runtime)
            self.assertIsNotNone(marker, f'Native {head} marker changed')
            attributes = marker.group(1)
            viewbox = re.search(r'viewBox:`([^`]+)`', attributes)
            reference = re.search(r'refX:(\d+)', attributes)
            dimensions = [re.search(rf'{key}:`(\d+)`', attributes)
                          for key in ('markerWidth', 'markerHeight')]
            self.assertTrue(viewbox and reference and all(dimensions), attributes)
            _, _, vw, vh = map(float, viewbox.group(1).split())
            scale = min(float(dimensions[0].group(1)) / vw,
                        float(dimensions[1].group(1)) / vh)
            path = re.search(r'd:`([^`]+)`', runtime[marker.end():])
            self.assertIsNotNone(path, f'Native {head} path changed')
            # These markers consist only of absolute M/L commands and Z.
            self.assertEqual(re.sub(r'[MLZz\d\s.,-]', '', path.group(1)), '', path.group(1))
            coordinates = list(map(float, re.findall(r'-?\d+(?:\.\d+)?', path.group(1))))
            tip = max(coordinates[::2])
            advances[head] = (tip - float(reference.group(1))) * scale * float(width.group(1))
        self.assertAlmostEqual(advances['normal'], 7.2)
        self.assertAlmostEqual(advances['open'], 3)
        self.assertAlmostEqual(advances['crow'], 0)

        def box_hit(x, y, dx, dy, n, limit):
            for k in range(int(limit * 4) + 1):
                t = k / 4
                px, py = x + dx * t, y + dy * t
                if n['x'] <= px <= n['x'] + n['width'] and n['y'] <= py <= n['y'] + n['height']:
                    return t
            return None

        def check_head(view, points, node, label, advance=0):
            (ax, ay), (bx, by) = points
            length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            self.assertGreater(length, 0, f"{view['id']} {label} has a zero end segment")
            ux, uy = (bx - ax) / length, (by - ay) / length
            bx, by = bx + ux * advance, by + uy * advance
            inside = node['x'] < bx < node['x'] + node['width'] and node['y'] < by < node['y'] + node['height']
            self.assertFalse(inside, f"{view['id']}: {label} ends inside {node['id']}, under its arrowhead")
            self.assertFalse(segment_hits_box((ax, ay), (bx, by),
                                              (node['x'], node['y'],
                                               node['x'] + node['width'], node['y'] + node['height'])),
                             f"{view['id']}: {label} crosses {node['id']}")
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
                head = edge.get('head', 'normal')
                self.assertIn(head, advances, f'Revisit native marker geometry for {head}')
                check_head(view, (distinct[-2], distinct[-1]), nodes[edge['target']], label, advances[head])
                check_tail(view, distinct[0], nodes[edge['source']], label)

        # Exercise the same assertions used on real layouts, so malformed
        # attachment data cannot become covered by the clearance exception.
        # Fixture endpoints are already arrow tips (advance=0).
        node = {'id': 'target', 'x': 0, 'y': 0, 'width': 20, 'height': 20}
        fixture = {'id': 'attachment_regression'}
        for name, points, error in (
            ('arrow_enters_node', ((-10, 10), (1, 10)), 'ends inside target'),
            ('arrow_crosses_node', ((-10, 10), (21, 10)), 'crosses target'),
            ('arrow_points_at_wrong_node', ((-20, 30), (-10, 30)), 'does not reach target'),
            ('gap_above_10_units', ((-20.25, 10), (-10.25, 10)), 'does not reach target'),
        ):
            with self.subTest(regression=name):
                with self.assertRaisesRegex(AssertionError, error):
                    check_head(fixture, points, node, name)
        # The inclusive bound accepts exactly 10 units, and contact is valid.
        check_head(fixture, ((-20, 10), (-10, 10)), node, 'gap_exactly_10_units')
        check_head(fixture, ((-10, 10), (0, 10)), node, 'touches_target')

    def test_label_clearance_rejects_relation_line_overlap(self):
        box = (0, 0, 20, 20)
        for name, start, end in (
            ('relation_line_through_label', (-10, 10), (30, 10)),
            ('relation_line_ends_inside_label', (-10, 10), (10, 10)),
        ):
            with self.subTest(regression=name):
                self.assertTrue(segment_hits_box(start, end, box))
        self.assertFalse(segment_hits_box((-10, 0), (30, 0), box), 'Boundary contact is allowed')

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
