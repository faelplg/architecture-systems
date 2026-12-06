import { test } from 'node:test';
import assert from 'node:assert/strict';
import { targetSizeFailures } from './target-size.mjs';

// A square target of `size` CSS px centred on (x, y).
const box = (label, x, y, size = 8, extra = {}) => ({
  label, rect: { left: x - size / 2, top: y - size / 2, right: x + size / 2, bottom: y + size / 2 }, ...extra,
});

test('targets of at least 24 by 24 pass without spacing', () => {
  assert.deepEqual(targetSizeFailures([box('a', 12, 12, 24), box('b', 36, 12, 24)]), []);
});

test('two 8x8 targets with centres 20px apart fail: their 24px circles intersect', () => {
  // The rectangles are 12px apart, so a rectangle-only check would pass them.
  assert.deepEqual(targetSizeFailures([box('a', 0, 0), box('b', 20, 0)]), ['a 8x8', 'b 8x8']);
});

test('two 8x8 targets with centres 24px apart pass: circles only touch', () => {
  assert.deepEqual(targetSizeFailures([box('a', 0, 0), box('b', 24, 0)]), []);
});

test('an undersized target fails when its circle reaches a large neighbour', () => {
  const failures = targetSizeFailures([box('small', 0, 0), box('large', 0, 30, 40)]);
  assert.deepEqual(failures, ['small 8x8']);
  assert.deepEqual(targetSizeFailures([box('small', 0, 0), box('large', 0, 40, 40)]), []);
});

test('inline targets are exempt but their circles still count against neighbours', () => {
  const failures = targetSizeFailures([box('inline', 0, 0, 8, { inline: true }), box('icon', 20, 0)]);
  assert.deepEqual(failures, ['icon 8x8']);
});

test('a target nested in another target is not compared with it', () => {
  assert.deepEqual(targetSizeFailures([box('outer', 0, 0, 40, { related: [1] }), box('inner', 0, 0, 8, { related: [0] })]), []);
});
