#!/usr/bin/env node
/** Accessibility checks on the built site/ (WCAG 2.2 AA budget, decision D3).
 * One Chromium run against a loopback static server:
 *  - axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa) at 375 and 1280 CSS px;
 *  - SC 2.5.8 target size: 24 x 24 CSS px, or the inline / spacing exceptions;
 *  - SC 1.4.10 reflow at 320 CSS px: no page-level horizontal overflow. The story
 *    map, diagram plates and data tables are documented 2D scroll regions.
 *  - Behaviour: the side index is a disclosure, closed at 375 and 768 and open,
 *    sticky and summary-less at 901 and 1280, with the map H1 on the first screen
 *    at 375; plates switch Fit / 50% / 100% with a written current state and
 *    scroll to the diagram content; below 768 the text alternative precedes the plate.
 *  - Fonts: every @font-face src in site/assets/site.css exists and matches the
 *    fonts.json sha256; in the browser every vendored face loads from the site's
 *    /assets/fonts/ URL, and at 1280 the map and landscape H1s have Instrument
 *    Serif's text width, far from the fallback serif's.
 * Usage: bun run test:a11y [--all]   (--all also scans the sibling pages)
 */
import { chromium } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';
import { serve } from './serve.mjs';
import { targetSizeFailures } from './target-size.mjs';
import { fontFaceFailures, readManifest } from './fonts.mjs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'site');
// H1 text width at 1280 CSS px (58px). Map: Cdo measured "Demerzel current
// architecture" at about 587 px in Instrument Serif and about 757 px in the
// Palatino or Georgia class fallback (here: 570 Range, 587 measureText; 760
// with the woff2 blocked). Landscape "Product landscape": 353 px with the face,
// 459 px with the fallback.
const H1_WIDTH = {
  'demerzel/index.html': { min: 560, max: 620 },
  'index.html': { min: 330, max: 380 },
};

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const PAGES = ['index.html', 'demerzel/index.html'];
const EXTRA = ['demerzel/use-cases/index.html', 'decisions/index.html', 'guide/index.html'];
const WIDTHS = [375, 1280];

/** Runs in the page. Collects every visible target for targetSizeFailures(). */
function collectTargets() {
  const selector = 'a[href], button, input, select, textarea, summary, [role="button"], [tabindex]:not([tabindex="-1"])';
  const all = [...document.querySelectorAll(selector)].filter(element => {
    const style = getComputedStyle(element);
    const rect = element.getBoundingClientRect();
    return style.visibility !== 'hidden' && style.display !== 'none' && rect.width > 0 && rect.height > 0
      && !element.closest('[hidden]') && !element.classList.contains('skip-link');
  });
  return all.map(element => {
    const box = element.getBoundingClientRect();
    // Inline exception: a link inside a sentence or other block of text.
    let inline = false;
    if (getComputedStyle(element).display === 'inline') {
      const block = element.parentElement.closest('p, li, td, th, dd, dt, figcaption, blockquote, span, h1, h2, h3, h4, h5, h6');
      inline = Boolean(block && block.textContent.trim().length > element.textContent.trim().length);
    }
    return {
      label: `${element.tagName.toLowerCase()} "${element.textContent.trim().slice(0, 40)}"`,
      rect: { left: box.left, top: box.top + scrollY, right: box.right, bottom: box.bottom + scrollY },
      inline,
      related: all.map((other, index) => (other !== element && (other.contains(element) || element.contains(other)) ? index : -1))
        .filter(index => index !== -1),
    };
  });
}

function reflowReport() {
  const root = document.documentElement;
  const overflow = root.scrollWidth - root.clientWidth;
  const offenders = [];
  if (overflow > 0) {
    for (const element of document.querySelectorAll('body *')) {
      const rect = element.getBoundingClientRect();
      if (rect.right > root.clientWidth + 1 && !element.closest('.scroll-region, .plate, .table-scroll')) {
        offenders.push(`${element.tagName.toLowerCase()}.${element.className}`);
        if (offenders.length >= 5) break;
      }
    }
  }
  const missing = [...document.querySelectorAll('.side a[href^="#"]')]
    .filter(link => !document.getElementById(decodeURIComponent(link.hash.slice(1))))
    .map(link => link.hash);
  return { overflow, offenders, missing };
}

