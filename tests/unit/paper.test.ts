import type { BufferAttribute, BufferGeometry } from 'three';
import { describe, expect, it } from 'vitest';
import { boardGeometry, pageGeometry, showWholePicture } from '../../src/scene/paper';

const along = (geometry: BufferGeometry, name: string, axis: 'getX' | 'getY' | 'getZ'): number[] => {
  const attribute = geometry.getAttribute(name) as BufferAttribute;
  return Array.from({ length: attribute.count }, (_, i) => attribute[axis](i));
};

describe('cutting a page', () => {
  it('is the size it was asked to be, hinged at the gutter', () => {
    const { front } = pageGeometry(3, 3.5, 0.02);
    expect(Math.min(...along(front, 'position', 'getX'))).toBe(0);
    expect(Math.max(...along(front, 'position', 'getX'))).toBeCloseTo(3);
    expect(Math.max(...along(front, 'position', 'getZ'))).toBeCloseTo(1.75);
  });

  it('prints one side facing up and the other facing down', () => {
    const { front, back } = pageGeometry(3, 3.5, 0.02);
    expect(along(front, 'normal', 'getY').every((y) => y === 1)).toBe(true);
    expect(along(back, 'normal', 'getY').every((y) => y === -1)).toBe(true);
  });

  it('has enough creases to curl smoothly', () => {
    expect(new Set(along(pageGeometry(3, 3.5, 0.02).front, 'position', 'getX')).size).toBeGreaterThan(20);
  });

  it('gives the boards of the cover their full thickness', () => {
    const ys = along(boardGeometry(3, 3.6, 0.1), 'position', 'getY');
    expect(Math.max(...ys) - Math.min(...ys)).toBeCloseTo(0.1);
  });
});

describe('printing a cover', () => {
  it('shows the middle of the picture on a narrow book, and does not squash it', () => {
    const { front } = pageGeometry(2, 3.6, 0.01);
    showWholePicture(front, 2, 3.6, 0.84);
    const us = along(front, 'uv', 'getX');
    const [left, right] = [Math.min(...us), Math.max(...us)];
    expect(left + right).toBeCloseTo(1);
    expect(right - left).toBeCloseTo(2 / 3.6 / 0.84);
  });

  it('still works on a book that has already been drawn without its cover', () => {
    const { front } = pageGeometry(2, 3, 0.07);
    const uv = front.getAttribute('uv') as BufferAttribute;
    const drawn = uv.version;
    showWholePicture(front, 2, 3, 0.8);
    expect(uv.version).toBeGreaterThan(drawn);
  });
});
