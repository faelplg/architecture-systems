"""Browser regressions for the real LikeC4 1.61.1 export and preview slots.

Run: python3 -m unittest tools.test_renderer -v

The runtime diagram ElementShape slot receives full React Flow node props:
props.data contains id, viewId, tags and color alongside shape/width/height/style.
The public ElementShapeProps type describes only the narrow notation sample.
These tests use the production customization and existing proposal, not a mock.
The export preload only observes the DOM before the official CLI screenshot.
All output goes into temporary directories; browser requests stay on loopback.
A missing browser is an explicit skip; other launch errors fail.

Mutation check (restore the source in a finally block): replace
`const tags = data.tags ?? [];` in tools/proposal-renderer/diff-renderer.tsx
with `const tags = [];`, run the command above and require BOTH tests to fail
with `missing ring cue` and `missing badge`. Restore before running checks.
Verified 2026-12-05: both tests failed in both view subtests with
`demerzel.dashboard: missing ring cue, missing badge`; source restored exactly.
"""
import json
import os
import signal
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPERS = ROOT / 'tools/renderer-regression'


class RendererRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        probe = subprocess.run(
            ['node', '--input-type=module', '-e',
             "import { chromium } from 'playwright'; "
             "const browser = await chromium.launch({headless:true}); await browser.close();"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        if probe.returncode:
            # Missing executables are an expected setup limitation. Other launch
            # errors fail clearly, including sandbox or browser crashes.
            if "Executable doesn't exist" in probe.stderr:
                raise unittest.SkipTest('Playwright browser unavailable: ' + probe.stderr)
            raise RuntimeError('Playwright browser launch failed: ' + probe.stderr)

    def run_helper(self, command, output, route, env=None):
        with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env,
                              start_new_session=True) as process:
            try:
                stdout, stderr = process.communicate(timeout=360)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate()
                self.fail('Renderer helper timed out: ' + stdout + stderr)
        self.assertEqual(process.returncode, 0, stdout + stderr)
        for view, badge in [('target_containers', 'Proposed'),
                            ('diff_containers', 'New · ADR-0002')]:
            with self.subTest(view=view):
                path = output / f'{view}.json'
                self.assertTrue(path.exists(), f'No DOM evidence for {view}: {stdout}')
                dom = json.loads(path.read_text())
                self.assertIn(f'/{route}/{view}/', dom['url'])
                self.assertIn('Local dashboard', dom['title'])
                # Report both regressions together, rather than masking a missing
                # badge behind the first failed ring assertion.
                missing = []
                if not dom['ring']:
                    missing.append('missing ring cue')
                if not dom['badge']:
                    missing.append('missing badge')
                self.assertFalse(missing, f'{view}/demerzel.dashboard: {", ".join(missing)}')
                self.assertEqual(dom['ring']['borderStyle'], 'solid')
                self.assertGreater(float(dom['ring']['borderWidth'].removesuffix('px')), 0)
                self.assertEqual(dom['badge']['text'], badge)
                self.assertIn('adr-0002', dom['badge']['href'])
                if 'export/' in dom['url']:
                    self.assertGreater(dom['notationSamples'], 0, 'Notation samples were not exercised')
                    self.assertEqual(dom['notationMarks'], 0, 'Notation samples must stay unmarked')

    def test_official_export_preserves_node_tags(self):
        with tempfile.TemporaryDirectory(prefix='renderer-export-') as tmp:
            output = Path(tmp)
            env = os.environ.copy()
            env['NODE_OPTIONS'] = (env.get('NODE_OPTIONS', '') +
                                   f' --import={HELPERS / "export-probe.mjs"}').strip()
            env['RENDERER_DOM_OUTPUT'] = str(output)
            self.run_helper(
                ['node', 'tools/export-png.mjs', '--source', 'proposals/demerzel-target',
                 '--scheme', 'dark', '--views', 'target_containers,diff_containers', str(output)],
                output, 'export', env)

    def test_interactive_preview_preserves_node_tags(self):
        with tempfile.TemporaryDirectory(prefix='renderer-preview-') as tmp:
            self.run_helper(['node', str(HELPERS / 'preview.mjs'), tmp], Path(tmp), 'view')


if __name__ == '__main__':
    unittest.main()
