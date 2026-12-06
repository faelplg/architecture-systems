import { test } from 'node:test';
import assert from 'node:assert/strict';
import { classifyHref, decodeEntities } from './links.mjs';
import { inline, renderMarkdown } from './markdown.mjs';

test('allowed links keep their target', () => {
  assert.deepEqual(classifyHref('https://github.com/x'), { kind: 'absolute', href: 'https://github.com/x' });
  assert.deepEqual(classifyHref('HTTP://example.com'), { kind: 'absolute', href: 'HTTP://example.com' });
  assert.deepEqual(classifyHref('mailto:someone@example.com'), { kind: 'absolute', href: 'mailto:someone@example.com' });
  assert.deepEqual(classifyHref('#legend'), { kind: 'fragment', href: '#legend' });
  assert.deepEqual(classifyHref('../project/FRAME.md#x'), { kind: 'relative', href: '../project/FRAME.md#x' });
  assert.deepEqual(classifyHref('generated/text-alternatives.md'), { kind: 'relative', href: 'generated/text-alternatives.md' });
});

const UNSAFE = [
  'javascript:alert(1)',
  'JAVASCRIPT:alert(1)',
  'JavaScript:alert(1)',
  'data:text/html;base64,PHNjcmlwdD4=',
  'vbscript:msgbox(1)',
  'file:///etc/passwd',
  ' javascript:alert(1)',
  '\u0001javascript:alert(1)',
  '\u0000javascript:alert(1)',
  'java\tscript:alert(1)',
  'java\nscript:alert(1)',
  '&#106;avascript:alert(1)',
  '&#x6A;avascript:alert(1)',
  'javascript&#58;alert(1)',
  'javascript&#x3a;alert(1)',
  'javascript&colon;alert(1)',
  '&#32;https://example.com',
  ' https://example.com',
];

test('unsafe schemes and obfuscated schemes are refused', () => {
  for (const href of UNSAFE) {
    assert.throws(() => classifyHref(href, 'fixture.md'), /Unsafe link [\s\S]* in fixture\.md/, JSON.stringify(href));
  }
});

test('entity decoding matches what a browser decodes', () => {
  assert.equal(decodeEntities('javascript&#58;x &#x3A; &colon; &#106'), 'javascript:x : : j');
});

test('the markdown renderer fails the build instead of writing an unsafe anchor', () => {
  assert.throws(() => inline('[click](javascript:alert(1))', { source: 'docs/x.md' }), /Unsafe link "javascript:alert\(1" in docs\/x\.md/);
  assert.throws(() => renderMarkdown('[x](data:text/html,hi)'), /scheme data: is not allowed/);
  // A resolver that rewrites to an unsafe target is caught after rewriting too.
  assert.throws(() => inline('[x](a.md)', { link: () => 'vbscript:x' }), /scheme vbscript:/);
  assert.equal(inline('[ok](https://example.com)'), '<a href="https://example.com">ok</a>');
});

const NETWORK_PATHS = [
  '//attacker.example',
  '\\\\attacker.example',
  '/\\attacker.example',
  '\\/attacker.example',
  '&#47;&#47;attacker.example',
  '&#x2F;&#x2f;attacker.example',
  '&sol;&sol;attacker.example',
  '/&sol;attacker.example',
  '/\t/attacker.example',
];

test('protocol-relative (network-path) references are refused', () => {
  for (const href of NETWORK_PATHS) {
    assert.throws(() => classifyHref(href, 'fixture.md'), /Unsafe link [\s\S]* in fixture\.md: protocol-relative/, JSON.stringify(href));
  }
  // Single-slash and dot paths stay relative.
  assert.equal(classifyHref('/docs/x.md').kind, 'relative');
  assert.equal(classifyHref('./x/y.md').kind, 'relative');
  assert.equal(classifyHref('../x//y.md').kind, 'relative');
});

test('the markdown renderer refuses a protocol-relative link instead of emitting it', () => {
  assert.throws(() => inline('[x](//attacker.example)', { source: 'docs/x.md' }), /Unsafe link "\/\/attacker\.example" in docs\/x\.md: protocol-relative/);
  assert.throws(() => renderMarkdown('[x](&sol;&sol;attacker.example)'), /protocol-relative/);
  // A resolver that rewrites to a network path is caught after rewriting too.
  assert.throws(() => inline('[x](a.md)', { link: () => '//attacker.example/a.md' }), /protocol-relative/);
});
