import { classifyHref } from './links.mjs';

/** A small CommonMark subset for repository prose: headings, paragraphs,
 * flat lists, pipe tables, fenced code, code spans, links, bold and emphasis.
 * It renders only what the architecture docs use and escapes everything else.
 */

export function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
}

/** GitHub-style heading slug. */
export function slug(text) {
  return text.toLowerCase().trim()
    .replace(/<[^>]+>/g, '')
    .replace(/[^\p{L}\p{N}\s_-]/gu, '')
    .replace(/\s/g, '-');
}

function plain(text) {
  return text.replace(/`([^`]*)`/g, '$1').replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1');
}

export function inline(text, options = {}) {
  const link = options.link ?? (href => href);
  // One token list for the whole span: code spans become placeholders first,
  // and a link label keeps the placeholders of the code spans inside it.
  const tokens = [];
  const keep = html => `\u0000${tokens.push(html) - 1}\u0000`;
  const emphasis = value => escapeHtml(value)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>');
  let out = text.replace(/`([^`]+)`/g, (_, code) => keep(`<code>${escapeHtml(code)}</code>`));
  // Check the written target, let the resolver rewrite it, then check the result.
  const where = options.source ?? 'markdown';
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, href) => {
    const target = classifyHref(link(classifyHref(href, where).href), where).href;
    return keep(`<a href="${escapeHtml(target)}">${emphasis(label)}</a>`);
  });
  out = emphasis(out);
  // Restore until no placeholder is left: a link token can hold code tokens.
  const placeholder = /\u0000(\d+)\u0000/g;
  while (placeholder.test(out)) {
    out = out.replace(placeholder, (_, index) => tokens[Number(index)]);
  }
  return out;
}

function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(cell => cell.trim());
}

/**
 * options.link(href) rewrites link targets; options.source names the file in errors.
 * Every target is checked by classifyHref() before and after rewriting.
 * options.headingOffset shifts heading levels (1 + offset, capped at 6).
 * options.idPrefix prefixes heading ids; options.ids false omits them.
 * options.skipTitle drops the first level-1 heading.
 */
export function renderMarkdown(source, options = {}) {
  const lines = source.replace(/<!--[\s\S]*?-->/g, '').split('\n');
  const html = [];
  const used = new Map();
  let skippedTitle = !options.skipTitle;
  let i = 0;
  const headingId = text => {
    if (options.ids === false) return '';
    const base = `${options.idPrefix ?? ''}${slug(plain(text))}`;
    const count = used.get(base) ?? 0;
    used.set(base, count + 1);
    return ` id="${escapeHtml(count ? `${base}-${count}` : base)}"`;
  };
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }
    const fence = /^```(\w*)/.exec(line);
    if (fence) {
      const body = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith('```')) body.push(lines[i++]);
      i += 1;
      html.push(`<pre class="code"><code>${escapeHtml(body.join('\n'))}</code></pre>`);
      continue;
    }
    const heading = /^(#{1,6})\s+(.*)$/.exec(line);
    if (heading) {
      i += 1;
      if (!skippedTitle && heading[1].length === 1) { skippedTitle = true; continue; }
      const level = Math.min(6, heading[1].length + (options.headingOffset ?? 0));
      html.push(`<h${level}${headingId(heading[2])}>${inline(heading[2], options)}</h${level}>`);
      continue;
    }
    if (/^\s*\|/.test(line) && i + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[i + 1])) {
      const head = splitRow(line);
      i += 2;
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(splitRow(lines[i++]));
      html.push(`<div class="table-scroll" tabindex="0" role="region" aria-label="${escapeHtml(plain(head.join(', ')))} table"><table><thead><tr>${
        head.map(cell => `<th scope="col">${inline(cell, options)}</th>`).join('')}</tr></thead><tbody>${
        rows.map(row => `<tr>${row.map(cell => `<td>${inline(cell, options)}</td>`).join('')}</tr>`).join('')
      }</tbody></table></div>`);
      continue;
    }
    const item = /^(\s*)([-*]|\d+\.)\s+(.*)$/.exec(line);
    if (item) {
      const ordered = /\d/.test(item[2]);
      const start = ordered ? Number.parseInt(item[2], 10) : 1;
      const items = [];
      while (i < lines.length) {
        const current = /^(\s*)([-*]|\d+\.)\s+(.*)$/.exec(lines[i]);
        if (current && /\d/.test(current[2]) === ordered) {
          items.push(current[3]);
          i += 1;
        } else if (items.length && /^\s{2,}\S/.test(lines[i])) {
          items[items.length - 1] += ` ${lines[i].trim()}`;
          i += 1;
        } else {
          break;
        }
      }
      const tag = ordered ? 'ol' : 'ul';
      const startAttr = ordered && start !== 1 ? ` start="${start}"` : '';
      html.push(`<${tag}${startAttr}>${items.map(text => `<li>${inline(text, options)}</li>`).join('')}</${tag}>`);
      continue;
    }
    const paragraph = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,6}\s|```|\s*([-*]|\d+\.)\s|\s*\|)/.test(lines[i])) {
      paragraph.push(lines[i].trim());
      i += 1;
    }
    if (!paragraph.length) { paragraph.push(lines[i].trim()); i += 1; }
    html.push(`<p>${inline(paragraph.join(' '), options)}</p>`);
  }
  return html.join('\n');
}

/** Split a document into level-1 sections keyed by heading text. */
export function splitTopSections(source) {
  const sections = new Map();
  let current = null;
  for (const line of source.split('\n')) {
    const heading = /^# (.+)$/.exec(line);
    if (heading) {
      current = heading[1].trim();
      if (sections.has(current)) throw new Error(`Duplicate section "${current}"`);
      sections.set(current, []);
    } else if (current) {
      sections.get(current).push(line);
    }
  }
  return new Map([...sections].map(([key, value]) => [key, value.join('\n').trim()]));
}

/** Body of a "## heading" section (up to the next heading of level 1 or 2). */
export function section(source, heading, level = 2) {
  const marker = `${'#'.repeat(level)} ${heading}`;
  const lines = source.split('\n');
  const start = lines.findIndex(line => line.trim() === marker);
  if (start === -1) throw new Error(`Missing section "${marker}"`);
  const stop = new RegExp(`^#{1,${level}}\\s`);
  const end = lines.findIndex((line, index) => index > start && stop.test(line));
  return lines.slice(start + 1, end === -1 ? undefined : end).join('\n').trim();
}

export function paragraphs(source) {
  return source.replace(/<!--[\s\S]*?-->/g, '').split(/\n\s*\n/)
    .map(block => block.split('\n').map(line => line.trim()).join(' ').trim())
    .filter(Boolean);
}

/** The single paragraph that starts with `prefix`; fails when absent or ambiguous. */
export function paragraphStarting(source, prefix, label = 'source') {
  const found = paragraphs(source).filter(block => block.startsWith(prefix));
  if (found.length !== 1) {
    throw new Error(`${label}: expected one paragraph starting "${prefix}", found ${found.length}`);
  }
  return found[0];
}

/** Verify that `quote` occurs verbatim (whitespace-normalised) in `source`. */
export function verifyQuote(source, quote, label = 'source') {
  const flat = value => value.replace(/\s+/g, ' ').trim();
  if (!flat(source).includes(flat(quote))) throw new Error(`${label}: quote not found: "${quote}"`);
  return flat(quote);
}
