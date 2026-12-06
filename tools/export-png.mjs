#!/usr/bin/env node
/** Official review export: LikeC4 PNG + separate generated key + opaque canvas.
 * Uses only LikeC4's existing Playwright dependency and Python's standard library.
 * Usage:
 *   bun run export:png [output-directory] [--workspace DIR] [--source PATH]
 *          [--project NAME] [--theme THEME_MAP] [--view VIEW_ID ...]
 *   node tools/export-png.mjs --source <dir> --scheme dark|light [--views 'target_*,diff_*'] [output-directory]
 * Defaults export every view of the fictional example in dark with the generated
 * theme and the example customization. The showcase build passes a fetched
 * product checkout as --workspace, so LikeC4 picks up that product's own app
 * config and customization.
 * With --scheme, PNGs are named <view>-<scheme>.png, drawn with the proposal
 * renderer bound to that scheme's theme map, keyed and flattened onto its canvas.
 * Light uses a temporary project that extends the generated light config and
 * links the project's .c4 sources, so no light project joins root discovery.
 */
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, relative, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { keyRows } from './proposal-renderer/diff-notation.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const themePath = join(root, 'themes/demerzel/theme-map.json');
const schemes = {
  dark: { map: themePath, config: join(root, 'themes/demerzel/likec4.config.json'),
    customization: join(root, 'tools/proposal-renderer/dark.tsx') },
  light: { map: join(root, 'themes/demerzel/theme-map-light.json'),
    config: join(root, 'themes/demerzel/light/likec4.config.json'),
    customization: join(root, 'tools/proposal-renderer/light.tsx') },
};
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

function sampleHtml(cue, themeConfig) {
  const diff = themeConfig.diff;
  const kind = themeConfig.elements.container;
  const inner = cue === 'ring'
    ? `<span class="cue" style="inset:${diff.ring.inset}px;border:${diff.ring.width}px ${diff.ring.style} ${escapeHtml(kind.stroke.hex)}"></span>`
    : cue === 'removed'
      ? `<span class="cue" style="inset:0;outline:${diff.removedOutline.width}px ${diff.removedOutline.style} ${escapeHtml(diff.removedOutline.hex)};outline-offset:3px;background:repeating-linear-gradient(135deg, color-mix(in srgb, ${escapeHtml(themeConfig.canvas.hex)} 40%, transparent) 0 4px, transparent 4px 12px)"></span>`
      : '';
  return `<span class="mark-sample" style="background:${escapeHtml(kind.fill.hex)};border:1px solid ${escapeHtml(kind.stroke.hex)}">${inner}</span>`;
}

export function proposalKeyHtml(viewId, themeConfig = defaultTheme()) {
  const rows = keyRows(viewId, themeConfig.diff);
  if (!rows.length) return '';
  const diff = themeConfig.diff;
  const badge = text => text ? `<span class="badge" style="background:${escapeHtml(diff.badgeFill.hex)};color:${escapeHtml(diff.badgeText.hex)};border:1px solid ${escapeHtml(diff.badgeBorder.hex)}">${escapeHtml(text)}</span>` : '';
  return `<h2>Proposal marks</h2>${rows.map(row => `
    <div class="entry mark" data-mark="${escapeHtml(row.key)}">
      ${sampleHtml(row.cue, themeConfig)}${badge(row.badge)}<span>${escapeHtml(row.text)}</span>
    </div>`).join('')}`;
}

