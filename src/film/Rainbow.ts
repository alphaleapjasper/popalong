import { AdditiveBlending, BufferGeometry, Float32BufferAttribute, Mesh, ShaderMaterial, Vector3 } from 'three';

const { cos, PI, sin } = Math;
const RAD = PI / 180;
/** From where to where round the point opposite the sun it is drawn, in degrees. The bow itself is between 40.4 and 42.4. */
const [INNER, OUTER, SIDE, FAR] = [37.5, 44.5, 62, 90];

/** How far it is from the middle of the bow to a drop that sends its light to somebody at `eye`, in degrees. Everybody sees a bow of their own. */
export const roundBow = (way: Vector3, sun: Vector3): number => way.angleTo(sun.clone().negate()) / RAD;

/**
 * A rainbow is not a thing at a place. Every drop of water sends each colour back at its own angle to the sun, so it is always a ring round the
 * point opposite the sun, and only where there are drops: in the last of the rain, and in the mist round a jet of water.
 */
export class Rainbow {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>;
  /** How much rain there still is in the sky, and how much mist, and which way that is. */
  rain = 0;
  mist = 0;
  readonly cloud = new Vector3(0, 0, -1);

  /** `clear` are the degrees from left to right between which there is only sky behind it. */
  constructor(eye: Vector3, sun: Vector3, clear: readonly [number, number]) {
    const axis = sun.clone().negate();
    const up = new Vector3(0, 1, 0).addScaledVector(axis, -axis.y).normalize();
    const side = new Vector3().crossVectors(axis, up);
    const [at, uv, faces]: [number[], number[], number[]] = [[], [], []];
    const n = 72;
    for (let i = 0; i <= n; i += 1) for (const ring of [INNER, OUTER]) {
      const a = ((i / n) * 2 - 1) * SIDE * RAD;
      const way = axis.clone().multiplyScalar(cos(ring * RAD)).addScaledVector(up, sin(ring * RAD) * cos(a)).addScaledVector(side, sin(ring * RAD) * sin(a));
      at.push(...way.multiplyScalar(FAR).add(eye).toArray());
      uv.push(ring, a);
    }
    for (let i = 0; i < n; i += 1) { const k = i * 2; faces.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); }
    const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2));
    shape.setIndex(faces);
    this.mesh = new Mesh(shape, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, side: 2,
      uniforms: { uEye: { value: eye }, uRain: { value: 0 }, uMist: { value: 0 }, uCloud: { value: this.cloud } },
      vertexShader: 'uniform vec3 uEye; varying vec2 vAt; varying vec3 vWay; void main() { vAt = uv; vWay = position - uEye; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform float uRain, uMist; uniform vec3 uCloud; varying vec2 vAt; varying vec3 vWay;
        float hill(float x, float wide) { return exp(-x * x / (wide * wide)); }
        void main() {
          float a = vAt.x;
          // Red is outside. Inside of the bow the sky is a little brighter, because all colours come back there together.
          vec3 light = vec3(hill(a - 42.05, 0.62) + 0.25 * hill(a - 40.35, 0.40), hill(a - 41.45, 0.55), hill(a - 40.75, 0.55)) + 0.10 * smoothstep(41.0, 40.2, a) * smoothstep(37.5, 40.0, a);
          vec3 way = normalize(vWay);
          float round = atan(way.x, -way.z) * 57.2958;
          float sky = uRain * smoothstep(${(clear[0] - 2).toFixed(1)}, ${(clear[0] + 3).toFixed(1)}, round) * (1.0 - smoothstep(${(clear[1] - 5).toFixed(1)}, ${(clear[1] + 1).toFixed(1)}, round));
          float off = acos(clamp(dot(way, normalize(uCloud)), -1.0, 1.0)) * 57.2958;
          gl_FragColor = vec4(light * (sky + uMist * hill(off, 5.5)), 1.0);
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 6;
    this.mesh.visible = false;
  }

  update(): void {
    const { mesh, rain, mist } = this;
    mesh.visible = rain > 0.004 || mist > 0.004;
    (mesh.material.uniforms.uRain as { value: number }).value = rain;
    (mesh.material.uniforms.uMist as { value: number }).value = mist;
  }
}
