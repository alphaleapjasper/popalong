import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, UnsignedByteType, Vector3, Vector4, type IUniform } from 'three';
import table from '../data/surfaces.json';
import { fileSize, surfaceFile } from '../data/files';

/** Every surface there is, in the order the models number them. See studio/surfaces. */
export const SURFACES = table;
export type SurfaceName = (typeof table)[number]['name'];

export const surfaceNumber = (name: SurfaceName): number => SURFACES.findIndex((s) => s.name === name);

/** Living and weathered things have ragged edges where one colour meets another. Paint does not. */
const RAGGED: Readonly<Record<string, number>> = { fur: 0.9, fleece: 0.7, feather: 0.7, bark: 0.9, moss: 1, rock: 0.7, skin: 0.5, scales: 0.7, fishscale: 0.5, leaf: 0.4, coral: 0.6, soil: 1, sand: 0.8, regolith: 0.8, plaster: 0.3, wood: 0.15, ember: 0.8 };
const LAYERS = SURFACES.length;
/** Perfectly smooth things, such as glass, have no picture. They come last in the list. */
export const pictured = SURFACES.filter(({ bump }) => bump > 0).map(({ name }) => name);
/** At most this many are handed to the graphics chip at once. */
const AT_ONCE = 6;

/** Side of one surface, in pixels. */
const side = (): number => (fileSize() === 'small' ? 256 : 512);

function makeStack(): DataArrayTexture {
  const size = side();
  // Until a surface arrives it is perfectly smooth.
  const stack = new DataArrayTexture(new Uint8Array(size * size * 4 * pictured.length).fill(128), size, size, pictured.length);
  stack.format = RGBAFormat;
  stack.type = UnsignedByteType;
  stack.wrapS = stack.wrapT = RepeatWrapping;
  stack.magFilter = LinearFilter;
  stack.minFilter = LinearMipmapLinearFilter;
  stack.generateMipmaps = true;
  stack.anisotropy = 4;
  // Only layers on this list are handed over, and one that never was is not smooth but pitch black.
  for (let i = 0; i < pictured.length; i += 1) stack.addLayerUpdate(i);
  stack.needsUpdate = true;
  return stack;
}

export interface SurfaceUniforms {
  readonly uSurfaces: IUniform<DataArrayTexture | null>;
  /** Repeats per unit, how bumpy, how much its colour varies, how much its shine varies. */
  readonly uKinds: IUniform<Vector4[]>;
  /** Light that comes through it, how much its hue drifts, how ragged its edges are. */
  readonly uKindsMore: IUniform<Vector3[]>;
}

export const surfaceUniforms: SurfaceUniforms = {
  uSurfaces: { value: null },
  uKinds: { value: SURFACES.map((s) => new Vector4(s.repeat, s.bump, s.tint, s.spread)) },
  uKindsMore: { value: SURFACES.map((s) => new Vector3(s.through, s.drift, RAGGED[s.name] ?? 0)) },
};

/** Four grey pictures side by side become the four channels of one. */
function unpack({ data, width }: ImageData, into: Uint8Array): void {
  const size = width / 2;
  for (let y = 0; y < size; y += 1)
    for (let x = 0; x < size; x += 1) {
      const to = (y * size + x) * 4;
      const top = (y * width + x) * 4;
      const low = ((y + size) * width + x) * 4;
      into[to] = data[top] ?? 128;
      into[to + 1] = data[top + size * 4] ?? 128;
      into[to + 2] = data[low] ?? 128;
      into[to + 3] = data[low + size * 4] ?? 128;
    }
}

