#!/usr/bin/env node
/** Official review export: LikeC4 PNG + separate generated key + opaque canvas.
 * Uses only LikeC4's existing Playwright dependency and Python's standard library.
 * Usage: bun run export:png [output-directory] [--workspace DIR] [--source PATH]
 *          [--project NAME] [--theme THEME_MAP] [--view VIEW_ID ...]
 * Defaults export every view of the fictional example with the generated theme.
 * The showcase build passes a fetched product checkout as --workspace, so LikeC4
 * picks up that product's own app config and customization.
 */
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const themePath = join(root, 'themes/demerzel/theme-map.json');
const fontsPath = join(root, 'node_modules/likec4/__app__/src/fonts.css');
const likec4 = join(root, 'node_modules/likec4/bin/likec4.mjs');
const python = join(root, 'tools/flatten-png-background.py');

let cachedTheme;
let cachedFonts;

function defaultTheme() {
  return cachedTheme ??= JSON.parse(readFileSync(themePath, 'utf8'));
}

function defaultFonts() {
  return cachedFonts ??= readFileSync(fontsPath, 'utf8');
}

function run(command, args, cwd = root) {
  const result = spawnSync(command, args, { cwd, stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`${command} failed: ${result.signal ?? result.status}`);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
}

export function boundaryLabels(view, themeConfig = defaultTheme()) {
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

export function keyHtml(labelsOrHasBoundary, themeConfig = defaultTheme()) {
  const fonts = defaultFonts();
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

export function parseArgs(argv) {
  const options = { output: undefined, workspace: root, source: 'examples/standard-theme',
    project: undefined, theme: themePath, views: [] };
  const valued = { '--workspace': 'workspace', '--source': 'source', '--project': 'project', '--theme': 'theme' };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--view') {
      const id = argv[++i];
      if (!id || !/^[a-zA-Z0-9_-]+$/.test(id)) throw new Error(`--view needs a stable view ID, got ${id}`);
      options.views.push(id);
    } else if (valued[arg]) {
      const value = argv[++i];
      if (!value) throw new Error(`${arg} needs a value`);
      options[valued[arg]] = value;
    } else if (!arg.startsWith('--') && options.output === undefined) {
      options.output = arg;
    } else {
      throw new Error(`Unknown argument ${arg}. Usage: bun run export:png [output-directory] [--workspace DIR] [--source PATH] [--project NAME] [--theme THEME_MAP] [--view VIEW_ID ...]`);
    }
  }
  options.workspace = resolve(options.workspace);
  options.theme = resolve(options.theme);
  options.output = resolve(options.output ?? join(root, '.generated/png'));
  return options;
}

function findPng(directory, id) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) {
      const found = findPng(path, id);
      if (found) return found;
    } else if (entry.name === `${id}.png`) {
      return path;
    }
  }
  return undefined;
}

export async function exportReviewPngs(options) {
  const { output, workspace, source, project, views: wanted } = options;
  const theme = options.theme === themePath ? defaultTheme() : JSON.parse(readFileSync(options.theme, 'utf8'));
  const projectArgs = project ? ['--project', project] : [];
  const filterArgs = wanted.flatMap(id => ['--filter', id]);
  const temporary = mkdtempSync(join(tmpdir(), 'architecture-review-'));
  let browser;
  const written = [];
  try {
    const modelPath = join(temporary, 'model.json');
    const rawDirectory = join(temporary, 'raw');
    run(process.execPath, [likec4, 'export', 'json', source, ...projectArgs,
      '--pretty', '--skip-layout', '-o', modelPath], workspace);
    run(process.execPath, [likec4, 'export', 'png', source, ...projectArgs, ...filterArgs,
      '--dark', '--notation', '--notation-text', 'full', '--flat', '-o', rawDirectory], workspace);
    const data = JSON.parse(readFileSync(modelPath, 'utf8'));
    const models = Array.isArray(data) ? data : [data];
    const all = models.flatMap(model => Object.values(model.views)).filter(view => view.nodes.length);
    for (const id of wanted) {
      if (!all.some(view => view.id === id)) throw new Error(`Unknown or empty view: ${id}`);
    }
    const views = wanted.length ? all.filter(view => wanted.includes(view.id)) : all;
    if (!views.length) throw new Error('No views exported');
    mkdirSync(output, { recursive: true });
    browser = await chromium.launch({ headless: true });
    for (const view of views) {
      if (!/^[a-zA-Z0-9_-]+$/.test(view.id)) throw new Error(`Unsupported view filename: ${view.id}`);
      const raw = findPng(rawDirectory, view.id);
      if (!raw) throw new Error(`LikeC4 did not export ${view.id}.png`);
      // Width from IHDR; the Python post-step validates the complete PNG.
      const header = readFileSync(raw);
      const width = header.readUInt32BE(16);
      const diagramHeight = header.readUInt32BE(20);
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
      run('python3', [python, raw, destination, '--theme', options.theme, '--append', strip]);
      // Independent re-read after the post-step. Never report unchecked output.
      run('python3', [python, destination, '--check']);
      // diagramHeight: rows of the LikeC4 image above the appended key strip.
      written.push({ id: view.id, path: destination, boundaries: labels, diagramHeight });
      console.log(`${view.id}: generated key in appended strip; boundaries=${JSON.stringify(labels)}`);
    }
    console.log(`Review PNGs: ${output}`);
    return written;
  } finally {
    await browser?.close();
    rmSync(temporary, { recursive: true, force: true });
  }
}

async function main() {
  await exportReviewPngs(parseArgs(process.argv.slice(2)));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await main();
}
