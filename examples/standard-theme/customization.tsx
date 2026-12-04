import { defineCustomComponents } from 'likec4/react';
import '../../tokens/demerzel/tokens.css';
import rendererCss from './renderer.css?inline';

// The customization slot is used by preview, build, and CLI image export.
export default defineCustomComponents(({ wrap }) => ({
  LikeC4Diagram: wrap(({ Original, children, style, ...props }) => (
    <Original
      {...props}
      background="solid"
      fitViewPadding={{ top: 32, right: 32, bottom: 200, left: 32 }}
      style={{
        ...style,
        background: 'var(--dz-bg)',
        '--colors-diagram-background': 'var(--dz-bg)',
        '--colors-surface-default': 'var(--dz-bg-raised)',
        '--colors-text': 'var(--dz-text)',
        '--colors-text-dimmed': 'var(--dz-text-muted)',
      }}
    >
      <style>{rendererCss}</style>
      {children}
      <aside aria-label="Relationship key" style={{
        position: 'absolute', bottom: 16, left: 16, zIndex: 10,
        padding: 16, background: 'var(--dz-bg-raised)', color: 'var(--dz-text)',
        fontSize: 14, lineHeight: 1.6, pointerEvents: 'none',
      }}>
        <strong>Relationship key</strong>
        <div><span style={{ color: 'var(--dz-accent)' }}>────▶</span> Synchronous call (solid, filled arrow)</div>
        <div><span style={{ color: 'var(--dz-steel)' }}>····▷</span> Asynchronous message (dotted, open arrow)</div>
        <div><span style={{ color: 'var(--dz-radiant-2)' }}>----&lt;</span> Data flow (dashed, crow arrow)</div>
      </aside>
    </Original>
  )),
}));
