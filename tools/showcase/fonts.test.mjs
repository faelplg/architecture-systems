import { test } from 'node:test';
import assert from 'node:assert/strict';
import { appendFileSync, copyFileSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { copyFonts, fontFaceFailures, fontFaces, readManifest } from './fonts.mjs';

const here = dirname(fileURLToPath(import.meta.url));

/** A throwaway site with the real stylesheet and the vendored fonts, as the build lays them out. */
function tempSite() {
  const siteDir = mkdtempSync(join(tmpdir(), 'showcase-fonts-'));
  mkdirSync(join(siteDir, 'assets'), { recursive: true });
  copyFonts(join(siteDir, 'assets'));
  const cssPath = join(siteDir, 'assets', 'site.css');
  copyFileSync(join(here, 'assets', 'site.css'), cssPath);
  return { siteDir, cssPath, manifest: readManifest() };
}

function withSite(fn) {
  const site = tempSite();
  try { fn(site); } finally { rmSync(site.siteDir, { recursive: true, force: true }); }
}

test('the stylesheet declares exactly the manifest faces, all swap', () => {
  const faces = fontFaces(readFileSync(join(here, 'assets', 'site.css'), 'utf8'));
  const names = faces.map(face => `${face.family}/${face.style}/${face.weight}`).sort();
  assert.deepEqual(names, [
    'Instrument Sans/italic/400', 'Instrument Sans/normal/400', 'Instrument Sans/normal/500',
    'Instrument Sans/normal/600', 'Instrument Sans/normal/700',
    'Instrument Serif/italic/400', 'Instrument Serif/normal/400',
    'JetBrains Mono/normal/400', 'JetBrains Mono/normal/500',
  ]);
  assert.ok(faces.every(face => face.display === 'swap'));
});

test('a site built from the vendored fonts passes', () => {
  withSite(site => assert.deepEqual(fontFaceFailures(site), []));
});

test('a missing woff2 fails', () => {
  withSite(site => {
    const file = join(site.siteDir, 'assets/fonts/instrument-serif/InstrumentSerif-Regular.woff2');
    renameSync(file, `${file}.gone`);
    const problems = fontFaceFailures(site);
    assert.ok(problems.some(problem => /Instrument Serif normal 400: .*InstrumentSerif-Regular\.woff2 does not exist/.test(problem)), problems.join('\n'));
  });
});

test('a src pointing at a file that does not exist fails', () => {
  withSite(site => {
    const css = readFileSync(site.cssPath, 'utf8').replace('JetBrainsMono-Medium.woff2', 'JetBrainsMono-Mediun.woff2');
    writeFileSync(site.cssPath, css);
    const problems = fontFaceFailures(site);
    assert.ok(problems.some(problem => /JetBrainsMono-Mediun\.woff2 does not exist/.test(problem)), problems.join('\n'));
    assert.ok(problems.some(problem => /lists jetbrains-mono\/JetBrainsMono-Medium\.woff2 but no @font-face loads it/.test(problem)));
  });
});

test('a changed woff2 fails its sha256', () => {
  withSite(site => {
    appendFileSync(join(site.siteDir, 'assets/fonts/instrument-sans/InstrumentSans-Bold.woff2'), Buffer.from([0]));
    const problems = fontFaceFailures(site);
    assert.ok(problems.some(problem => /InstrumentSans-Bold\.woff2 sha256 .* does not match/.test(problem)), problems.join('\n'));
  });
});

test('a missing licence fails', () => {
  withSite(site => {
    rmSync(join(site.siteDir, 'assets/fonts/jetbrains-mono/OFL.txt'));
    assert.ok(fontFaceFailures(site).some(problem => /JetBrains Mono: licence .* missing/.test(problem)));
  });
});
