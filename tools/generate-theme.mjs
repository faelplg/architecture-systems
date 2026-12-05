#!/usr/bin/env node
/**
 * Generate a LikeC4 theme from Demerzel token CSS.
 *
 * Source of truth is token names (and the mapping below), not hardcoded hex.
 * Hex values are resolved at generation time and written only to generated
 * artifacts. Re-run this script when tokens change.
 *
 * Pending primitive: --dz-crimson is still the older primitive on design-systems main
 * (2026-12-04). The failed-protan proposal lifts it to #F34A5E. This
 * generator applies that override by default so any future use of
 * --dz-state-failed / --dz-exit-refused in diagrams is measured against
 * the intended value. Pass --current-crimson to resolve the file as-is.
 *
 * Docs used to shape the output:
 *   https://likec4.dev/config/          (styles.theme.colors detailed fill/stroke/hiContrast/loContrast, relationship line/label/labelBg)
 *   https://likec4.dev/dsl/specification/ (custom colors, element/relationship kinds, notation)
 *   https://likec4.dev/dsl/styling/      (shapes, line styles, arrow heads)
 *   https://likec4.dev/dsl/views/notations/ (legend / key)
 *
 * Usage:
 *   node generate-theme.mjs
 *   node generate-theme.mjs --tokens /path/to/tokens.css --out ./generated
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));

const PENDING_CRIMSON = '#F34A5E';
const DEFAULT_TOKENS = resolve(here, '../tokens/demerzel/tokens.css');
const DEFAULT_OUT = resolve(here, '../themes/demerzel');

function parseArgs(argv) {
  const args = { tokens: DEFAULT_TOKENS, out: DEFAULT_OUT, currentCrimson: false };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--tokens') args.tokens = argv[++i];
    else if (argv[i] === '--out') args.out = argv[++i];
    else if (argv[i] === '--current-crimson') args.currentCrimson = true;
    else throw new Error(`Unknown argument: ${argv[i]}`);
    if (!args.tokens || !args.out) throw new Error('Expected a path after --tokens or --out');
  }
  return args;
}

function parseDeclarations(css) {
  const raw = new Map();
  const re = /--(dz-[\w-]+)\s*:\s*([^;]+);/g;
  let m;
  while ((m = re.exec(css))) raw.set(m[1], m[2].trim());
  return raw;
}

function resolveToken(name, raw, overrides, seen = new Set()) {
  if (seen.has(name)) throw new Error(`Cycle resolving --${name}`);
  seen.add(name);
  if (overrides.has(name)) return normalizeHex(overrides.get(name));
  const val = raw.get(name);
  if (!val) throw new Error(`Unknown token --${name}`);
  if (val.startsWith('#')) return normalizeHex(val);
  const ref = val.match(/^var\(--([\w-]+)\)$/);
  if (ref) return resolveToken(ref[1], raw, overrides, seen);
  throw new Error(`Cannot resolve --${name}: ${val}`);
}

function normalizeHex(h) {
  h = h.trim().toUpperCase();
  if (/^#[0-9A-F]{6}$/.test(h)) return h;
  if (/^#[0-9A-F]{3}$/.test(h)) {
    return `#${h[1]}${h[1]}${h[2]}${h[2]}${h[3]}${h[3]}`;
  }
  throw new Error(`Unsupported color: ${h}`);
}

function tok(tokenName, raw, overrides) {
  const name = tokenName.replace(/^--/, '');
  return { token: `--${name}`, hex: resolveToken(name, raw, overrides) };
}

/**
 * Kind mapping. Shapes and line styles carry meaning; color is secondary
 * (WCAG 1.4.1). Fills are mid/light tokens that pass 3:1 on --dz-bg and
 * take --dz-abyss (and --dz-deep where noted) at 4.5:1, including
 * protanopia and deuteranopia. Queue descriptions use --dz-abyss because
 * --dz-deep on --dz-violet fails 4.5:1 under protanopia (measured).
 */