/** Fetches the surfaces, the ones on the bookcase first. Everything can be drawn without them, only smoother. */
export async function loadSurfaces(print: (job: () => void) => Promise<void>, first: readonly SurfaceName[] = []): Promise<void> {
  const stack = makeStack();
  surfaceUniforms.uSurfaces.value = stack;
  const size = side();
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size * 2;
  const pen = canvas.getContext('2d', { willReadFrequently: true });
  if (!pen) return;
  const names = [...first, ...pictured.filter((name) => !first.includes(name))];
  for (let i = 0; i < names.length; i += AT_ONCE) {
    const some = names.slice(i, i + AT_ONCE);
    const pictures = await Promise.all(
      some.map(async (name) => {
        try {
          const response = await fetch(surfaceFile(name));
          return response.ok ? await createImageBitmap(await response.blob(), { colorSpaceConversion: 'none' }) : null;
        } catch {
          return null;
        }
      }),
    );
    pictures.forEach((picture, j) => {
      const layer = surfaceNumber(some[j] ?? 'plain');
      if (!picture) return;
      pen.drawImage(picture, 0, 0);
      picture.close();
      unpack(pen.getImageData(0, 0, size * 2, size * 2), (stack.image.data as Uint8Array).subarray(layer * size * size * 4, (layer + 1) * size * size * 4));
      stack.addLayerUpdate(layer);
    });
    await print(() => (stack.needsUpdate = true));
  }
}

/** Reads a surface from three sides at once, so that nothing needs its texture laid out by hand. */
export const SURFACE_LOOKUP = /* glsl */ `
uniform highp sampler2DArray uSurfaces;
uniform vec4 uKinds[${LAYERS}];
uniform vec3 uKindsMore[${LAYERS}];
struct Hide { vec3 slope; float tone; float high; float spread; vec3 more; };
vec3 grainward(vec3 p, float axis) { return axis < 0.5 ? p : axis < 1.5 ? p.yxz : p.xzy; }
Hide hideOf(float coded, vec3 p, vec3 n, vec3 dx, vec3 dy) {
  float axis = floor(coded / 64.0 + 0.004);
  int kind = int(coded - axis * 64.0 + 0.5);
  float layer = float(kind);
  vec4 k = uKinds[kind];
  p = grainward(p, axis) * k.x;
  dx = grainward(dx, axis) * k.x;
  dy = grainward(dy, axis) * k.x;
  n = grainward(n, axis);
  // One side is a clear winner nearly everywhere, or bricks would be seen double on a slope.
  vec3 w = abs(n) * vec3(1.0, 1.2, 1.07);
  w *= w;
  w *= w;
  w *= w;
  w /= w.x + w.y + w.z;
  w = max(w - 0.06, 0.0);
  w /= w.x + w.y + w.z;
  vec3 slope = vec3(0.0);
  vec2 look = vec2(0.0);
  if (w.x > 0.0) { vec4 a = textureGrad(uSurfaces, vec3(p.zy, layer), dx.zy, dy.zy); slope += vec3(0.0, a.g * 2.0 - 1.0, 1.0 - a.r * 2.0) * w.x; look += a.ba * w.x; }
  if (w.y > 0.0) {
    // Tiles and thatch always run down the slope of a roof.
    bool roof = kind == ${surfaceNumber('shingle')} || kind == ${surfaceNumber('thatch')};
    bool across = roof && abs(n.x) > abs(n.z);
    float down = roof ? -sign(across ? n.x : n.z) : 1.0;
    vec2 turn = vec2(1.0, down);
    vec4 a = across ? textureGrad(uSurfaces, vec3(p.zx * turn, layer), dx.zx * turn, dy.zx * turn) : textureGrad(uSurfaces, vec3(p.xz * turn, layer), dx.xz * turn, dy.xz * turn);
    vec2 lean = vec2(1.0 - a.r * 2.0, (a.g * 2.0 - 1.0) * down);
    slope += (across ? vec3(lean.y, 0.0, lean.x) : vec3(lean.x, 0.0, lean.y)) * w.y;
    look += a.ba * w.y;
  }
  if (w.z > 0.0) { vec4 a = textureGrad(uSurfaces, vec3(p.xy, layer), dx.xy, dy.xy); slope += vec3(1.0 - a.r * 2.0, a.g * 2.0 - 1.0, 0.0) * w.z; look += a.ba * w.z; }
  return Hide(grainward(slope, axis) * k.y, 1.0 + (look.x * 2.0 - 1.0) * k.z, look.y, k.w, uKindsMore[kind]);
}
`;
