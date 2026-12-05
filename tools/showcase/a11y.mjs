#!/usr/bin/env node
/** Accessibility checks on the built site/ (WCAG 2.2 AA budget, decision D3).
 * One Chromium run against a loopback static server:
 *  - axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa) at 375 and 1280 CSS px;
 *  - SC 2.5.8 target size: 24 x 24 CSS px, or the inline / spacing exceptions;
 *  - SC 1.4.10 reflow at 320 CSS px: no page-level horizontal overflow. The story
 *    map, diagram plates and data tables are documented 2D scroll regions.
 * Usage: bun run test:a11y [--all]   (--all also scans the sibling pages)
 */
import { chromium } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';
import { serve } from './serve.mjs';
import { targetSizeFailures } from './target-size.mjs';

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
  } finally {
    await browser.close();
    server.close();
  }
  if (problems.length) {
    console.error(`FAIL: ${problems.length} accessibility problem(s)`);
    for (const problem of problems) console.error(`  - ${problem}`);
    process.exit(1);
  }
  console.log(`PASS: ${scans} axe scans (${TAGS.join(', ')}), 24x24 targets, 320px reflow on ${pages.length} page(s)`);
}

await main();