/** Runs in the page: state of the side-index disclosure. */
function indexState() {
  const details = document.querySelector('aside.side details.side-nav');
  const all = [...document.querySelectorAll('aside.side a[href^="#"]')];
  if (!details) return { exists: false };
  const inside = [...details.querySelectorAll('a[href^="#"]')];
  const summary = details.querySelector(':scope > summary');
  const summaryBox = summary.getBoundingClientRect();
  return {
    exists: true,
    open: details.open,
    links: inside.length,
    allInside: all.length === inside.length && all.every(link => details.contains(link)),
    targets: inside.every(link => document.getElementById(decodeURIComponent(link.hash.slice(1)))),
    summaryDisplay: getComputedStyle(summary).display,
    summaryHeight: summaryBox.height,
    linksVisible: inside.every(link => link.getBoundingClientRect().height > 0),
    sidePosition: getComputedStyle(document.querySelector('aside.side')).position,
    h1Top: document.querySelector('main h1').getBoundingClientRect().top,
  };
}

async function checkIndex(browser, url, problems) {
  for (const width of [375, 768, 901, 1280]) {
    const context = await browser.newContext({ viewport: { width, height: 812 } });
    const page = await context.newPage();
    await page.goto(`${url}demerzel/index.html`, { waitUntil: 'load' });
    const state = await page.evaluate(indexState);
    const fail = message => problems.push(`demerzel/index.html @${width}: side index ${message}`);
    if (!state.exists) {
      fail('is not a details.side-nav disclosure');
    } else {
      if (!state.links || !state.allInside || !state.targets) fail('does not hold every in-page link with a target');
      if (width <= 900) {
        if (state.open) fail('is open after load; expected closed below 901px');
        if (state.summaryDisplay === 'none' || state.summaryHeight < 44) fail(`summary not visible at 44px (${state.summaryHeight}px)`);
        if (width === 375 && state.h1Top >= 350) fail(`pushes the H1 to y=${Math.round(state.h1Top)} (need < 350)`);
      } else {
        if (!state.open) fail('is closed; expected open from 901px');
        if (state.summaryDisplay !== 'none') fail('summary is displayed from 901px');
        if (!state.linksVisible) fail('list is not fully visible');
        if (state.sidePosition !== 'sticky') fail(`side is ${state.sidePosition}, not sticky`);
      }
    }
    console.log(`demerzel/index.html @${width}px: side index ${state.open ? 'open' : 'closed'}, ${state.links} links, H1 y=${Math.round(state.h1Top)}`);
    await context.close();
  }
}

/** Runs in the page: plate geometry for one plate-block id. */
function plateState(id) {
  const block = document.getElementById(id);
  const plate = block.querySelector('.plate');
  const image = plate.querySelector('img');
  const alt = block.querySelector('.alt');
  const buttons = [...block.querySelectorAll('[data-zoom-group] button')].map(button => ({
    mode: button.dataset.zoom, pressed: button.getAttribute('aria-pressed'), text: button.textContent.trim(),
    height: button.getBoundingClientRect().height,
  }));
  const scale = image.getBoundingClientRect().width / Number(image.getAttribute('width'));
  const box = ['x', 'y', 'width', 'height'].map(key => Number(image.dataset[`content${key[0].toUpperCase()}${key.slice(1)}`]));
  const left = image.offsetLeft + box[0] * scale;
  const top = image.offsetTop + box[1] * scale;
  const width = box[2] * scale;
  const height = box[3] * scale;
  const maxLeft = plate.scrollWidth - plate.clientWidth;
  const maxTop = plate.scrollHeight - plate.clientHeight;
  const clamp = (value, max) => Math.min(Math.max(value, 0), Math.max(max, 0));
  // Independent restatement of the rule: the content's vertical middle is
  // centred; horizontally its left edge (24px margin) when wider than the
  // frame, else its centre. Both clamped to the scroll range.
  const wantLeft = clamp(width > plate.clientWidth ? left - 24 : left + width / 2 - plate.clientWidth / 2, maxLeft);
  const wantTop = clamp(top + height / 2 - plate.clientHeight / 2, maxTop);
  return {
    buttons, scale,
    group: Boolean(block.querySelector('[data-zoom-group][role="group"][aria-label="Zoom"]')),
    scroll: { left: plate.scrollLeft, top: plate.scrollTop },
    onContent: Math.abs(plate.scrollLeft - wantLeft) <= 2 && Math.abs(plate.scrollTop - wantTop) <= 2,
    want: { left: Math.round(wantLeft), top: Math.round(wantTop) },
    contentCssBox: { left: Math.round(left), top: Math.round(top), width: Math.round(width), height: Math.round(height) },
    altAbovePlate: alt.getBoundingClientRect().top < plate.getBoundingClientRect().top,
    altBeforePlateInDom: Boolean(alt.compareDocumentPosition(plate) & Node.DOCUMENT_POSITION_FOLLOWING),
  };
}

