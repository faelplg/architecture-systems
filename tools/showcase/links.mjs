/** Link safety for every href the showcase writes.
 * Allowed: https:, http:, mailto:, fragments (#...) and relative paths.
 * Anything else (javascript:, data:, vbscript:, file:, ...), including a scheme
 * hidden behind leading spaces, control characters or HTML entities, throws,
 * so the build fails and names the source file. A network-path reference
 * (//host, or \\host, or either assembled from entities) also throws: a browser
 * resolves it against the page's scheme to another origin.
 */
const ALLOWED_SCHEMES = new Set(['https', 'http', 'mailto']);
const SCHEME = /^([a-z][a-z0-9+.-]*):/i;
const NAMED = { colon: ':', tab: '\t', newline: '\n', amp: '&', sol: '/', period: '.', lpar: '(', rpar: ')' };

/** Decode the HTML character references a browser would decode in an attribute. */
export function decodeEntities(value) {
  return value
    .replace(/&#x([0-9a-f]+);?/gi, (_, hex) => String.fromCodePoint(Number.parseInt(hex, 16)))
    .replace(/&#(\d+);?/g, (_, dec) => String.fromCodePoint(Number.parseInt(dec, 10)))
    .replace(/&([a-z]+);/gi, (match, name) => NAMED[name.toLowerCase()] ?? match);
}

/** What a URL parser sees as the scheme: entities decoded, C0 controls and spaces removed. */
function effective(href) {
  return decodeEntities(href).replace(/[\u0000- \u007f-\u009f]/g, '');
}

/**
 * Classify an href, or throw when it is not allowed.
 * Returns { kind: 'absolute' | 'fragment' | 'relative', href }.
 */
export function classifyHref(href, where = 'markdown') {
  const raw = String(href);
  const unsafe = reason => new Error(`Unsafe link "${raw}" in ${where}: ${reason}. Only https, http, mailto, fragments and relative paths are allowed.`);
  const seen = effective(raw);
  const scheme = SCHEME.exec(seen)?.[1].toLowerCase();
  if (scheme) {
    if (!ALLOWED_SCHEMES.has(scheme)) throw unsafe(`scheme ${scheme}: is not allowed`);
    // The scheme must be written plainly, not assembled from entities or controls.
    if (SCHEME.exec(raw)?.[1].toLowerCase() !== scheme) throw unsafe('obfuscated scheme');
    return { kind: 'absolute', href: raw };
  }
  // URL parsers treat a backslash like a slash, so \\host and /\host are network paths too.
  if (seen.replace(/\\/g, '/').startsWith('//')) throw unsafe('protocol-relative (network-path) reference');
  if (/[\u0000-\u001f\u007f]/.test(raw) || raw !== raw.trim()) throw unsafe('control characters or surrounding spaces');
  if (raw.startsWith('#')) return { kind: 'fragment', href: raw };
  return { kind: 'relative', href: raw };
}

export function safeHref(href, where) {
  return classifyHref(href, where).href;
}
