/** Proposal and diff notation (Cdo Part 5): pure functions shared by the
 * renderer, the export key strip and the tests. Words, formats and colours
 * come from the generated theme map's `diff` block; nothing is hard-coded.
 */
export const STATUSES = ['new', 'removed', 'changed'];

export function statusOf(tags = []) {
  return STATUSES.find(status => tags.includes(status)) ?? null;
}

export function adrOf(tags = []) {
  const tag = tags.find(t => /^adr-\d{4}$/.test(t));
  return tag ? `ADR-${tag.slice(4)}` : null;
}

export function viewMode(viewId = '') {
  if (viewId.startsWith('target_')) return 'target';
  if (viewId.startsWith('diff_')) return 'diff';
  return null;
}

function format(template, values) {
  return template.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? '');
}

/** Corner badge text, or null when the item takes no badge in this view. */
export function badgeText(tags, viewId, diff) {
  const status = statusOf(tags);
  const mode = viewMode(viewId);
  if (!status || !mode) return null;
  if (mode === 'target') {
    return status === 'new' ? format(diff.formats.targetBadge, { word: diff.words.proposed }) : null;
  }
  return format(diff.formats.badge, { word: diff.words[status], adr: adrOf(tags) });
}

/** Outline cue drawn by the renderer: 'ring', 'removed' or null. */
export function cueFor(tags, viewId) {
  const status = statusOf(tags);
  const mode = viewMode(viewId);
  if (!status || !mode) return null;
  if (status === 'new') return 'ring';
  if (status === 'removed' && mode === 'diff') return 'removed';
  return null;
}

/** Edge label prefix for a status, as the check and text alternative expect. */
export function labelFor(status, viewId, diff, { adr, title, change, becomes } = {}) {
  const mode = viewMode(viewId);
  if (!status || !mode) return title;
  if (mode === 'target') {
    if (status === 'new') return format(diff.formats.targetLabel, { word: diff.words.proposed, text: title });
    return status === 'changed' ? becomes : title;
  }
  const text = status === 'changed' ? change : title;
  return format(diff.formats.diffLabel, { word: diff.words[status], adr, text });
}

/** Key rows for a published view, in reading order. */
export function keyRows(viewId, diff) {
  const mode = viewMode(viewId);
  if (!mode) return [];
  const keys = mode === 'target' ? ['unchanged', 'proposed'] : ['unchanged', 'new', 'removed', 'changed'];
  return keys.map(key => ({
    key,
    cue: key === 'new' || key === 'proposed' ? 'ring' : key === 'removed' ? 'removed' : 'plain',
    badge: key === 'unchanged' ? null
      : key === 'proposed' ? format(diff.formats.targetBadge, { word: diff.words.proposed })
        : format(diff.formats.badge, { word: diff.words[key], adr: 'ADR-nnnn' }),
    text: diff.notation[key],
  }));
}

/** Where a published ADR lives once merged. Preview badges link there. */
export const REPOSITORY_BLOB = 'https://github.com/faelplg/architecture-systems/blob/main/';

/** `${elementId}|${adr}` -> ADR URL, from each proposal's generated
 * diff-classification.json (keyed by its path, as import.meta.glob gives it). */
export function adrLinkIndex(classifications, base = REPOSITORY_BLOB) {
  const index = {};
  for (const [path, doc] of Object.entries(classifications ?? {})) {
    const match = path.match(/proposals\/([^/]+)\/generated\/diff-classification\.json$/);
    if (!match) continue;
    for (const item of doc?.items ?? []) {
      if (item.type !== 'element' || !item.adr || !item.adrFile) continue;
      index[`${item.id}|${item.adr}`] = `${base}proposals/${match[1]}/${item.adrFile}`;
    }
  }
  return index;
}

/** Accessible name of a badge link: the visible words plus the ADR it opens. */
export function badgeLinkLabel(text, adr) {
  const words = text.includes(adr) ? text : `${text} · ${adr}`;
  return `${words}: open the decision record (new tab)`;
}
