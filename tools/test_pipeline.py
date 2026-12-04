"""Regression checks for token resolution, contrast failure, and accessible output."""
import importlib.util
import json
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
            self.assertEqual(
                {model['projectId'] for model in exports['root']},
                {'demerzel-theme', 'demerzel-architecture-example'})
            self.assertEqual(len(exports['root']), 2)
            example = exports['example'][0]
            root_example = next(model for model in exports['root']
                                if model['projectId'] == example['projectId'])
            theme = next(model for model in exports['root']
                         if model['projectId'] == 'demerzel-theme')
            self.assertEqual(root_example['views'], example['views'])
            self.assertEqual(example['project']['styles'], theme['project']['styles'])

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
        text = generator.view_text(view)
        self.assertIn('Technology: Python', text)
        self.assertLess(text.index('1. `user`'), text.index('2. `service`'))
        self.assertIn('Relationship key', text)
        view['flow'].append('step-missing')
        with self.assertRaises(ValueError):
            generator.view_text(view)


if __name__ == '__main__':
    unittest.main()
