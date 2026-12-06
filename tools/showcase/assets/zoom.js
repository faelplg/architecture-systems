// Plate zoom geometry, shared by site.js and the unit tests. Classic script, no imports.
(root => {
  const clamp = (value, max) => Math.round(Math.min(Math.max(value, 0), Math.max(max, 0)));

  /**
   * Where to scroll a plate frame so the diagram content is in view.
   * box: content box in image pixels { x, y, width, height }
   * scale: rendered image width / natural width
   * offset: image position inside the frame's scroll area { x, y }
   * frame: visible frame size { width, height }
   * max: largest scroll offsets { left, top }
   * Vertically the content's middle is centred. Horizontally the content is
   * centred when it fits; otherwise its left edge is shown (left-middle), so a
   * reader starts where a left-to-right diagram begins.
   */
  function scrollTarget({ box, scale, offset, frame, max }) {
    const margin = 24;
    const x = offset.x + box.x * scale;
    const y = offset.y + box.y * scale;
    const width = box.width * scale;
    const height = box.height * scale;
    const left = width <= frame.width ? x + width / 2 - frame.width / 2 : x - margin;
    const top = y + height / 2 - frame.height / 2;
    return { left: clamp(left, max.left), top: clamp(top, max.top) };
  }

  /** Rendered width in CSS px for a zoom mode. */
  function zoomWidth(mode, natural, fitWidth) {
    if (mode === '50') return Math.round(natural / 2);
    if (mode === '100') return natural;
    return fitWidth;
  }

  root.showcaseZoom = { scrollTarget, zoomWidth };
})(typeof window !== 'undefined' ? window : globalThis);
