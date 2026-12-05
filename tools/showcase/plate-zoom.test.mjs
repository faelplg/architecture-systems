import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';
import { deflateSync } from 'node:zlib';
import { contentBox, decodePng, hexToRgb } from './png-bbox.mjs';

const here = dirname(fileURLToPath(import.meta.url));

function chunk(type, body) {
  const length = Buffer.alloc(4);
  length.writeUInt32BE(body.length);
  return Buffer.concat([length, Buffer.from(type, 'latin1'), body, Buffer.alloc(4)]);
}

/** Encode RGB rows, each with the given scanline filter, as a minimal PNG. */
function encodePng(width, rows, filters) {
  const channels = 3;
  const raw = [];
  let previous = Buffer.alloc(width * channels);
  rows.forEach((row, y) => {
    const filter = filters[y % filters.length];
    const out = Buffer.alloc(row.length);
    for (let x = 0; x < row.length; x += 1) {
      const left = x >= channels ? row[x - channels] : 0;
      const up = previous[x];
      const upLeft = x >= channels ? previous[x - channels] : 0;
      let predicted = 0;
      if (filter === 1) predicted = left;
      if (filter === 2) predicted = up;
      if (filter === 3) predicted = (left + up) >> 1;
      if (filter === 4) {
        const estimate = left + up - upLeft;
        const [pa, pb, pc] = [left, up, upLeft].map(value => Math.abs(estimate - value));
        predicted = pa <= pb && pa <= pc ? left : pb <= pc ? up : upLeft;
      }
      out[x] = (row[x] - predicted) & 255;
    }
    raw.push(Buffer.from([filter]), out);
    previous = row;
  });
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(rows.length, 4);
  header[8] = 8;
  header[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', header),
    chunk('IDAT', deflateSync(Buffer.concat(raw))), chunk('IEND', Buffer.alloc(0))]);
}

const CANVAS = hexToRgb('#05070F');

/** A 20x12 canvas with content at x 6..13, y 3..7 and a key strip in rows 10..11. */
function fixture() {
  const rows = [];
  for (let y = 0; y < 12; y += 1) {
    const row = Buffer.alloc(20 * 3);
    for (let x = 0; x < 20; x += 1) {
      let colour = CANVAS;
      if (x >= 6 && x <= 13 && y >= 3 && y <= 7) colour = [61, 123, 255];
      if (x === 2 && y === 1) colour = [CANVAS[0] + 4, CANVAS[1] + 4, CANVAS[2] + 4]; // anti-aliasing noise
      if (y >= 10) colour = [11, 20, 48]; // appended key strip
      row.set(colour, x * 3);
    }
    rows.push(row);
  }
  return rows;
}

test('decodes every scanline filter back to the same pixels', () => {
  const rows = fixture();
  const expected = Buffer.concat(rows);
  for (const filters of [[0], [1], [2], [3], [4], [0, 1, 2, 3, 4]]) {
    const image = decodePng(encodePng(20, rows, filters));
    assert.equal(image.width, 20);
    assert.equal(image.height, 12);
    assert.ok(image.pixels.equals(expected), `filters ${filters}`);
  }
});

test('content box ignores near-canvas noise and the key strip below maxY', () => {
  const image = decodePng(encodePng(20, fixture(), [4]));
  assert.deepEqual(contentBox(image, CANVAS, { maxY: 10 }), { x: 6, y: 3, width: 8, height: 5 });
  // Without maxY the key strip widens the box to the full width.
  assert.deepEqual(contentBox(image, CANVAS), { x: 0, y: 3, width: 20, height: 9 });
  // With no threshold the noise pixel counts.
  assert.deepEqual(contentBox(image, CANVAS, { maxY: 10, threshold: 0 }), { x: 2, y: 1, width: 12, height: 7 });
});

test('an image that is only canvas fails', () => {
  const rows = Array.from({ length: 4 }, () => Buffer.from(Array.from({ length: 4 }, () => CANVAS).flat()));
  assert.throws(() => contentBox(decodePng(encodePng(4, rows, [0])), CANVAS), /no content/);
});

function zoomApi() {
  const context = {};
  runInNewContext(readFileSync(join(here, 'assets/zoom.js'), 'utf8'), context);
  const { scrollTarget, zoomWidth } = context.showcaseZoom;
  // Results come from the vm realm; copy them into plain objects of this realm.
  return { zoomWidth, scrollTarget: input => ({ ...scrollTarget(input) }) };
}

test('zoom widths: Fit keeps the frame width, 50% halves and 100% keeps the natural width', () => {
  const { zoomWidth } = zoomApi();
  assert.equal(zoomWidth('fit', 6880, 930), 930);
  assert.equal(zoomWidth('50', 6880, 930), 3440);
  assert.equal(zoomWidth('100', 6880, 930), 6880);
});

test('scroll target: wide content shows its left-middle; narrow content is centred', () => {
  const { scrollTarget } = zoomApi();
  const frame = { width: 900, height: 700 };
  // Wide content at 50%: box 6000 px wide, starting 1000 px in.
  const wide = scrollTarget({ box: { x: 1000, y: 400, width: 6000, height: 3000 }, scale: 0.5,
    offset: { x: 8, y: 8 }, frame, max: { left: 5000, top: 3000 } });
  assert.deepEqual(wide, { left: 8 + 500 - 24, top: Math.round(8 + 200 + 750 - 350) });
  // Narrow content: centred both ways.
  const narrow = scrollTarget({ box: { x: 2000, y: 1000, width: 400, height: 200 }, scale: 1,
    offset: { x: 0, y: 0 }, frame, max: { left: 5000, top: 3000 } });
  assert.deepEqual(narrow, { left: 2200 - 450, top: 1100 - 350 });
  // Clamped to the scrollable range.
  const clamped = scrollTarget({ box: { x: 0, y: 0, width: 100, height: 100 }, scale: 1,
    offset: { x: 0, y: 0 }, frame, max: { left: 10, top: 10 } });
  assert.deepEqual(clamped, { left: 0, top: 0 });
});
