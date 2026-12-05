import { test } from 'node:test';
import assert from 'node:assert/strict';
import { inline, paragraphStarting, renderMarkdown, section, splitTopSections, verifyQuote } from './markdown.mjs';
import { parseStep } from './build.mjs';

test('renders the subset used by the architecture docs and escapes HTML', () => {
  const html = renderMarkdown([
    '# Title', '', 'Some `code <b>` and **bold** with [a link](other.md#x).', '',
    '- one', '  continued', '- two', '', '3. three', '4. four', '',
    '| A | B |', '| --- | --- |', '| `x` | y |', '', '```sh', 'echo <hi>', '```',
  ].join('\n'), { skipTitle: true, link: href => `/base/${href}` });
  assert.ok(!html.includes('<h1'));
  assert.match(html, /<code>code &lt;b&gt;<\/code>/);
  assert.match(html, /<strong>bold<\/strong>/);
  assert.match(html, /<a href="\/base\/other.md#x">a link<\/a>/);
  assert.match(html, /<li>one continued<\/li>/);
  assert.match(html, /<ol start="3">/);
  assert.match(html, /<th scope="col">A<\/th>/);
  assert.match(html, /echo &lt;hi&gt;/);
});

test('a code span inside a link label renders as code, not undefined', () => {
  assert.equal(inline('See [`showcase/products.json`](../showcase/products.json) and `x`.'),
    'See <a href="../showcase/products.json"><code>showcase/products.json</code></a> and <code>x</code>.');
  assert.equal(inline('[**bold** `a` and `b`](u)'), '<a href="u"><strong>bold</strong> <code>a</code> and <code>b</code></a>');
  assert.ok(!renderMarkdown('[`a.md`](a.md)').includes('undefined'));
});

test('selectors fail loudly when the product prose moved', () => {
  const doc = '# Doc\n\n## One\n\nAlpha beta.\n\nGamma delta.\n\n## Two\n\nEpsilon.\n';
  assert.equal(section(doc, 'One'), 'Alpha beta.\n\nGamma delta.');
  assert.equal(paragraphStarting(doc, 'Gamma'), 'Gamma delta.');
  assert.throws(() => paragraphStarting(doc, 'Zeta'), /found 0/);
  assert.throws(() => section(doc, 'Three'), /Missing section/);
  assert.throws(() => verifyQuote(doc, 'not there'), /quote not found/);
  assert.equal(splitTopSections(doc).get('Doc').startsWith('## One'), true);
});

test('parses a numbered step of a generated text alternative', () => {
  assert.deepEqual(parseStep('12. `demerzel.core` → `demerzel.registryStore` [data-flow, dashed, crow]: after refusals: record'), {
    number: 12, source: 'demerzel.core', target: 'demerzel.registryStore', kind: 'data-flow',
    line: 'dashed', head: 'crow', label: 'after refusals: record',
  });
  assert.equal(parseStep('- not a step'), null);
});
