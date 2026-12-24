import { BackSide, Color, Mesh, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Vector3, type Texture, type WebGLRenderer, type WebGLRenderTarget } from 'three';

/** The light that comes from everywhere at once. */
export interface SkyLight {
  /** Overhead, along the horizon, and bounced off the ground. */
  readonly zenith: Color;
  readonly horizon: Color;
  readonly ground: Color;
  readonly sun: Color;
  /** 0 by day, 1 at night. */
  readonly night: number;
}

/** A sky with a sun in it, soft cloud, and the glow round the sun. It is only ever seen in reflections and in shadows. */
const SKY = /* glsl */ `
uniform vec3 uZenith;
uniform vec3 uHorizon;
uniform vec3 uGround;
uniform vec3 uSun;
uniform vec3 uSunAt;
uniform float uNight;
varying vec3 vWay;
float wisps(vec3 p) {
  float f = 0.0, a = 0.5;
  for (int i = 0; i < 4; i++) { f += a * (sin(p.x + sin(p.z * 1.3)) * sin(p.y * 1.1 + sin(p.x * 0.8)) * 0.5 + 0.5); p = p.zxy * 2.03 + 1.7; a *= 0.5; }
  return f;
}
void main() {
  vec3 way = normalize(vWay);
  float up = way.y;
  vec3 sky = mix(uHorizon, uZenith, pow(clamp(up, 0.0, 1.0), 0.45));
  float cloud = smoothstep(0.5, 0.72, wisps(way * vec3(3.0, 7.0, 3.0))) * smoothstep(0.02, 0.35, up);
  sky = mix(sky, (uHorizon + uSun * 0.06) * 1.25, cloud * 0.55 * (1.0 - uNight));
  float near = max(dot(way, uSunAt), 0.0);
  sky += uSun * (0.05 * pow(near, 6.0) + 0.28 * pow(near, 60.0) + 7.0 * smoothstep(0.988, 0.996, near));
  vec3 land = uGround * (0.55 + 0.45 * smoothstep(0.0, -0.5, up));
  gl_FragColor = vec4(mix(land, sky, smoothstep(-0.06, 0.05, up)), 1.0);
}
`;

/** Lights the scene the way a real sky does: a different colour from every side. */
export class Sky {
  private readonly dome: Mesh<SphereGeometry, ShaderMaterial>;
  private readonly room = new Scene();
  private readonly maker: PMREMGenerator;
  private made: WebGLRenderTarget | null = null;

  constructor(renderer: WebGLRenderer, sunAt: Vector3) {
    this.maker = new PMREMGenerator(renderer);
    this.dome = new Mesh(
      new SphereGeometry(10, 32, 20),
      new ShaderMaterial({
        side: BackSide,
        depthWrite: false,
        uniforms: { uZenith: { value: new Color() }, uHorizon: { value: new Color() }, uGround: { value: new Color() }, uSun: { value: new Color() }, uSunAt: { value: sunAt.clone().normalize() }, uNight: { value: 0 } },
        vertexShader: 'varying vec3 vWay; void main() { vWay = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: SKY,
      }),
    );
    this.room.add(this.dome);
  }

  /** Paints the sky afresh and returns what it looks like in every kind of surface, from a mirror to felt. */
  photograph({ zenith, horizon, ground, sun, night }: SkyLight): Texture {
    const { uniforms } = this.dome.material;
    uniforms.uZenith?.value.copy(zenith);
    uniforms.uHorizon?.value.copy(horizon);
    uniforms.uGround?.value.copy(ground);
    uniforms.uSun?.value.copy(sun);
    if (uniforms.uNight) uniforms.uNight.value = night;
    const before = this.made;
    this.made = this.maker.fromScene(this.room, 0.012, 0.1, 30, { size: 128 });
    before?.dispose();
    return this.made.texture;
  }

  dispose(): void {
    this.made?.dispose();
    this.maker.dispose();
    this.dome.geometry.dispose();
    this.dome.material.dispose();
  }
}