async function checkPlates(browser, url, problems) {
  const plates = [['demerzel/index.html', 'containers'], ['demerzel/use-cases/index.html', 'uc_dmz_03']];
  for (const [path, id] of plates) {
    for (const width of [375, 1280]) {
      const context = await browser.newContext({ viewport: { width, height: 812 } });
      const page = await context.newPage();
      await page.goto(url + path, { waitUntil: 'load' });
      const where = `${path} #${id} @${width}`;
      const expectCurrent = (state, mode) => {
        for (const button of state.buttons) {
          const current = button.mode === mode;
          if ((button.pressed === 'true') !== current) problems.push(`${where}: aria-pressed on ${button.mode} is ${button.pressed} with ${mode} current`);
          if (button.text.includes('(current)') !== current) problems.push(`${where}: label "${button.text}" with ${mode} current`);
          if (button.height < 24) problems.push(`${where}: ${button.mode} button is ${button.height}px tall`);
        }
      };
      let state = await page.evaluate(plateState, id);
      if (!state.group || state.buttons.map(button => button.mode).join() !== 'fit,50,100') {
        problems.push(`${where}: no Zoom group with Fit, 50% and 100%`);
      }
      expectCurrent(state, 'fit');
      if (width < 768 && (!state.altAbovePlate || !state.altBeforePlateInDom)) {
        problems.push(`${where}: text alternative is not above the plate in layout and DOM order`);
      }
      const report = [`fit scale ${state.scale.toFixed(3)}`];
      for (const mode of ['50', '100']) {
        await page.locator(`#${id} [data-zoom="${mode}"]`).click();
        state = await page.evaluate(plateState, id);
        expectCurrent(state, mode);
        if (!state.onContent) {
          problems.push(`${where}: after ${mode}% the frame is at ${state.scroll.left},${state.scroll.top}, expected ${state.want.left},${state.want.top} on the content`);
        }
        if ((state.want.left > 0 || state.want.top > 0) && state.scroll.left === 0 && state.scroll.top === 0) {
          problems.push(`${where}: after ${mode}% the frame stayed at 0,0`);
        }
        report.push(`${mode}% scale ${state.scale.toFixed(3)} scroll ${state.scroll.left},${state.scroll.top}`);
      }
      await page.locator(`#${id} [data-zoom="fit"]`).click();
      expectCurrent(await page.evaluate(plateState, id), 'fit');
      console.log(`${where}: ${report.join('; ')}`);
      await context.close();
    }
  }
}

/** Runs in the page: load every vendored face, report fonts and the H1 text width. */
async function fontState(faces) {
  await document.fonts.ready;
  const loads = await Promise.all(faces.map(async face => {
    const descriptor = `${face.style} ${face.weight} 16px "${face.family}"`;
    const loaded = await document.fonts.load(descriptor).catch(() => []);
    return { ...face, loaded: loaded.length > 0 && loaded.every(font => font.status === 'loaded') };
  }));
  const resources = performance.getEntriesByType('resource').map(entry => entry.name);
  const h1 = document.querySelector('main h1');
  const range = document.createRange();
  range.selectNodeContents(h1);
  const lines = [...range.getClientRects()].filter(rect => rect.width > 0);
  const style = getComputedStyle(h1);
  const context = document.createElement('canvas').getContext('2d');
  context.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  return {
    loads, resources, origin: location.origin,
    h1: { text: h1.textContent.trim(), lines: lines.length, width: range.getBoundingClientRect().width,
      measure: context.measureText(h1.textContent.trim()).width, font: style.fontFamily, size: style.fontSize },
  };
}

