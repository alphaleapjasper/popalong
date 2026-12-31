/** The brightest tint there is. A tint is kept as a small picture of square roots, so that dark ones are as exact as light ones. */
export const TOP = 4;

/** Where the nose and the end of the tail are, across the photograph. */
export interface Body {
  readonly nose: number;
  readonly tail: number;
}

/** How far a place is from the nose, from 0 to 1 at the end of the tail. */
export const wayOf = (x: number, { nose, tail }: Body): number => (nose - x) / (nose - tail);

/** A screen shows light in steps that look equal. Colours are only multiplied correctly as real amounts of light. */
const LIGHT = Float32Array.from({ length: 256 }, (_, i) => {
  const v = i / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
});

const shown = (light: number): number => {
  const v = Math.min(1, Math.max(0, light));
  return 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
};

/**
 * Coco cut out of the photograph, in another colour, point by point, for computers without a graphics chip. All three are pictures of
 * the same size, in red, green, blue and alpha. Light, shadow and every scale stay those of the photograph.
 */
export function dye(photo: Uint8ClampedArray, skin: Uint8ClampedArray, tint?: Uint8ClampedArray): Uint8ClampedArray<ArrayBuffer> {
  if (photo.length !== skin.length || (tint && photo.length !== tint.length)) throw new Error('The photograph, the skin and the tint have to be the same size.');
  const dyed = new Uint8ClampedArray(photo);
  for (let i = 0; i < photo.length; i += 4) {
    const solid = skin[i]! / 255;
    dyed[i + 3] = skin[i]!;
    if (!solid || !tint) continue;
    for (let c = i; c < i + 3; c += 1) {
      const times = (tint[c]! / 255) ** 2 * TOP;
      dyed[c] = shown(LIGHT[photo[c]!]! * (1 + (times - 1) * solid));
    }
  }
  return dyed;
}
