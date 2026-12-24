import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  Group,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  ShaderMaterial,
  ShadowMaterial,
  SRGBColorSpace,
  Texture,
  Vector3,
  type DataTexture,
} from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { placeFile } from '../data/files';
import { PLACES, type PlaceDef } from '../data/places';
import { UNGRADE } from './grade';
import { CURL, curlUniforms, type Curl } from './matter';

/** The nearest thing that can be told apart in the picture of depths. The same number is in studio/places/develop.py. */
const NEAREST = 2;
/** Whatever is further away than this is painted on the sky. */
const HORIZON = 52;
/** How dark a shadow is that falls on the picture. */
const SHADE = 0.6;

const isPlace = (scenery: string): boolean => scenery in PLACES;

async function photograph(url: string): Promise<Texture> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${response.status} for ${url}`);
  const texture = new Texture(await createImageBitmap(await response.blob(), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  texture.colorSpace = SRGBColorSpace;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.anisotropy = 8;
  texture.needsUpdate = true;
  return texture;
}

/** Puts every point of the picture back where it was when it was taken, so that things pass in front of each other as the reader looks round. */
function relief({ pitch, far, frame, grid: [across, down] }: PlaceDef, depths: Uint16Array): BufferGeometry {
  const lean = (pitch * Math.PI) / 180;
  const eye = new Vector3(0, Math.sin(lean) * far, Math.cos(lean) * far);
  const seen = new Matrix4().lookAt(eye, new Vector3(), new Vector3(0, 1, 0)).setPosition(eye);
  const points = new Float32Array(across * down * 3);
  const uvs = new Float32Array(across * down * 2);
  const at = new Vector3();
  for (let j = 0; j < down; j += 1)
    for (let i = 0; i < across; i += 1) {
      const k = j * across + i;
      const [u, v] = [i / (across - 1), 1 - j / (down - 1)];
      const z = Math.min(HORIZON, (NEAREST * 65535) / Math.max(1, depths[k] ?? 1));
      at.set((frame.left + (frame.right - frame.left) * u) * z, (frame.bottom + (frame.top - frame.bottom) * v) * z, -z).applyMatrix4(seen).toArray(points, k * 3);
      uvs.set([u, v], k * 2);
    }
  const faces = new Uint32Array((across - 1) * (down - 1) * 6);
  let n = 0;
  for (let j = 0; j < down - 1; j += 1)
    for (let i = 0; i < across - 1; i += 1) {
      const a = j * across + i;
      faces.set([a, a + across, a + 1, a + 1, a + across, a + across + 1], n);
      n += 6;
    }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(points, 3));
  geometry.setAttribute('uv', new BufferAttribute(uvs, 2));
  geometry.setIndex(new BufferAttribute(faces, 1));
  return geometry;
}

/** A real place all round the book. It was drawn beforehand, light and all, so showing it costs next to nothing. */
export class Place {
  readonly root = new Group();
  readonly def: PlaceDef;
  /** The light from all round, for whatever stands in it. */
  readonly around: DataTexture;
  /** What is printed on the pages of the book. */
  readonly page: Texture;
  private readonly view: Mesh<BufferGeometry, ShaderMaterial>;

  private constructor(def: PlaceDef, picture: Texture, page: Texture, around: DataTexture, depths: Uint16Array) {
    this.def = def;
    this.page = page;
    this.around = around;
    this.view = new Mesh(
      relief(def, depths),
      new ShaderMaterial({
        side: DoubleSide,
        uniforms: { uPicture: { value: picture }, uShown: { value: 0 } },
        vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: /* glsl */ `
          uniform sampler2D uPicture;
          varying vec2 vUv;
          ${UNGRADE}
          void main() {
            gl_FragColor = vec4(ungraded(texture2D(uPicture, vUv).rgb), 1.0);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      }),
    );
    this.view.frustumCulled = false;
    this.view.renderOrder = 1;
    // Everything else in the picture has its shadows already. Only whatever is alive still needs one.
    const shade = new Mesh(new PlaneGeometry(18, 9), new ShadowMaterial({ color: new Color('#0a0d16'), opacity: SHADE, depthWrite: false }));
    shade.rotation.x = -Math.PI / 2;
    shade.position.set(0, 0.05, 0.6);
    shade.receiveShadow = true;
    this.root.add(this.view, shade);
  }

  /** Whether a page has a place of its own. */
  static has = isPlace;

  static async visit(scenery: string): Promise<Place> {
    const def = PLACES[scenery];
    if (!def) throw new Error(`Nobody has been to "${scenery}".`);
    const [picture, page, around, depths] = await Promise.all([
      photograph(placeFile(scenery, 'place.webp')),
      photograph(placeFile(scenery, 'page.webp')),
      new HDRLoader().loadAsync(placeFile(scenery, 'around.hdr')) as Promise<DataTexture>,
      fetch(placeFile(scenery, 'depth.bin')).then(async (response) => {
        if (!response.ok) throw new Error(`${response.status} for the depths of ${scenery}`);
        return new Uint16Array(await response.arrayBuffer());
      }),
    ]);
    return new Place(def, picture, page, around, depths);
  }

  get textures(): readonly Texture[] {
    return [this.view.material.uniforms.uPicture?.value as Texture, this.page];
  }

  dispose(): void {
    this.root.removeFromParent();
    for (const texture of [...this.textures, this.around]) texture.dispose();
    this.root.traverse((thing) => {
      if (!(thing instanceof Mesh)) return;
      (thing.geometry as BufferGeometry).dispose();
      (thing.material as ShaderMaterial).dispose();
    });
  }
}

/** A page with the ground of a place printed on it, which curls like any other. `left` and `right` each show their half. */
export function printedPage(picture: Texture, side: 'left' | 'right', curl: Curl): MeshBasicMaterial {
  const material = new MeshBasicMaterial({ map: picture });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, curlUniforms(curl));
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}`)
      .replace('#include <begin_vertex>', 'vec3 transformed = curled(position);')
      .replace('#include <uv_vertex>', `#include <uv_vertex>\nvMapUv = vec2(0.5 + ${side === 'left' ? '-' : ''}0.5 * abs(position.x) / uPageWidth, uv.y);`);
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${UNGRADE}`).replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = ungraded(diffuseColor.rgb);');
  };
  material.customProgramCacheKey = () => `printed-${side}`;
  return material;
}

/** Catches the shadows of whoever stands on a printed page. */
export function pageShade(): ShadowMaterial {
  return new ShadowMaterial({ color: new Color('#0a0d16'), opacity: SHADE, depthWrite: false });
}
