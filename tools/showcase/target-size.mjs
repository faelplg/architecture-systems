/** WCAG 2.2 SC 2.5.8 Target Size (Minimum), as a pure function.
 *
 * A target passes when it is at least 24 by 24 CSS px. An undersized target
 * passes the spacing exception when a 24 px diameter circle centred on its
 * bounding box intersects neither another target nor the circle of another
 * undersized target. An undersized target marked `inline` (a link inside a
 * sentence) passes by the inline exception, but its circle still counts
 * against its undersized neighbours.
 *
 * targets: [{ label, rect: { left, top, right, bottom }, inline?, related?: number[] }]
 * `related` lists indices of targets that contain this one or that it contains;
 * those pairs are not compared.
 * Returns the failing targets as "label WxH" strings.
 */
export const MIN = 24;
const RADIUS = MIN / 2;

function size(rect) {
  return { width: rect.right - rect.left, height: rect.bottom - rect.top };
}

export function isUndersized(rect) {
  const { width, height } = size(rect);
  return width < MIN || height < MIN;
}

function centre(rect) {
  return { x: (rect.left + rect.right) / 2, y: (rect.top + rect.bottom) / 2 };
}

/** Distance from a point to the nearest point of a rectangle (0 inside). */
export function distanceToRect(point, rect) {
  const dx = Math.max(rect.left - point.x, 0, point.x - rect.right);
  const dy = Math.max(rect.top - point.y, 0, point.y - rect.bottom);
  return Math.hypot(dx, dy);
}

export function targetSizeFailures(targets) {
  const undersized = targets.map(target => isUndersized(target.rect));
  const failures = [];
  targets.forEach((target, index) => {
    if (!undersized[index] || target.inline) return;
    const point = centre(target.rect);
    const related = new Set(target.related ?? []);
    const clear = targets.every((other, otherIndex) => {
      if (otherIndex === index || related.has(otherIndex)) return true;
      // The circle must not intersect the other target itself...
      if (distanceToRect(point, other.rect) < RADIUS) return false;
      // ...nor the circle of another undersized target.
      if (undersized[otherIndex]) {
        const otherPoint = centre(other.rect);
        if (Math.hypot(point.x - otherPoint.x, point.y - otherPoint.y) < MIN) return false;
      }
      return true;
    });
    if (!clear) {
      const { width, height } = size(target.rect);
      failures.push(`${target.label} ${Math.round(width)}x${Math.round(height)}`);
    }
  });
  return failures;
}
