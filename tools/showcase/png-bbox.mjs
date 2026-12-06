/** Content bounding box of an opaque review PNG.
 * Official exports are flattened onto the canvas colour, so alpha cannot find
 * the diagram. Instead, a pixel is content when its colour differs from the
 * canvas by more than a small threshold (sum of absolute RGB differences).
 * Node standard library only: zlib plus the five PNG scanline filters.
 */
import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';

const SIGNATURE = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);

/** Decode a non-interlaced 8-bit RGB or RGBA PNG into { width, height, channels, pixels }. */
export function decodePng(buffer) {
  if (!buffer.subarray(0, 8).equals(SIGNATURE)) throw new Error('Not a PNG');
  let offset = 8;
  let header;
  const data = [];
  while (offset < buffer.length) {
    const length = buffer.readUInt32BE(offset);
    const type = buffer.toString('latin1', offset + 4, offset + 8);
    const body = buffer.subarray(offset + 8, offset + 8 + length);
    if (type === 'IHDR') {
      header = {
        width: body.readUInt32BE(0), height: body.readUInt32BE(4),
        depth: body[8], colorType: body[9], interlace: body[12],
      };
    } else if (type === 'IDAT') {
      data.push(body);
    } else if (type === 'IEND') {
      break;
    }
    offset += 12 + length;
  }
  if (!header) throw new Error('PNG has no IHDR');
  const channels = { 2: 3, 6: 4 }[header.colorType];
  if (header.depth !== 8 || !channels || header.interlace !== 0) {
    throw new Error(`Unsupported PNG: depth ${header.depth}, colour type ${header.colorType}, interlace ${header.interlace}`);
  }
  const { width, height } = header;
  const stride = width * channels;
  const raw = inflateSync(Buffer.concat(data));
  if (raw.length !== height * (stride + 1)) throw new Error('PNG data length does not match its size');
  const pixels = Buffer.alloc(height * stride);
  for (let y = 0; y < height; y += 1) {
    const filter = raw[y * (stride + 1)];
    const source = y * (stride + 1) + 1;
    const row = y * stride;
    const previous = row - stride;
    for (let x = 0; x < stride; x += 1) {
      const left = x >= channels ? pixels[row + x - channels] : 0;
      const up = y > 0 ? pixels[previous + x] : 0;
      const upLeft = y > 0 && x >= channels ? pixels[previous + x - channels] : 0;
      let predicted;
      switch (filter) {
        case 0: predicted = 0; break;
        case 1: predicted = left; break;
        case 2: predicted = up; break;
        case 3: predicted = (left + up) >> 1; break;
        case 4: {
          const estimate = left + up - upLeft;
          const pa = Math.abs(estimate - left);
          const pb = Math.abs(estimate - up);
          const pc = Math.abs(estimate - upLeft);
          predicted = pa <= pb && pa <= pc ? left : pb <= pc ? up : upLeft;
          break;
        }
        default: throw new Error(`Unknown PNG filter ${filter} on row ${y}`);
      }
      pixels[row + x] = (raw[source + x] + predicted) & 255;
    }
  }
  return { width, height, channels, pixels };
}

export function hexToRgb(hex) {
  const match = /^#?([0-9a-f]{6})$/i.exec(hex);
  if (!match) throw new Error(`Not a #RRGGBB colour: ${hex}`);
  const value = Number.parseInt(match[1], 16);
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255];
}

/**
 * Bounding box { x, y, width, height } of pixels that differ from `canvas`
 * by more than `threshold`, within rows [0, maxY). Throws when nothing differs.
 */
export function contentBox(image, canvas, { threshold = 24, maxY = image.height } = {}) {
  const { width, channels, pixels } = image;
  const rows = Math.min(maxY, image.height);
  let minX = width, minY = rows, maxX = -1, maxYFound = -1;
  for (let y = 0; y < rows; y += 1) {
    const row = y * width * channels;
    for (let x = 0; x < width; x += 1) {
      const i = row + x * channels;
      const distance = Math.abs(pixels[i] - canvas[0]) + Math.abs(pixels[i + 1] - canvas[1]) + Math.abs(pixels[i + 2] - canvas[2]);
      if (distance > threshold) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxYFound) maxYFound = y;
      }
    }
  }
  if (maxX < 0) throw new Error('PNG has no content that differs from the canvas');
  return { x: minX, y: minY, width: maxX - minX + 1, height: maxYFound - minY + 1 };
}

export function pngContentBox(path, canvasHex, options) {
  return contentBox(decodePng(readFileSync(path)), hexToRgb(canvasHex), options);
}
