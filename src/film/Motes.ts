import { AdditiveBlending, BufferGeometry, Color, Float32BufferAttribute, Points, ShaderMaterial, Vector3 } from 'three';

const { random } = Math;

/** Dust that hangs in the air of a hall. One only sees it where the sun comes in. */
export class Motes {
  readonly points: Points<BufferGeometry, ShaderMaterial>;

  /** `low` and `high` are the corners of the air it is in. The sun comes over the edge of a gate: `gate` is how far behind us that is and how high, `falls` how much lower the light is a metre further in. */
  constructor(many: number, low: Vector3, high: Vector3, gate: readonly [number, number], falls: number, colour: Color) {
    const at = Array.from({ length: many }, () => [low.x + random() * (high.x - low.x), low.y + random() * (high.y - low.y), low.z + random() * (high.z - low.z)]).flat();
    const geometry = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('seed', new Float32BufferAttribute(Array.from({ length: many }, () => random()), 1));
    this.points = new Points(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false,
      uniforms: { uTime: { value: 0 }, uHigh: { value: 700 }, uColour: { value: colour }, uLow: { value: low }, uSize: { value: high.clone().sub(low) } },
      defines: { GATE: gate[0].toFixed(3), LINTEL: gate[1].toFixed(3), FALLS: falls.toFixed(4) },
      vertexShader: /* glsl */ `
        attribute float seed; uniform float uTime, uHigh; uniform vec3 uLow, uSize; varying float vLight;
        void main() {
          float t = uTime * (0.6 + 0.8 * seed), a = seed * 40.0;
          vec3 p = position + vec3(sin(t * 0.21 + a) * 0.35 + uTime * 0.018, sin(t * 0.33 + a * 1.7) * 0.18 - uTime * 0.011 * seed, cos(t * 0.17 + a * 0.6) * 0.35);
          p = uLow + mod(p - uLow, uSize);
          vec4 at = modelViewMatrix * vec4(p, 1.0);
          float wide = (0.0016 + 0.0022 * seed * seed) * projectionMatrix[1][1] * uHigh / -at.z;
          gl_PointSize = max(wide, 1.4);
          // They turn, and flash when one of their sides faces the sun.
          float turn = 0.35 + 0.65 * pow(0.5 + 0.5 * sin(t * (1.1 + seed) + a * 3.0), 3.0);
          float sunny = smoothstep(0.12, -0.12, p.y - (LINTEL - (GATE - p.z) * FALLS));
          vLight = min(1.0, wide * wide / 2.0) * turn * sunny * smoothstep(0.6, 1.6, -at.z);
          gl_Position = projectionMatrix * at;
        }`,
      fragmentShader: 'uniform vec3 uColour; varying float vLight; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float d = dot(p, p); if (d > 1.0 || vLight < 0.004) discard; gl_FragColor = vec4(uColour * vLight * (1.0 - d), 1.0); }',
    }));
    this.points.frustumCulled = false;
    this.points.renderOrder = 6;
  }

  update(time: number): void {
    (this.points.material.uniforms.uTime as { value: number }).value = time;
  }
}
