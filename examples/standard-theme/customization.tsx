import { defineCustomComponents } from 'likec4/react';
import theme from '../../themes/demerzel/theme-map.json';
import '../../tokens/demerzel/tokens.css';
import rendererCss from './renderer.css?inline';
import '../../themes/demerzel/notation.css';
import notationCss from '../../themes/demerzel/notation.css?inline';

function BoundarySample({ width = 64, height = 28 }) {
  return (
    <svg width={width} height={height} viewBox="0 0 100 40" aria-hidden="true">
      <rect x="2" y="2" width="96" height="36" rx="2"
        fill={theme.group.stroke.hex} fillOpacity={theme.group.opacity / 100}
        stroke={theme.group.stroke.hex} strokeWidth="2" strokeDasharray={theme.group.border === 'dashed' ? '6 4' : undefined} />
    </svg>
  );
}

function boundaryLabels(view) {
  const labels = [];
  for (const node of view.nodes ?? []) {
    if (node.color === theme.group.color && node.children?.length > 0) {
      const fallback = node.kind === 'container'
        ? theme.group.containerNotation
        : theme.group.notation;
      const label = node.notation || fallback;
      if (!labels.includes(label)) labels.push(label);
    }
  }
  return labels;
}

// The customization slot is used by preview, build, and CLI image export.
export default defineCustomComponents(({ wrap }) => ({
  LikeC4Diagram: wrap(({ Original, children, style, ...props }) => {
    const isExport = props.className?.split(' ').includes('likec4-static-view');
    const boundaries = boundaryLabels(props.view);
    const hasBoundary = boundaries.length > 0;
    return (
      <Original
        {...props}
        background="solid"
        fitViewPadding={isExport ? props.fitViewPadding : { top: 32, right: 32, bottom: hasBoundary ? 260 : 200, left: 32 }}
        style={{
          ...style,
          background: 'var(--dz-bg)',
          '--colors-diagram-background': 'var(--dz-bg)',
          '--colors-surface-default': 'var(--dz-bg-raised)',
          '--colors-text': 'var(--dz-text)',
          '--colors-text-dimmed': 'var(--dz-text-muted)',
        }}
      >
        <style>{rendererCss + notationCss}</style>
        {children}
        <aside className="architecture-diagram-key" aria-label="Diagram key" style={{
          position: 'absolute', bottom: 16, left: 16, zIndex: 10,
          padding: 16, background: theme.legendPanel.hex, color: theme.legendText.hex,
          fontSize: 14, lineHeight: 1.6, pointerEvents: 'none',
        }}>
          {boundaries.map(label => (
            <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <BoundarySample /> {label}
            </div>
          ))}
          <strong>Relationship key</strong>
          {Object.entries(theme.relationships).map(([kind, rel]) => (
            <div key={kind}>
              <span style={{ color: rel.line.hex }}>{rel.sample}</span> {rel.notation}
            </div>
          ))}
        </aside>
      </Original>
    );
  }),
}));
