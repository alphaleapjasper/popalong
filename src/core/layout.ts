import type { Vec3 } from './fold';

/** The proportions of the book. Upright phones get narrower pages so the puppets stay big. */
export interface BookFormat {
  readonly name: 'wide' | 'tall';
  readonly pageWidth: number;
  readonly pageDepth: number;
  readonly sceneryHeight: number;
  readonly puppetScale: number;
  /** Camera angle below the horizon, radians. */
  readonly pitch: number;
}

const WIDE: BookFormat = {
  name: 'wide',
  pageWidth: 3,
  pageDepth: 3.5,
  sceneryHeight: 2.55,
  puppetScale: 1,
  pitch: (33 * Math.PI) / 180,
};

const TALL: BookFormat = {
  name: 'tall',
  pageWidth: 2.15,
  pageDepth: 3.6,
  sceneryHeight: 3.3,
  puppetScale: 1.06,
  pitch: (39 * Math.PI) / 180,
};

export function bookFormat(aspect: number): BookFormat {
  return aspect < 0.95 ? TALL : WIDE;
}

/** Corners that must stay on screen while the book is open. */
export function spreadPoints({ pageWidth: w, pageDepth: d, sceneryHeight: h }: BookFormat): Vec3[] {
  const back = -d * 0.4;
  return [
    { x: -w - 0.08, y: 0, z: d / 2 + 0.08 },
    { x: w + 0.08, y: 0, z: d / 2 + 0.08 },
    { x: -w, y: h, z: back },
    { x: w, y: h, z: back },
  ];
}

export interface Lens {
  /** Vertical field of view in degrees. */
  readonly fov: number;
  readonly pitch: number;
  readonly aspect: number;
}

/** Fractions of the screen kept clear for buttons and words. */
export interface ClearMargins {
  readonly top: number;
  readonly bottom: number;
  readonly side: number;
}

export interface View {
  /** Camera distance from the origin along its line of sight. */
  readonly distance: number;
  /** Lens shift, in screen units from -1 to 1, that centres the book in the clear area. */
  readonly shiftY: number;
  readonly bounds: { readonly left: number; readonly right: number; readonly top: number; readonly bottom: number };
}

function project(points: readonly Vec3[], { fov, pitch, aspect }: Lens, distance: number): View['bounds'] {
  const scale = 1 / Math.tan((fov * Math.PI) / 360);
  const screen = points.map(({ x, y, z }) => {
    const up = y * Math.cos(pitch) - z * Math.sin(pitch);
    const depth = distance - (y * Math.sin(pitch) + z * Math.cos(pitch));
    return { x: (x * scale) / aspect / depth, y: (up * scale) / depth };
  });
  const xs = screen.map((p) => p.x);
  const ys = screen.map((p) => p.y);
  return { left: Math.min(...xs), right: Math.max(...xs), top: Math.max(...ys), bottom: Math.min(...ys) };
}

/** Moves the camera as close as it can while everything stays inside the clear area. */
export function fitView(points: readonly Vec3[], lens: Lens, clear: ClearMargins): View {
  const width = 2 - clear.side * 4;
  const height = 2 - (clear.top + clear.bottom) * 2;
  let near = 4;
  let far = 80;
  for (let i = 0; i < 40; i += 1) {
    const middle = (near + far) / 2;
    const b = project(points, lens, middle);
    const fits = b.right - b.left <= width && b.top - b.bottom <= height;
    if (fits) far = middle;
    else near = middle;
  }
  const bounds = project(points, lens, far);
  const centre = clear.bottom - clear.top;
  return { distance: far, bounds, shiftY: centre - (bounds.top + bounds.bottom) / 2 };
}