function buildMap(raw, overrides, sourceTokens) {
  const abyss = tok('--dz-abyss', raw, overrides);
  const deep = tok('--dz-deep', raw, overrides);
  const bg = tok('--dz-bg', raw, overrides);
  const raised = tok('--dz-bg-raised', raw, overrides);
  const surface = tok('--dz-surface', raw, overrides);
  const text = tok('--dz-text', raw, overrides);
  const muted = tok('--dz-text-muted', raw, overrides);
  const accent = tok('--dz-accent', raw, overrides);
  const steel = tok('--dz-steel', raw, overrides);
  const dominion2 = tok('--dz-dominion-2', raw, overrides);
  const dominion3 = tok('--dz-dominion-3', raw, overrides);
  const dominion4 = tok('--dz-dominion-4', raw, overrides);
  const graphite5 = tok('--dz-graphite-5', raw, overrides);
  const violet = tok('--dz-violet', raw, overrides);
  const radiant2 = tok('--dz-radiant-2', raw, overrides);
  const radiant3 = tok('--dz-radiant-3', raw, overrides);

  const darkText = { hi: abyss, lo: deep };
  const violetText = { hi: abyss, lo: abyss };

  return {
    meta: {
      sourceTokens,
      theme: 'dark',
      pendingCrimsonApplied: overrides.has('dz-crimson'),
      pendingCrimson: PENDING_CRIMSON,
    },
    canvas: bg,
    legendPanel: raised,
    legendText: text,
    legendMuted: muted,
    surfaces: { bg, raised, surface },
    elements: {
      person: {
        fill: steel,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'person',
        border: 'solid',
        notation: 'Person - human actor',
      },
      system: {
        fill: dominion3,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'rectangle',
        border: 'solid',
        notation: 'System of interest',
      },
      'external-system': {
        fill: graphite5,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'rectangle',
        border: 'dashed',
        notation: 'External system (dashed outline)',
      },
      container: {
        fill: dominion2,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'rectangle',
        border: 'solid',
        notation: 'Container',
        shapeNotations: { rectangle: 'Container', browser: 'Container (web app)' },
      },
      component: {
        fill: dominion4,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'component',
        border: 'solid',
        notation: 'Component',
      },
      datastore: {
        fill: radiant3,
        stroke: abyss,
        hiContrast: darkText.hi,
        loContrast: darkText.lo,
        shape: 'storage',
        border: 'solid',
        notation: 'Datastore (cylinder)',
      },
      queue: {
        fill: violet,
        stroke: abyss,
        hiContrast: violetText.hi,
        loContrast: violetText.lo,
        shape: 'queue',
        border: 'solid',
        notation: 'Queue (pipe)',
      },
    },
    relationships: {
      sync: {
        line: accent,
        label: text,
        labelBg: bg,
        lineStyle: 'solid',
        arrow: 'normal',
        notation: 'Synchronous call',
      },
      async: {
        line: steel,
        label: text,
        labelBg: bg,
        lineStyle: 'dotted',
        arrow: 'open',
        notation: 'Asynchronous message',
      },
      'data-flow': {
        line: radiant2,
        label: text,
        labelBg: bg,
        lineStyle: 'dashed',
        arrow: 'crow',
        notation: 'Data flow',
      },
    },
    group: {
      color: 'boundary',
      border: 'dashed',
      opacity: 15,
      stroke: steel,
      notation: 'System boundary (dashed group)',
      containerNotation: 'Container boundary (dashed group)',
    },
  };
}

/**
 * Light scheme on --dz-parchment. Token names only: hex values are resolved
 * from the snapshot, never written here. The dark kind fills fail 3:1 on
 * parchment, so each kind is remapped to a token that passes as a fill, keeping
 * the dark map's families where one passes (Dominion for system and container,
 * Radiant for datastore, violet for queue, graphite for people and externals).
 * Kind names, shapes, borders, line styles and notation stay identical.
 */
