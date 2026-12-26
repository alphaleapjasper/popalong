import { ClampToEdgeWrapping, EquirectangularReflectionMapping, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, PMREMGenerator, Texture, WebGLRenderTarget, type WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { sheetOf } from './Darkroom';

export const models = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

export async function picture(url: string, soft = true): Promise<Texture> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${response.status} for ${url}`);
  const texture = new Texture(await createImageBitmap(await response.blob(), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  texture.minFilter = soft ? LinearMipmapLinearFilter : LinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = soft;
  texture.wrapS = texture.wrapT = ClampToEdgeWrapping;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}

/** All the light there is, from every side. It was written down as a picture, with the sun as bright as it really is. */
export function lightOf(renderer: WebGLRenderer, around: Texture): WebGLRenderTarget {
  const { width, height } = around.image as ImageBitmap;
  const open = new WebGLRenderTarget(width, height, { type: HalfFloatType, depthBuffer: false });
  open.texture.mapping = EquirectangularReflectionMapping;
  const reader = sheetOf('uniform sampler2D uFrom; varying vec2 vUv; void main() { gl_FragColor = vec4((exp2(texture2D(uFrom, vUv).rgb * 11.6444) - 1.0) / 16.0, 1.0); }', { uFrom: { value: around } });
  const before = renderer.getRenderTarget();
  renderer.setRenderTarget(open);
  reader.draw(renderer);
  renderer.setRenderTarget(before);
  const maker = new PMREMGenerator(renderer);
  const light = maker.fromEquirectangular(open.texture);
  maker.dispose();
  open.dispose();
  around.dispose();
  reader.material.dispose();
  return light;
}