async function checkFonts(browser, url, problems) {
  const manifest = readManifest();
  for (const problem of fontFaceFailures({ cssPath: join(SITE, 'assets', 'site.css'), siteDir: SITE, manifest })) {
    problems.push(`fonts: ${problem}`);
  }
  const faces = manifest.families.flatMap(family => family.faces.map(face => ({
    family: family.family, style: face.style, weight: face.weight, file: face.file,
  })));
  for (const path of ['index.html', 'demerzel/index.html']) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    await page.goto(url + path, { waitUntil: 'load' });
    const state = await page.evaluate(fontState, faces);
    for (const face of state.loads) {
      const name = `${face.family} ${face.style} ${face.weight}`;
      // The @font-face src is a single url(), no local(), so a loaded face came from that file.
      const fetched = state.resources.some(resource => resource.startsWith(state.origin) && resource.endsWith(`/assets/fonts/${face.file}`));
      if (!face.loaded) problems.push(`${path}: font ${name} did not load`);
      if (!fetched) problems.push(`${path}: font ${name} was not fetched from /assets/fonts/${face.file}`);
    }
    {
      const { h1 } = state;
      const band = H1_WIDTH[path];
      // One line: the text Range width. Wrapped: a single-line canvas measureText at the computed font.
      const width = h1.lines === 1 ? h1.width : h1.measure;
      if (width < band.min || width > band.max) {
        problems.push(`${path} @1280: H1 "${h1.text}" is ${width.toFixed(1)} px wide (${h1.lines} line(s)); expected ${band.min}-${band.max} for Instrument Serif`);
      }
      console.log(`${path} @1280px: H1 "${h1.text}" ${h1.size} ${h1.lines} line(s), text width ${h1.width.toFixed(1)} px, canvas measureText ${h1.measure.toFixed(1)} px`);
    }
    console.log(`${path} @1280px: ${state.loads.filter(face => face.loaded).length} of ${faces.length} vendored faces loaded from /assets/fonts/`);
    await context.close();
  }
}

async function main() {
  const pages = process.argv.includes('--all') ? [...PAGES, ...EXTRA] : PAGES;
  const { server, url } = await serve();
  const browser = await chromium.launch({ headless: true });
  const problems = [];
  let scans = 0;
  try {
    for (const path of pages) {
      for (const width of WIDTHS) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce' });
        const page = await context.newPage();
        await page.goto(url + path, { waitUntil: 'load' });
        const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
        scans += 1;
        for (const violation of result.violations) {
          for (const node of violation.nodes) {
            problems.push(`${path} @${width}: axe ${violation.id} (${violation.impact}): ${node.target.join(' ')} - ${node.failureSummary?.split('\n').slice(0, 2).join(' ')}`);
          }
        }
        for (const failure of targetSizeFailures(await page.evaluate(collectTargets))) {
          problems.push(`${path} @${width}: target smaller than 24x24 with no exception: ${failure}`);
        }
        console.log(`${path} @${width}px: axe ${result.violations.length} violation(s), ${result.passes.length} rule(s) passed`);
        await context.close();
      }
      const context = await browser.newContext({ viewport: { width: 320, height: 800 } });
      const page = await context.newPage();
      await page.goto(url + path, { waitUntil: 'load' });
      const reflow = await page.evaluate(reflowReport);
      if (reflow.overflow > 0) {
        problems.push(`${path} @320: page scrolls horizontally by ${reflow.overflow}px (${reflow.offenders.join(', ')})`);
      }
      for (const hash of reflow.missing) problems.push(`${path}: side index link ${hash} has no target`);
      console.log(`${path} @320px: horizontal overflow ${Math.max(0, reflow.overflow)}px`);
      await context.close();
    }
    await checkIndex(browser, url, problems);
    await checkPlates(browser, url, problems);
    await checkFonts(browser, url, problems);
  } finally {
    await browser.close();
    server.close();
  }
  if (problems.length) {
    console.error(`FAIL: ${problems.length} accessibility problem(s)`);
    for (const problem of problems) console.error(`  - ${problem}`);
    process.exit(1);
  }
  console.log(`PASS: ${scans} axe scans (${TAGS.join(', ')}), 24x24 targets, 320px reflow on ${pages.length} page(s); side index and plate zoom behaviour; vendored fonts`);
}

await main();