const LIGHT_SCHEME = {
  canvas: 'dz-parchment',
  legendPanel: 'dz-radiant-4',
  legendText: 'dz-abyss',
  legendMuted: 'dz-graphite-2',
  surfaces: { bg: 'dz-parchment', raised: 'dz-radiant-4', surface: 'dz-dominion-4' },
  elements: {
    person: { fill: 'dz-graphite-3', stroke: 'dz-dominion-4', hiContrast: 'dz-dominion-4', loContrast: 'dz-dominion-4' },
    system: { fill: 'dz-deep', stroke: 'dz-dominion-4', hiContrast: 'dz-dominion-4', loContrast: 'dz-dominion-4' },
    'external-system': { fill: 'dz-graphite-2', stroke: 'dz-dominion-4', hiContrast: 'dz-dominion-4', loContrast: 'dz-dominion-4' },
    container: { fill: 'dz-dominion-1', stroke: 'dz-dominion-4', hiContrast: 'dz-dominion-4', loContrast: 'dz-dominion-4' },
    component: { fill: 'dz-graphite-1', stroke: 'dz-dominion-4', hiContrast: 'dz-dominion-4', loContrast: 'dz-dominion-4' },
    datastore: { fill: 'dz-radiant-1', stroke: 'dz-radiant-4', hiContrast: 'dz-radiant-4', loContrast: 'dz-radiant-4' },
    queue: { fill: 'dz-violet', stroke: 'dz-abyss', hiContrast: 'dz-abyss', loContrast: 'dz-abyss' },
  },
  relationships: {
    sync: { line: 'dz-dominion-1', label: 'dz-abyss', labelBg: 'dz-parchment' },
    async: { line: 'dz-graphite-3', label: 'dz-abyss', labelBg: 'dz-parchment' },
    'data-flow': { line: 'dz-radiant-1', label: 'dz-abyss', labelBg: 'dz-parchment' },
  },
  groupStroke: 'dz-graphite-2',
};

function buildLightMap(dark, raw, overrides) {
  const t = name => {
    if (!/^dz-[\w-]+$/.test(name)) throw new Error(`Light scheme must name a token, got ${name}`);
    return tok(`--${name}`, raw, overrides);
  };
  const map = structuredClone(dark);
  map.meta.theme = 'light';
  map.canvas = t(LIGHT_SCHEME.canvas);
  map.legendPanel = t(LIGHT_SCHEME.legendPanel);
  map.legendText = t(LIGHT_SCHEME.legendText);
  map.legendMuted = t(LIGHT_SCHEME.legendMuted);
  map.surfaces = Object.fromEntries(
    Object.entries(LIGHT_SCHEME.surfaces).map(([key, name]) => [key, t(name)]));
  for (const [kind, el] of Object.entries(map.elements)) {
    const scheme = LIGHT_SCHEME.elements[kind];
    if (!scheme) throw new Error(`Light scheme has no entry for element kind ${kind}`);
    for (const key of ['fill', 'stroke', 'hiContrast', 'loContrast']) el[key] = t(scheme[key]);
  }
  for (const [kind, rel] of Object.entries(map.relationships)) {
    const scheme = LIGHT_SCHEME.relationships[kind];
    if (!scheme) throw new Error(`Light scheme has no entry for relationship kind ${kind}`);
    for (const key of ['line', 'label', 'labelBg']) rel[key] = t(scheme[key]);
  }
  map.group.stroke = t(LIGHT_SCHEME.groupStroke);
  return map;
}

/**
 * Proposal and diff marks (Cdo Part 5). Every colour is derived from roles the
 * contrast script already measures, so no new colour choice exists here:
 * - the inner ring of a New or Proposed element uses that element kind's own
 *   stroke (measured as "stroke vs fill");
 * - the dashed Removed outline uses the group boundary stroke (measured
 *   against the canvas);
 * - the badge fill is the canvas and its text and border are the legend text,
 *   so a badge separates from any kind fill as much as that fill does from the
 *   canvas.
 * Words and label formats live here so the renderer, the key strip, the text
 * alternative and the checks share one source.
 */
function addDiffBlock(map) {
  map.diff = {
    ring: { source: 'element stroke', width: 3, inset: 3, style: 'solid' },
    removedOutline: { ...map.group.stroke, style: 'dashed', width: 2 },
    badgeFill: { ...map.canvas },
    badgeText: { ...map.legendText },
    badgeBorder: { ...map.legendText },
    words: {
      unchanged: 'Unchanged',
      proposed: 'Proposed',
      new: 'New',
      removed: 'Removed',
      changed: 'Changed',
    },
    formats: {
      badge: '{word} · {adr}',
      targetBadge: '{word}',
      diffLabel: '{word} · {adr}: {text}',
      targetLabel: '{word}: {text}',
    },
    notation: {
      unchanged: 'Unchanged: kind outline only, no badge and no label prefix',
      proposed: 'Proposed: solid inner ring and badge "Proposed"; relation labels start with "Proposed:"',
      new: 'New: solid inner ring and badge "New · ADR-nnnn"; relation labels start with "New · ADR-nnnn:"',
      removed: 'Removed: dashed outline, hatched fill, struck-through title and badge "Removed · ADR-nnnn"; relation labels start with "Removed · ADR-nnnn:"',
      changed: 'Changed: kind outline only, badge "Changed · ADR-nnnn" and a was → becomes line; relation labels start with "Changed · ADR-nnnn:"',
    },
  };
}

