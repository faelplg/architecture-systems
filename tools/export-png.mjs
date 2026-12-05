#!/usr/bin/env node
/** Official review export: LikeC4 PNG + separate generated key + opaque canvas.
 * Uses only LikeC4's existing Playwright dependency and Python's standard library.
 * Usage: bun run export:png [output-directory]
 */
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
if (process.argv.length > 3) throw new Error('Usage: bun run export:png [output-directory]');
const output = resolve(process.argv[2] ?? join(root, '.generated/png'));
const themePath = join(root, 'themes/demerzel/theme-map.json');
const theme = JSON.parse(readFileSync(themePath, 'utf8'));
const fonts = readFileSync(join(root, 'node_modules/likec4/__app__/src/fonts.css'), 'utf8');
const temporary = mkdtempSync(join(tmpdir(), 'architecture-review-'));
const likec4 = join(root, 'node_modules/likec4/bin/likec4.mjs');
const python = join(root, 'tools/flatten-png-background.py');

function run(command, args) {
  const result = spawnSync(command, args, { cwd: root, stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`${command} failed: ${result.signal ?? result.status}`);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
}

export function boundaryLabels(view, themeConfig = theme) {
  const labels = [];
  for (const node of view.nodes ?? []) {
    if (node.color === themeConfig.group.color && node.children?.length > 0) {
      const fallback = node.kind === 'container'
        ? (themeConfig.group.containerNotation ?? 'Container boundary (dashed group)')
        : themeConfig.group.notation;
      const label = node.notation || fallback;
      if (!labels.includes(label)) labels.push(label);
    }
  }
  return labels;
}

export function keyHtml(labelsOrHasBoundary, themeConfig = theme) {
  const labels = Array.isArray(labelsOrHasBoundary)
    ? labelsOrHasBoundary
    : (labelsOrHasBoundary ? [themeConfig.group.notation] : []);
  const relationships = Object.entries(themeConfig.relationships).map(([kind, rel]) => `
    <div class="entry" data-kind="${escapeHtml(kind)}">
      <span class="sample" style="color:${escapeHtml(rel.line.hex)}">${escapeHtml(rel.sample)}</span>
      <span>${escapeHtml(rel.notation)}</span>
    </div>`).join('');
  const boundary = labels.map(label => `
    <div class="entry boundary">
      <span class="boundary-sample"></span><span>${escapeHtml(label)}</span>
    </div>`).join('');
  return `<!doctype html><html lang="en"><meta charset="utf-8"><title>Diagram key</title>
    <style>${fonts}
      * { box-sizing: border-box; }
      body { margin: 0; background: ${themeConfig.canvas.hex}; color: ${themeConfig.legendText.hex};
        font: 28px/1.4 'IBM Plex Sans Variable', sans-serif; }
      main { width: 100%; padding: 28px 36px; background: ${themeConfig.legendPanel.hex}; }
      h2 { margin: 0 0 12px; font-size: 30px; font-weight: 600; }
      .entry { display: flex; gap: 20px; align-items: center; margin-top: 8px; }
      .sample { width: 140px; flex-shrink: 0; font-family: monospace; letter-spacing: 2px; }
      .boundary { margin: 0 0 20px; }
      .boundary-sample { display: block; width: 140px; height: 40px; flex-shrink: 0;
        border: 3px ${themeConfig.group.border} ${themeConfig.group.stroke.hex};
        background: color-mix(in srgb, ${themeConfig.group.stroke.hex} ${themeConfig.group.opacity}%, transparent); }
    </style><main>${boundary}<h2>Relationship key</h2>${relationships}</main></html>`;
}

async function main() {
  if (process.argv.length > 3) throw new Error('Usage: bun run export:png [output-directory]');
  const output = resolve(process.argv[2] ?? join(root, '.generated/png'));
  const temporary = mkdtempSync(join(tmpdir(), 'architecture-review-'));
  let browser;
  try {
    const modelPath = join(temporary, 'model.json');
    const rawDirectory = join(temporary, 'raw');
    run(process.execPath, [likec4, 'export', 'json', 'examples/standard-theme',
      '--pretty', '--skip-layout', '-o', modelPath]);
    run(process.execPath, [likec4, 'export', 'png', 'examples/standard-theme',
      '--dark', '--notation', '--notation-text', 'full', '--flat', '-o', rawDirectory]);
    const data = JSON.parse(readFileSync(modelPath, 'utf8'));
    const models = Array.isArray(data) ? data : [data];
    const views = models.flatMap(model => Object.values(model.views)).filter(view => view.nodes.length);
    if (!views.length) throw new Error('No example views exported');
    mkdirSync(output, { recursive: true });
    browser = await chromium.launch({ headless: true });
    for (const view of views) {
      if (!/^[a-zA-Z0-9_-]+$/.test(view.id)) throw new Error(`Unsupported view filename: ${view.id}`);
      const source = join(rawDirectory, `${view.id}.png`);
      // Width from IHDR; the Python post-step validates the complete PNG.
      const width = readFileSync(source).readUInt32BE(16);
      const labels = boundaryLabels(view, theme);
      const page = await browser.newPage({ viewport: { width, height: 1024 }, deviceScaleFactor: 1 });
      const strip = join(temporary, `${view.id}-key.png`);
      try {
        await page.setContent(keyHtml(labels, theme));
        await page.evaluate(() => document.fonts.ready);
        await page.locator('main').screenshot({ path: strip, omitBackground: false, animations: 'disabled' });
      } finally {
        await page.close();
      }
      const destination = join(output, `${view.id}.png`);
      run('python3', [python, source, destination, '--theme', themePath, '--append', strip]);
      // Independent re-read after the post-step. Never report unchecked output.
      run('python3', [python, destination, '--check']);
      console.log(`${view.id}: generated key in appended strip; boundaries=${JSON.stringify(labels)}`);
    }
    console.log(`Review PNGs: ${output}`);
  } finally {
    await browser?.close();
    rmSync(temporary, { recursive: true, force: true });
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await main();
}