export function keyHtml(labelsOrHasBoundary, themeConfig = defaultTheme(), viewId = '') {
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
      .mark-sample { position: relative; display: block; width: 140px; height: 56px; flex-shrink: 0; border-radius: 6px; }
      .mark-sample .cue { position: absolute; border-radius: 4px; }
      .badge { flex-shrink: 0; padding: 6px 12px; border-radius: 4px; font-size: 24px; font-weight: 600; white-space: nowrap; }
      .mark { margin-top: 12px; }
      .mark + h2, h2 + .mark { margin-top: 12px; }
      h2 ~ h2 { margin-top: 24px; }
    </style><main>${boundary}<h2>Relationship key</h2>${relationships}${proposalKeyHtml(viewId, themeConfig)}</main></html>`;
}

const usage = 'Usage: bun run export:png [output-directory] [--workspace DIR] [--source PATH] '
  + '[--project NAME] [--theme THEME_MAP] [--view VIEW_ID ...] [--scheme dark|light] [--views a*,b*]';

export function parseArgs(argv) {
  const options = { output: undefined, workspace: root, source: 'examples/standard-theme',
    project: undefined, theme: undefined, views: [], scheme: undefined, viewPatterns: [] };
  const valued = { '--workspace': 'workspace', '--source': 'source', '--project': 'project',
    '--theme': 'theme', '--scheme': 'scheme' };
  const seen = new Set();
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    // A repeated option would silently replace the first. Only --view repeats;
    // --views takes one comma-separated list.
    if (arg !== '--view' && arg.startsWith('--')) {
      if (seen.has(arg)) throw new Error(`${arg} given twice`);
      seen.add(arg);
    }
    if (arg === '--view') {
      const id = argv[++i];
      if (!id || !/^[a-zA-Z0-9_-]+$/.test(id)) throw new Error(`--view needs a stable view ID, got ${id}`);
      options.views.push(id);
    } else if (arg === '--views') {
      const value = argv[++i];
      if (!value) throw new Error(`${arg} needs a value`);
      options.viewPatterns = value.split(',').filter(Boolean);
    } else if (valued[arg]) {
      const value = argv[++i];
      if (!value) throw new Error(`${arg} needs a value`);
      options[valued[arg]] = value;
    } else if (!arg.startsWith('--') && options.output === undefined) {
      options.output = arg;
    } else {
      throw new Error(`Unknown argument ${arg}. ${usage}`);
    }
  }
  if (options.scheme && !schemes[options.scheme]) throw new Error(`Unknown scheme ${options.scheme}`);
  // The scheme fixes the theme map and the renderer; light renders a temporary
  // project, so a LikeC4 project name could not select it.
  if (options.scheme && (options.theme || options.project)) {
    throw new Error('--scheme sets the theme map and the project; drop --theme and --project');
  }
  options.workspace = resolve(options.workspace);
  options.theme = resolve(options.theme ?? schemes[options.scheme ?? 'dark'].map);
  options.output = resolve(options.output ?? join(root, '.generated/png'));
  return options;
}

export function matchesViews(viewId, patterns) {
  if (!patterns.length) return true;
  return patterns.some(pattern => new RegExp(
    `^${pattern.split('*').map(part => part.replace(/[.+?^${}()|[\]\\]/g, '\\$&')).join('.*')}$`).test(viewId));
}

function c4Sources(directory, base = directory, found = []) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory() && entry.name !== 'node_modules') c4Sources(path, base, found);
    else if (entry.name.endsWith('.c4')) found.push(relative(base, path));
  }
  return found;
}

/** Project directory LikeC4 renders for this scheme. Dark renders the project
 * itself; light links its sources into a temporary project on the light config. */
function schemeProject(projectPath, scheme, temporary) {
  if (scheme === 'dark') return projectPath;
  const project = join(temporary, 'project');
  mkdirSync(project);
  writeFileSync(join(project, 'likec4.config.json'), JSON.stringify({
    name: `review-${scheme}`, extends: schemes[scheme].config }));
  for (const source of c4Sources(projectPath)) {
    mkdirSync(dirname(join(project, source)), { recursive: true });
    symlinkSync(realpathSync(join(projectPath, source)), join(project, source));
  }
  return project;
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
  const { output, workspace, source, project, views: wanted = [], viewPatterns = [], scheme } = options;
  const mapPath = options.theme ?? schemes[scheme ?? 'dark'].map;
  const theme = mapPath === themePath ? defaultTheme() : JSON.parse(readFileSync(mapPath, 'utf8'));
  const projectArgs = project ? ['--project', project] : [];
  const filterArgs = [...wanted, ...viewPatterns].flatMap(filter => ['--filter', filter]);
  // Without --scheme the workspace app config supplies the customization.
  const rendering = scheme
    ? ['--customization', schemes[scheme].customization, '--no-app-config']
    : [];
  const temporary = mkdtempSync(join(tmpdir(), 'architecture-review-'));
  let browser;
  const written = [];
  try {
    const target = scheme ? schemeProject(resolve(workspace, source), scheme, temporary) : source;
    const modelPath = join(temporary, 'model.json');
    const rawDirectory = join(temporary, 'raw');
    run(process.execPath, [likec4, 'export', 'json', target, ...projectArgs,
      '--pretty', '--skip-layout', '-o', modelPath], workspace);
    run(process.execPath, [likec4, 'export', 'png', target, ...projectArgs, ...rendering, ...filterArgs,
      `--${scheme ?? 'dark'}`, '--notation', '--notation-text', 'full', '--flat', '-o', rawDirectory], workspace);
    const data = JSON.parse(readFileSync(modelPath, 'utf8'));
    const models = Array.isArray(data) ? data : [data];
    const all = models.flatMap(model => Object.values(model.views)).filter(view => view.nodes.length);
    for (const id of wanted) {
      if (!all.some(view => view.id === id)) throw new Error(`Unknown or empty view: ${id}`);
    }
    const selected = view => (!wanted.length && !viewPatterns.length) || wanted.includes(view.id)
      || (viewPatterns.length > 0 && matchesViews(view.id, viewPatterns));
    const views = all.filter(selected);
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
        await page.setContent(keyHtml(labels, theme, view.id));
        await page.evaluate(() => document.fonts.ready);
        await page.locator('main').screenshot({ path: strip, omitBackground: false, animations: 'disabled' });
      } finally {
        await page.close();
      }
      const name = scheme ? `${view.id}-${scheme}.png` : `${view.id}.png`;
      const destination = join(output, name);
      run('python3', [python, raw, destination, '--theme', mapPath, '--append', strip]);
      // Independent re-read after the post-step. Never report unchecked output.
      run('python3', [python, destination, '--check']);
      // diagramHeight: rows of the LikeC4 image above the appended key strip.
      written.push({ id: view.id, path: destination, boundaries: labels, diagramHeight });
      console.log(`${name}: generated key in appended strip; boundaries=${JSON.stringify(labels)}`);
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