// Text samples and labels are derived from the same DSL style/arrow mapping.
function addRelationshipKeys(map) {
  const lines = { solid: '────', dotted: '····', dashed: '----' };
  const arrows = {
    normal: { sample: '▶', label: 'filled arrow' },
    open: { sample: '▷', label: 'open arrow' },
    crow: { sample: '<', label: 'crow arrow' },
  };
  for (const rel of Object.values(map.relationships)) {
    if (!lines[rel.lineStyle] || !arrows[rel.arrow]) {
      throw new Error(`Unsupported key style: ${rel.lineStyle}/${rel.arrow}`);
    }
    rel.sample = lines[rel.lineStyle] + arrows[rel.arrow].sample;
    rel.notation += ` (${rel.lineStyle}, ${arrows[rel.arrow].label})`;
  }
}

function relationshipKeyMarkdown(map) {
  const rows = Object.entries(map.relationships).map(([kind, rel]) =>
    `| \`${kind}\` | \`${rel.sample}\` ${rel.lineStyle} | \`${rel.arrow}\` | ${rel.notation} |`);
  return [
    '<!-- Generated by tools/generate-theme.mjs. Do not edit. -->', '',
    '# Relationship key', '',
    '| Kind | Line sample | Arrow | Notation |',
    '| --- | --- | --- | --- |', ...rows, '',
  ].join('\n');
}

function toLikeC4Colors(map) {
  const colors = {};
  for (const [name, el] of Object.entries(map.elements)) {
    const relFallback = map.relationships.sync;
    colors[name] = {
      elements: {
        fill: el.fill.hex,
        stroke: el.stroke.hex,
        hiContrast: el.hiContrast.hex,
        loContrast: el.loContrast.hex,
      },
      relationships: {
        line: relFallback.line.hex,
        label: relFallback.label.hex,
        labelBg: relFallback.labelBg.hex,
      },
    };
  }
  for (const [name, rel] of Object.entries(map.relationships)) {
    colors[name] = {
      elements: {
        fill: rel.line.hex,
        stroke: map.canvas.hex,
        hiContrast: rel.labelBg.hex,
        loContrast: rel.label.hex,
      },
      relationships: {
        line: rel.line.hex,
        label: rel.label.hex,
        labelBg: rel.labelBg.hex,
      },
    };
  }
  colors.boundary = {
    elements: { fill: map.group.stroke.hex, stroke: map.group.stroke.hex,
      hiContrast: map.legendText.hex, loContrast: map.legendMuted.hex },
    relationships: colors.async.relationships,
  };
  return colors;
}

function notationCss(map) {
  const boundary = `[data-likec4-color="${map.group.color}"]`;
  return `/* Generated by tools/generate-theme.mjs. Do not edit.
 * LikeC4 1.61.1: export notation is a sibling of the diagram. This stylesheet
 * is loaded globally, and inline inside the preview's shadow root.
 */
${boundary} .likec4-element-shape--shapetype_html {
  border: 2px ${map.group.border} ${map.group.stroke.hex} !important;
  background: color-mix(in srgb, ${map.group.stroke.hex} ${map.group.opacity}%, transparent) !important;
  box-shadow: none !important;
}
/* ExportNotationItem: second column contains the kind-chip row, then title. */
[data-testid="export-notation"] ${boundary} > :nth-child(2) > :first-child {
  display: none !important;
}
/* Interactive notation uses Mantine badges for the same kind chips. */
${boundary} .mantine-Badge-root {
  display: none !important;
}
`;
}

function toConfig(map, name = 'demerzel-theme', title = 'Demerzel generated theme') {
  return {
    $schema: 'https://likec4.dev/schemas/config.json',
    name,
    title,
    styles: {
      theme: { colors: toLikeC4Colors(map) },
      defaults: {
        color: 'system',
        size: 'md',
        border: 'solid',
        opacity: 100,
        group: { color: 'boundary', opacity: map.group.opacity, border: 'dashed' },
        relationship: { color: 'sync', line: 'solid', arrow: 'normal' },
        view: { routing: 'ortho' },
      },
    },
  };
}

