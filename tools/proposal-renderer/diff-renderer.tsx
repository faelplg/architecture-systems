import { defineCustomComponents } from 'likec4/react';
import { badgeText, cueFor, keyRows, viewMode } from './diff-notation.mjs';
import rendererCss from './renderer.css?inline';

/** Customization for proposal views, bound to one generated theme map.
 * Draws the Part 5 marks in target_* and diff_* views only; every colour
 * comes from the map (no literals). Other views render unchanged.
 */
export function proposalCustomization(theme, notationCss) {
  const diff = theme.diff;

  // Inside the node, below the ring and any shape cap, so arrowheads that end
  // on the outline never meet the badge (AC7). Offsets are CSS px.
  const capTop = { storage: 30, cylinder: 30, queue: 12, browser: 24, mobile: 24 };

  function Badge({ text, shape }) {
    const top = capTop[shape] ?? diff.ring.inset + diff.ring.width + 4;
    return (
      <div data-proposal-badge="" style={{
        position: 'absolute', top, right: diff.ring.inset + diff.ring.width + 6, zIndex: 5, pointerEvents: 'none',
        background: diff.badgeFill.hex, color: diff.badgeText.hex,
        border: `1px solid ${diff.badgeBorder.hex}`, borderRadius: 3,
        font: "600 13px/1 'IBM Plex Sans Variable', sans-serif",
        padding: '5px 8px', whiteSpace: 'nowrap',
      }}>{text}</div>
    );
  }

  function Cue({ cue, color }) {
    if (cue === 'ring') {
      const stroke = theme.elements[color]?.stroke.hex;
      if (!stroke) return null;
      // Solid inner ring, inset inside the kind outline: never dashed.
      return <div data-proposal-cue="ring" style={{
        position: 'absolute', inset: diff.ring.inset, pointerEvents: 'none',
        border: `${diff.ring.width}px ${diff.ring.style} ${stroke}`, borderRadius: 4,
      }} />;
    }
    if (cue === 'removed') {
      return <div data-proposal-cue="removed" style={{
        position: 'absolute', inset: 0, pointerEvents: 'none',
        outline: `${diff.removedOutline.width}px ${diff.removedOutline.style} ${diff.removedOutline.hex}`,
        outlineOffset: 3,
        background: `repeating-linear-gradient(135deg, color-mix(in srgb, ${theme.canvas.hex} 40%, transparent) 0 4px, transparent 4px 12px)`,
      }} />;
    }
    return null;
  }

  function Sample({ cue }) {
    return (
      <span style={{
        position: 'relative', display: 'inline-block', width: 44, height: 24, flexShrink: 0,
        background: theme.elements.container.fill.hex,
        border: `1px solid ${theme.elements.container.stroke.hex}`, borderRadius: 4,
      }}>
        <Cue cue={cue} color="container" />
      </span>
    );
  }

  return defineCustomComponents(({ wrap }) => ({
    LikeC4Diagram: wrap(({ Original, children, style, ...props }) => {
      const isExport = props.className?.split(' ').includes('likec4-static-view');
      const rows = keyRows(props.view?.id, diff);
      return (
        <Original
          {...props}
          background="solid"
          fitViewPadding={isExport ? props.fitViewPadding : { top: 32, right: 32, bottom: rows.length ? 260 : 32, left: 32 }}
          style={{
            ...style,
            background: theme.canvas.hex,
            '--colors-diagram-background': theme.canvas.hex,
            '--colors-surface-default': theme.legendPanel.hex,
            '--colors-text': theme.legendText.hex,
            '--colors-text-dimmed': theme.legendMuted.hex,
            '--proposal-boundary': theme.group.stroke.hex,
            '--proposal-text': theme.legendText.hex,
          }}
        >
          <style>{rendererCss + (notationCss ?? '')}</style>
          {children}
          {rows.length > 0 && (
            <aside className="proposal-diagram-key" aria-label="Proposal key" style={{
              position: 'absolute', bottom: 16, left: 16, zIndex: 10, padding: 16,
              background: theme.legendPanel.hex, color: theme.legendText.hex,
              fontSize: 14, lineHeight: 1.6, pointerEvents: 'none', maxWidth: 560,
            }}>
              <strong>Proposal marks</strong>
              {rows.map(row => (
                <div key={row.key} style={{ display: 'flex', gap: 10, alignItems: 'center', marginTop: 6 }}>
                  <Sample cue={row.cue} /> <span>{row.text}</span>
                </div>
              ))}
            </aside>
          )}
        </Original>
      );
    }),
    ElementShape: wrap(({ Original, ...props }) => {
      const data = props.data ?? {};
      const tags = data.tags ?? [];
      const viewId = data.viewId ?? '';
      if (!viewMode(viewId)) return <Original {...props} />;
      const badge = badgeText(tags, viewId, diff);
      const cue = cueFor(tags, viewId);
      // A Changed item in a target view shows its full target value: no mark,
      // but its description must not be clamped away (see renderer.css).
      const changed = tags.includes('changed');
      if (!badge && !cue && !changed) return <Original {...props} />;
      return (
        <>
          <Original {...props} />
          {changed && <span data-proposal-changed="" hidden />}
          {cue && <Cue cue={cue} color={data.color} />}
          {badge && <Badge text={badge} shape={data.shape} />}
        </>
      );
    }),
  }));
}
