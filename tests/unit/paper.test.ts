import type { BufferAttribute } from 'three';
import { describe, expect, it } from 'vitest';
import { pageGeometry, showWholePicture } from '../../src/scene/paper';

describe('printing a cover', () => {
  const across = (uv: BufferAttribute): number[] => Array.from({ length: uv.count }, (_, i) => uv.getX(i));

  it('shows the middle of the picture, not one half of it', () => {
    const { front } = pageGeometry(2, 3, 0.07);
    showWholePicture(front, 2, 3, 0.8);
    const xs = across(front.getAttribute('uv') as BufferAttribute);
    expect(Math.min(...xs) + Math.max(...xs)).toBeCloseTo(1);
  });

  it('still works on a book that has already been drawn without its cover', () => {
    const { front } = pageGeometry(2, 3, 0.07);
    const uv = front.getAttribute('uv') as BufferAttribute;
    const drawn = uv.version;
    showWholePicture(front, 2, 3, 0.8);
    expect(uv.version).toBeGreaterThan(drawn);
  });
});