function toSpecificationC4(map) {
  const colorLines = Object.entries(map.elements)
    .map(([name, el]) => `  color ${name} ${el.fill.hex}`)
    .join('\n');
  const relColorLines = Object.entries(map.relationships)
    .map(([name, rel]) => `  color ${name} ${rel.line.hex}`)
    .join('\n');

  const elBlocks = Object.entries(map.elements)
    .map(([name, el]) => {
      const border = el.border === 'dashed' ? '\n      border dashed' : '';
      return `  element ${name} {
    notation '${el.notation}'
    style {
      shape ${el.shape}
      color ${name}
      opacity 100%${border}
    }
  }`;
    })
    .join('\n\n');

  const relBlocks = Object.entries(map.relationships)
    .map(
      ([name, rel]) => `  relationship ${name} {
    notation '${rel.notation}'
    line ${rel.lineStyle}
    color ${name}
    head ${rel.arrow}
  }`,
    )
    .join('\n\n');

  return `// Generated by generate-theme.mjs - do not hand-edit hex values.
// Kind names, shapes and line styles are the standard; colors come from
// Demerzel tokens via the generator. Prefer likec4.config.json detailed
// theme overrides over the base hex declared here (LikeC4 would otherwise
// auto-derive text colors, which may fail contrast).
// https://likec4.dev/dsl/specification/
// https://likec4.dev/dsl/styling/
// https://likec4.dev/dsl/views/notations/

specification {
${colorLines}
${relColorLines}
  color boundary ${map.group.stroke.hex}

${elBlocks}

${relBlocks}
}
`;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const css = readFileSync(args.tokens, 'utf8');
  const raw = parseDeclarations(css);
  const overrides = new Map();
  if (!args.currentCrimson) overrides.set('dz-crimson', PENDING_CRIMSON);
  const inputPath = resolve(args.tokens);
  const repositoryPath = relative(resolve(here, '..'), inputPath).split(sep).join('/');
  const sourceTokens = repositoryPath.startsWith('../') ? inputPath : repositoryPath;
  const map = buildMap(raw, overrides, sourceTokens);
  addRelationshipKeys(map);
  const light = buildLightMap(map, raw, overrides);
  addDiffBlock(map);
  addDiffBlock(light);
  const lightOut = resolve(args.out, 'light');
  mkdirSync(lightOut, { recursive: true });

  const out = {
    mapPath: resolve(args.out, 'theme-map.json'),
    configPath: resolve(args.out, 'likec4.config.json'),
    specPath: resolve(args.out, 'specification.c4'),
    keyPath: resolve(args.out, 'relationship-key.md'),
    notationPath: resolve(args.out, 'notation.css'),
    lightMapPath: resolve(args.out, 'theme-map-light.json'),
    lightConfigPath: resolve(lightOut, 'likec4.config.json'),
    lightNotationPath: resolve(lightOut, 'notation.css'),
  };

  writeFileSync(out.mapPath, JSON.stringify(map, null, 2) + '\n');
  writeFileSync(out.configPath, JSON.stringify(toConfig(map), null, 2) + '\n');
  writeFileSync(out.specPath, toSpecificationC4(map));
  writeFileSync(out.keyPath, relationshipKeyMarkdown(map));
  writeFileSync(out.notationPath, notationCss(map));
  // The light config has no sources: LikeC4 loads it as an `extends` target
  // only, so it adds no project to root discovery or export.
  writeFileSync(out.lightMapPath, JSON.stringify(light, null, 2) + '\n');
  writeFileSync(out.lightConfigPath, JSON.stringify(
    toConfig(light, 'demerzel-theme-light', 'Demerzel generated theme (light)'), null, 2) + '\n');
  writeFileSync(out.lightNotationPath, notationCss(light));

  console.log(JSON.stringify({
    tokens: args.tokens,
    pendingCrimsonApplied: overrides.has('dz-crimson'),
    out,
    canvas: { dark: map.canvas, light: light.canvas },
    elementFills: Object.fromEntries(
      Object.entries(map.elements).map(([k, v]) => [k, { dark: v.fill, light: light.elements[k].fill }]),
    ),
  }, null, 2));
}

main();
