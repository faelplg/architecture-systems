/** Keep browser regressions independent of external services and assets. */
export async function preparePage(page) {
  await page.route('**/*', route => {
    const { hostname } = new URL(route.request().url());
    return ['localhost', '127.0.0.1', '[::1]'].includes(hostname)
      ? route.continue() : route.abort('blockedbyclient');
  });
}

/** Inspect real diagram nodes, never the proposal key's illustrative samples. */
export async function captureDom(page) {
  await page.locator('.react-flow.initialized').waitFor();
  await page.locator('.react-flow__node[data-id="demerzel.dashboard"]').waitFor();
  return page.evaluate(() => {
    const node = document.querySelector('.react-flow__node[data-id="demerzel.dashboard"]');
    const ring = node.querySelector('[data-proposal-cue="ring"]');
    const badge = node.querySelector('[data-proposal-badge]');
    const notation = document.querySelector('[data-testid="export-notation"]');
    return {
      url: location.href,
      title: node.textContent,
      ring: ring && { borderStyle: getComputedStyle(ring).borderTopStyle,
        borderWidth: getComputedStyle(ring).borderTopWidth },
      badge: badge && { text: badge.textContent, href: badge.getAttribute('href') },
      notationSamples: notation?.querySelectorAll('svg').length ?? 0,
      notationMarks: notation?.querySelectorAll('[data-proposal-cue], [data-proposal-badge]').length ?? 0,
    };
  });
}
