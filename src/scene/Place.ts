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
  Vector4,
  type DataTexture,
  type IUniform,
} from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { placeFile, type PlacePart } from '../data/files';
import { PLACES, type PlaceDef } from '../data/places';
import { UNGRADE } from './grade';
import { CURL, curlUniforms, type Curl } from './matter';

/** The nearest thing that can be told apart in the picture of depths. The same number is in studio/places/develop.py. */
const NEAREST = 2;
/** Whatever is further away than this is painted on the sky. */
const HORIZON = 52;
/** How dark a shadow is that falls on the picture. */
const SHADE = 0.6;

async function pictureOf(url: string): Promise<Texture> {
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

/** Where the camera stood, and which way it looked. */
function standpoint(pitch: number, far: number): Matrix4 {
  const lean = (pitch * Math.PI) / 180;
  const eye = new Vector3(0, Math.sin(lean) * far, Math.cos(lean) * far);
  return new Matrix4().lookAt(eye, new Vector3(), new Vector3(0, 1, 0)).setPosition(eye);
}

/** Puts every point of the picture back where it was when it was taken, so that things pass in front of each other as the reader looks round. */
function relief({ pitch, far, frame, grid: [across, down] }: PlaceDef, depths: Uint16Array): BufferGeometry {
  const seen = standpoint(pitch, far);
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

/** Shows a photograph just as it was developed, whatever the camera of the app does to everything else. `fades` takes how solid it is from the points. */
export function photograph(picture: Texture, fades = false): ShaderMaterial {
  return new ShaderMaterial({
    side: DoubleSide,
    transparent: fades,
    depthWrite: !fades,
    uniforms: { uPicture: { value: picture } },
    vertexShader: `varying vec2 vUv; ${fades ? 'attribute float solid; varying float vSolid;' : ''} void main() { vUv = uv; ${fades ? 'vSolid = solid;' : ''} gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D uPicture;
      varying vec2 vUv;
      ${fades ? 'varying float vSolid;' : ''}
      ${UNGRADE}
      void main() {
        gl_FragColor = vec4(ungraded(texture2D(uPicture, vUv).rgb), ${fades ? 'smoothstep(0.0, 1.0, vSolid)' : '1.0'});
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

/** Catches the shadows that fall beside the book. In the evening they are longer than the ground that catches them, so they fade away. */
function fadingShade(): ShadowMaterial {
  const material = new ShadowMaterial({ color: new Color('#0a0d16'), opacity: SHADE, depthWrite: false });
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vLying;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLying = position.xy;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vLying;')
      .replace('opacity * ( 1.0 - getShadowMask() )', 'opacity * ( 1.0 - getShadowMask() ) * smoothstep(-4.3, -1.6, vLying.y) * smoothstep(8.8, 5.5, abs(vLying.x))');
  };
  material.customProgramCacheKey = () => 'fading-shade';
  return material;
}

/** A real place all round the book. It was drawn beforehand, light and all, so showing it costs next to nothing. */
export class Place {
  readonly root = new Group();
  readonly def: PlaceDef;
  /** The light from all round, for whatever stands in it. */
  readonly around: DataTexture;
  /** What is printed on the pages of the book, if it is not part of the picture. */
  readonly page: Texture | null;
  readonly picture: Texture;
  private readonly view: Mesh<BufferGeometry, ShaderMaterial>;

  private constructor(def: PlaceDef, picture: Texture, page: Texture | null, around: DataTexture, depths: Uint16Array) {
    this.def = def;
    this.page = page;
    this.picture = picture;
    this.around = around;
    this.view = new Mesh(relief(def, depths), photograph(picture));
    this.view.frustumCulled = false;
    this.view.renderOrder = 1;
    // Everything else in the picture has its shadows already. Only whatever is alive still needs one.
    const shade = new Mesh(new PlaneGeometry(18, 9), fadingShade());
    shade.rotation.x = -Math.PI / 2;
    shade.position.set(0, 0.05, 0.6);
    shade.receiveShadow = true;
    this.root.add(this.view, shade);
  }

  static async visit(name: string): Promise<Place> {
    const def = PLACES[name];
    if (!def) throw new Error(`Nobody has been to "${name}".`);
    const file = (part: PlacePart): string => placeFile(name, part);
    const [picture, page, around, depths] = await Promise.all([
      pictureOf(file('place.webp')),
      def.print === 'page' ? pictureOf(file('page.webp')) : null,
      new HDRLoader().loadAsync(file('around.hdr')) as Promise<DataTexture>,
      fetch(file('depth.bin')).then(async (response) => {
        if (!response.ok) throw new Error(`${response.status} for the depths of ${name}`);
        return new Uint16Array(await response.arrayBuffer());
      }),
    ]);
    return new Place(def, picture, page, around, depths);
  }

  get textures(): readonly Texture[] {
    return this.page ? [this.picture, this.page] : [this.picture];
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

/**
 * A page with the ground of a place printed on it, which curls like any other. If the page is part of the picture of the
 * place, it shows just what the camera saw there, so that the grass on it seems to stand up.
 */
export function printedPage({ def, page, picture }: Place, side: 'left' | 'right', curl: Curl, height: number): MeshBasicMaterial {
  const { left, right, bottom, top } = def.frame;
  const material = new MeshBasicMaterial({ map: page ?? picture });
  const own: Record<string, IUniform> = { uEye: { value: standpoint(def.pitch, def.far).invert() }, uFrame: { value: new Vector4(left, bottom, right - left, top - bottom) }, uHigh: { value: height } };
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, curlUniforms(curl), own);
    const across = side === 'left' ? '-abs(position.x)' : 'abs(position.x)';
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}\nuniform mat4 uEye;\nuniform float uHigh;\nvarying vec3 vTaken;`)
      .replace('#include <begin_vertex>', 'vec3 transformed = curled(position);')
      .replace('#include <uv_vertex>', page ? `#include <uv_vertex>\nvMapUv = vec2(0.5 + 0.5 * ${across} / uPageWidth, uv.y);` : `#include <uv_vertex>\nvec3 lying = (uEye * vec4(${across}, uHigh, position.z, 1.0)).xyz;\nvTaken = vec3(lying.xy, -lying.z);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${UNGRADE}\nuniform vec4 uFrame;\nvarying vec3 vTaken;`)
      .replace('#include <map_fragment>', page ? '#include <map_fragment>\ndiffuseColor.rgb = ungraded(diffuseColor.rgb);' : 'diffuseColor.rgb = ungraded(texture2D(map, (vTaken.xy / vTaken.z - uFrame.xy) / uFrame.zw).rgb);');
  };
  material.customProgramCacheKey = () => `printed-${side}-${def.print}`;
  return material;
}

/** Catches the shadows of whoever stands on a printed page. */
export function pageShade(): ShadowMaterial {
  return new ShadowMaterial({ color: new Color('#0a0d16'), opacity: SHADE, depthWrite: false });
}
