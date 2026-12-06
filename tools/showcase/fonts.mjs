/** Vendored showcase fonts: copy them into the site and check every @font-face.
 * The manifest (assets/fonts/fonts.json) records each woff2 with its upstream
 * URL and sha256. A face whose src is missing, unlisted, or changed fails.
 */
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const FONTS_DIR = join(dirname(fileURLToPath(import.meta.url)), 'assets', 'fonts');

export function readManifest(dir = FONTS_DIR) {
  return JSON.parse(readFileSync(join(dir, 'fonts.json'), 'utf8'));
}

/** Files the site serves: every face plus each family's OFL text (the licence travels with the fonts). */
export function servedFiles(manifest) {
  return manifest.families.flatMap(family => [...family.faces.map(face => face.file), family.licenseFile]);
}

/** Copy the vendored fonts and licences into <assetsDir>/fonts. */
export function copyFonts(assetsDir, dir = FONTS_DIR) {
  for (const file of servedFiles(readManifest(dir))) {
    const target = join(assetsDir, 'fonts', file);
    mkdirSync(dirname(target), { recursive: true });
    copyFileSync(join(dir, file), target);
  }
}

const sha256 = path => createHash('sha256').update(readFileSync(path)).digest('hex');

/** Parse @font-face rules into { family, style, weight, urls }. */
export function fontFaces(css) {
  return [...css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/@font-face\s*{([^}]*)}/g)].map(([, body]) => {
    const value = name => new RegExp(`(?:^|;)\\s*${name}\\s*:\\s*([^;]+)`).exec(body)?.[1].trim();
    return {
      family: value('font-family')?.replace(/^["']|["']$/g, ''),
      style: value('font-style') ?? 'normal',
      weight: Number(value('font-weight') ?? 400),
      display: value('font-display'),
      urls: [...(value('src') ?? '').matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/g)].map(match => match[1]),
    };
  });
}

/**
 * Problems with the @font-face rules of a built stylesheet. Every src url must
 * resolve to a file under siteDir that the manifest lists with the same
 * family, style and weight and whose sha256 matches. Every manifest face must
 * be declared. Returns [] when everything holds.
 */
export function fontFaceFailures({ cssPath, siteDir, manifest }) {
  const problems = [];
  const faces = fontFaces(readFileSync(cssPath, 'utf8'));
  const listed = new Map(manifest.families.flatMap(family =>
    family.faces.map(face => [face.file, { ...face, family: family.family }])));
  const fontsRoot = resolve(siteDir, 'assets', 'fonts');
  const declared = new Set();
  if (!faces.length) problems.push(`${relative(siteDir, cssPath)} declares no @font-face`);
  for (const face of faces) {
    const name = `${face.family} ${face.style} ${face.weight}`;
    if (face.display !== 'swap') problems.push(`${name}: font-display is ${face.display ?? 'unset'}, expected swap`);
    if (face.urls.length !== 1) problems.push(`${name}: expected one url() src, found ${face.urls.length}`);
    for (const url of face.urls) {
      const path = resolve(dirname(cssPath), url);
      const file = relative(fontsRoot, path).split('\\').join('/');
      const entry = listed.get(file);
      if (!existsSync(path)) { problems.push(`${name}: ${url} does not exist in the site`); continue; }
      if (!entry) { problems.push(`${name}: ${url} is not in fonts.json`); continue; }
      if (entry.family !== face.family || entry.style !== face.style || entry.weight !== face.weight) {
        problems.push(`${name}: ${url} is listed as ${entry.family} ${entry.style} ${entry.weight}`);
      }
      const actual = sha256(path);
      if (actual !== entry.sha256) problems.push(`${name}: ${url} sha256 ${actual} does not match fonts.json`);
      declared.add(file);
    }
  }
  for (const file of listed.keys()) {
    if (!declared.has(file)) problems.push(`fonts.json lists ${file} but no @font-face loads it`);
  }
  for (const family of manifest.families) {
    const licence = join(fontsRoot, family.licenseFile);
    if (!existsSync(licence)) problems.push(`${family.family}: licence ${family.licenseFile} is missing from the site`);
    else if (sha256(licence) !== family.licenseSha256) problems.push(`${family.family}: licence sha256 does not match fonts.json`);
  }
  return problems;
}
