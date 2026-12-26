import { AdditiveBlending, Mesh, PlaneGeometry, ShaderMaterial, type Color } from 'three';

/** A light that shines straight at us, with rays: a lamp, or the sun in a mirror. It always turns its face to the reader, and nothing is drawn while it is off. */
export class Glow {
  readonly mesh: Mesh<PlaneGeometry, ShaderMaterial>;

  constructor(colour: Color, wide: number, rays = 0.5) {
    this.mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uOn: { value: 0 }, uColour: { value: colour } }, defines: { WIDE: wide.toFixed(3), RAYS: rays.toFixed(3) },
      // A little closer to us than it really is, so that the lamp itself does not hide it.
      vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy * 2.0; vec4 at = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); at.xyz *= 0.985; at.xy += position.xy * WIDE; gl_Position = projectionMatrix * at; }',
      fragmentShader: 'uniform float uOn; uniform vec3 uColour; varying vec2 vAt; void main() { float d = length(vAt); float rays = pow(max(0.0, 1.0 - abs(vAt.x * vAt.y) * 60.0), 3.0) * exp(-d * 4.0); gl_FragColor = vec4((uColour * exp(-d * d * 30.0) + vec3(1.0) * exp(-d * d * 260.0) * 4.0 + uColour * rays * RAYS) * uOn * smoothstep(1.0, 0.8, d), 1.0); }',
    }));
    this.mesh.renderOrder = 5;
    this.mesh.visible = false;
  }

  set strength(on: number) {
    this.mesh.visible = on > 0.01;
    (this.mesh.material.uniforms.uOn as { value: number }).value = on;
  }
}
