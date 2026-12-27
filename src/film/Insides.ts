import { BoxGeometry, CatmullRomCurve3, CircleGeometry, Color, CylinderGeometry, ExtrudeGeometry, Group, InstancedMesh, LatheGeometry, Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Path, PlaneGeometry, PointLight, ShaderMaterial, Shape, SphereGeometry, TorusGeometry, TubeGeometry, Vector2, Vector3, type BufferGeometry, type Material, type Object3D } from 'three';
import { ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { cos, max, min, PI, random, sin } = Math;
/** The window in the side of the engine, in metres on its plan: from back to front, from low to high, and how round its corners are. It looks out to the engine's right. */
export const WINDOW = { back: -1.86, front: 1.38, low: 0.70, high: 2.02, round: 0.16 } as const;
/** The skin of the engine there, and the wall behind the tank. */
const [SKIN, WALL] = [-1.27, -0.18];
/** The tank: from back to front, from low to high, and how deep it is. */
const TANK = { back: -1.70, front: 0.18, low: 0.80, high: 1.90, near: -1.16, far: -0.34 } as const;
/** The middle of the pump, and how large its wheel is. */
const PUMP = { at: new Vector3(-0.92, 1.14, 0.80), wheel: 0.27 } as const;
/** Where the hose is screwed on, and where water comes in. */
export const OUTLET = new Vector3(-1.44, 0.94, 1.16);
export const INLET = new Vector3(-1.40, 0.62, -2.05);

const rounded = (x0: number, x1: number, y0: number, y1: number, r: number, into: Shape | Path): Shape | Path => {
  into.moveTo(x0 + r, y0).lineTo(x1 - r, y0).absarc(x1 - r, y0 + r, r, -PI / 2, 0, false).lineTo(x1, y1 - r).absarc(x1 - r, y1 - r, r, 0, PI / 2, false);
  return into.lineTo(x0 + r, y1).absarc(x0 + r, y1 - r, r, PI / 2, PI, false).lineTo(x0, y0 + r).absarc(x0 + r, y0 + r, r, PI, PI * 1.5, false);
};

/** Cuts the window out of everything that `body` is made of. Whatever is behind the skin there goes as well. */
export function cutWindow(body: Object3D): (toBody: Matrix4) => void {
  const uniform = { value: new Matrix4() };
  const { back, front, low, high, round } = WINDOW;
  const seen = new Set<Material>();
  body.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const material = o.material as MeshStandardMaterial;
    if (seen.has(material) || !material.isMeshStandardMaterial) return;
    seen.add(material);
    const [before, key] = [material.onBeforeCompile.bind(material), material.customProgramCacheKey.bind(material)];
    material.onBeforeCompile = (shader, renderer) => {
      before(shader, renderer);
      shader.uniforms.uToBody = uniform;
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'uniform mat4 uToBody; varying vec3 vPlan;\nvoid main() {\n  vPlan = (uToBody * modelMatrix * vec4(position, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', `varying vec3 vPlan;\nvoid main() {
        vec2 corner = abs(vPlan.zy - vec2(${((back + front) / 2).toFixed(3)}, ${((low + high) / 2).toFixed(3)})) - vec2(${((front - back) / 2 - round).toFixed(3)}, ${((high - low) / 2 - round).toFixed(3)});
        if (vPlan.x < 0.05 && length(max(corner, 0.0)) + min(max(corner.x, corner.y), 0.0) < ${(round + 0.03).toFixed(3)}) discard;`);
    };
    material.customProgramCacheKey = () => `${key()}-window`;
    material.needsUpdate = true;
  });
  return (toBody) => uniform.value.copy(toBody);
}

/** What is inside a fire engine: a tank full of water, a pump with a wheel that throws it out, and pipes from one to the other. */
export class Insides {
  readonly group = new Group();
  /** How full the tank is, from 0 to 1. */
  level = 0.86;
  /** How fast the pump wants to turn, in turns a second. */
  turns = 0;
  private fast = 0;
  private readonly wheel = new Group();
  private readonly needle = new Mesh(new BoxGeometry(0.006, 0.062, 0.005), new MeshStandardMaterial({ color: '#b01a10', roughness: 0.4 }));
  private pressure: Spring = still(0);
  private readonly water: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly bubbles: InstancedMesh;
  private readonly rising: { readonly at: Vector3; speed: number; size: number; wobble: number }[] = [];
  /** The water leans when the engine does, and slops to and fro afterwards. */
  private slop: Spring = still(0);
  private swell = 0;
  private readonly flow = { value: 0 };
  readonly lamp = new PointLight(new Color(1, 0.93, 0.82), 2.6, 3.4, 1.7);

  constructor() {
    const { group } = this;
    const metal = (color: Color, rough: number, metalness = 1): MeshStandardMaterial => { const m = new MeshStandardMaterial({ color, roughness: rough, metalness }); tame(m, 9); return m; };
    const [steel, chrome, brass, red, dark, cream] = [metal(new Color(0.42, 0.43, 0.44), 0.42), metal(new Color(0.78, 0.79, 0.80), 0.14), metal(new Color(0.74, 0.50, 0.20), 0.24), metal(new Color(0.42, 0.014, 0.010), 0.30, 0), metal(new Color(0.022, 0.023, 0.025), 0.5, 0.2), metal(new Color(0.62, 0.58, 0.48), 0.55, 0)];
    const add = (shape: BufferGeometry, material: Material, at?: Vector3, turn?: Vector3): Mesh => { const m = new Mesh(shape, material); if (at) m.position.copy(at); if (turn) m.rotation.set(turn.x, turn.y, turn.z); m.receiveShadow = false; m.castShadow = false; group.add(m); return m; };
    const v = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);
    const { back, front, low, high, round } = WINDOW;
    // The room behind the window. Everything that is cut is painted cream, so that one sees that it was cut.
    const [long, tall, deep, mid] = [front - back, high - low, WALL - SKIN, (WALL + SKIN) / 2];
    add(new PlaneGeometry(long, tall), cream, v(WALL, (low + high) / 2, (front + back) / 2), v(0, -PI / 2, 0));
    add(new PlaneGeometry(long, deep), steel, v(mid, low, (front + back) / 2), v(-PI / 2, 0, PI / 2));
    add(new PlaneGeometry(long, deep), cream, v(mid, high, (front + back) / 2), v(PI / 2, 0, PI / 2));
    add(new PlaneGeometry(deep, tall), cream, v(mid, (low + high) / 2, back), v(0, 0, 0));
    add(new PlaneGeometry(deep, tall), cream, v(mid, (low + high) / 2, front), v(0, PI, 0));
    const rim = rounded(back - 0.055, front + 0.055, low - 0.055, high + 0.055, round + 0.05, new Shape()) as Shape;
    rim.holes.push(rounded(back + 0.004, front - 0.004, low + 0.004, high - 0.004, round, new Path()) as Path);
    // Shapes are drawn to the right and up: turned round, right is towards the front.
    const frame = add(new ExtrudeGeometry(rim, { depth: 0.05, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 3, curveSegments: 14 }), chrome, v(SKIN - 0.004, 0, 0), v(0, -PI / 2, 0));
    frame.castShadow = true;
    const bolts = 22;
    const bolt = new InstancedMesh(new SphereGeometry(0.011, 10, 6), steel, bolts);
    for (let i = 0; i < bolts; i += 1) { const t = i / bolts; const top = t < 0.5; const u = (top ? t : t - 0.5) * 2; bolt.setMatrixAt(i, new Matrix4().makeTranslation(SKIN - 0.060, top ? high + 0.028 : low - 0.028, back + 0.14 + u * (long - 0.28 + 0.03))); }
    group.add(bolt);
    // The tank: a frame of steel with thick glass in front.
    const T = TANK;
    const [tl, th, td] = [T.front - T.back, T.high - T.low, T.far - T.near];
    for (const y of [T.low - 0.02, T.high + 0.02]) for (const x of [T.near, T.far]) add(new BoxGeometry(0.045, 0.045, tl + 0.06), red, v(x, y, (T.back + T.front) / 2));
    for (const z of [T.back - 0.01, T.front + 0.01]) { for (const x of [T.near, T.far]) add(new BoxGeometry(0.045, th + 0.08, 0.045), red, v(x, (T.low + T.high) / 2, z)); add(new BoxGeometry(td, th, 0.012), red, v((T.near + T.far) / 2, (T.low + T.high) / 2, z)); }
    add(new BoxGeometry(td + 0.04, 0.022, tl + 0.04), red, v((T.near + T.far) / 2, T.high + 0.03, (T.back + T.front) / 2));
    // Inside, walls that keep the water from slopping about too much, with holes to let it through.
    for (const z of [T.back + tl / 3, T.back + (2 * tl) / 3]) {
      const wall = new Shape([[0, 0], [td - 0.05, 0], [td - 0.05, th - 0.12], [0, th - 0.12]].map(([a, b]) => new Vector2(a, b)));
      for (const y of [0.24, 0.56]) wall.holes.push(new Path().absarc(td / 2, y, 0.10, 0, 2 * PI, true));
      add(new ExtrudeGeometry(wall, { depth: 0.012, bevelEnabled: false, curveSegments: 20 }), steel, v(T.near + 0.04, T.low, z));
    }
    this.water = this.pour();
    group.add(this.water);
    const glass = Object.assign(new MeshPhysicalMaterial(), { name: 'window', color: new Color(0.03, 0.05, 0.05), roughness: 0.03, metalness: 0, transparent: true, opacity: 0.10, depthWrite: false, envMapIntensity: 1.1 });
    const pane = add(new PlaneGeometry(tl, th), glass, v(T.near - 0.024, (T.low + T.high) / 2, (T.back + T.front) / 2), v(0, -PI / 2, 0));
    pane.renderOrder = 4;
    // A scale beside the water says how much there is.
    for (let i = 0; i <= 10; i += 1) add(new BoxGeometry(0.004, 0.006, i % 5 ? 0.030 : 0.055), cream, v(T.near - 0.027, T.low + 0.05 + (i / 10) * (th - 0.1), T.front - 0.07));

    // The pump: a housing like the shell of a snail, open in front, and a wheel with bent blades in it.
    const at = PUMP.at;
    const snail = new Shape();
    for (let i = 0; i <= 60; i += 1) { const a = (i / 60) * 2 * PI; const r = PUMP.wheel + 0.045 + 0.105 * (i / 60); const [x, y] = [cos(a - PI / 2) * r, sin(a - PI / 2) * r]; if (i) snail.lineTo(x, y); else snail.moveTo(x, y); }
    snail.holes.push(new Path().absarc(0, 0, PUMP.wheel + 0.022, 0, 2 * PI, true));
    add(new ExtrudeGeometry(snail, { depth: 0.20, bevelEnabled: true, bevelSize: 0.022, bevelThickness: 0.022, bevelSegments: 4, curveSegments: 40 }), red, v(at.x + 0.06, at.y, at.z), v(0, -PI / 2, 0));
    add(new CircleGeometry(PUMP.wheel + 0.03, 48), steel, v(at.x + 0.05, at.y, at.z), v(0, -PI / 2, 0));
    add(new TorusGeometry(PUMP.wheel + 0.040, 0.020, 12, 60), brass, v(at.x - 0.165, at.y, at.z), v(0, PI / 2, 0));
    for (let i = 0; i < 10; i += 1) { const a = (i / 10) * 2 * PI; add(new CylinderGeometry(0.013, 0.013, 0.02, 6), chrome, v(at.x - 0.185, at.y + sin(a) * (PUMP.wheel + 0.040), at.z + cos(a) * (PUMP.wheel + 0.040)), v(0, 0, PI / 2)); }
    const { wheel } = this;
    wheel.position.set(at.x - 0.02, at.y, at.z);
    const hub = new Mesh(new LatheGeometry([[0, 0.13], [0.035, 0.12], [0.060, 0.085], [0.075, 0.03], [0.085, 0]].map(([r, h]) => new Vector2(r, h)), 32), brass);
    hub.rotation.z = PI / 2;
    wheel.add(hub);
    const plate = new Mesh(new CylinderGeometry(PUMP.wheel, PUMP.wheel, 0.012, 56), brass);
    plate.rotation.z = PI / 2;
    plate.position.x = 0.02;
    wheel.add(plate);
    for (let i = 0; i < 7; i += 1) {
      // Every blade bends back, away from where it is going.
      const blade = new Shape();
      const edge = (r: number, off: number): Vector2 => { const a = -1.15 * ((r - 0.07) / PUMP.wheel) ** 1.2 + off; return new Vector2(cos(a) * r, sin(a) * r); };
      const rs = Array.from({ length: 12 }, (_, k) => 0.07 + (k / 11) * (PUMP.wheel - 0.078));
      blade.setFromPoints([...rs.map((r) => edge(r, 0.010 / r)), ...rs.reverse().map((r) => edge(r, -0.010 / r))]);
      const mesh = new Mesh(new ExtrudeGeometry(blade, { depth: 0.075, bevelEnabled: false }), chrome);
      mesh.rotation.set(0, -PI / 2, 0);
      const arm = new Group();
      arm.add(mesh);
      arm.rotation.x = (i / 7) * 2 * PI;
      wheel.add(arm);
    }
    wheel.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = false; });
    group.add(wheel);
    const lens = add(new CircleGeometry(PUMP.wheel + 0.03, 48), glass, v(at.x - 0.172, at.y, at.z), v(0, -PI / 2, 0));
    lens.renderOrder = 5;

    // From the tank to the middle of the pump, and from its edge to the hose. A part of each pipe is of glass.
    const pipe = (points: readonly Vector3[], r: number, material: Material, n = 48): Mesh => add(new TubeGeometry(new CatmullRomCurve3([...points], false, 'catmullrom', 0.25), n, r, 20), material);
    const ring = (p: Vector3, along: 'x' | 'y' | 'z', r: number, material: Material = chrome): Mesh => add(new CylinderGeometry(r, r, 0.034, 28), material, p, along === 'x' ? v(0, 0, PI / 2) : along === 'z' ? v(PI / 2, 0, 0) : v(0, 0, 0));
    const see = Object.assign(new MeshPhysicalMaterial(), { name: 'window', color: new Color(0.05, 0.08, 0.09), roughness: 0.04, transparent: true, opacity: 0.20, depthWrite: false, envMapIntensity: 1.2 });
    const suck = [v(-0.62, 0.93, T.front - 0.02), v(-0.62, 0.93, 0.34), v(-0.60, 0.98, 0.46), v(-0.60, 1.10, 0.62), v(-0.68, 1.14, 0.74)];
    pipe(suck, 0.066, see).renderOrder = 4;
    pipe(suck, 0.056, this.stream(1.1));
    ring(v(-0.62, 0.93, T.front + 0.04), 'z', 0.092, brass);
    const throwOut = [v(at.x - 0.06, at.y - 0.34, at.z + 0.02), v(at.x - 0.06, at.y - 0.345, at.z + 0.22), v(at.x - 0.08, at.y - 0.30, 1.13), v(-1.06, OUTLET.y, OUTLET.z), v(SKIN + 0.03, OUTLET.y, OUTLET.z)];
    pipe(throwOut, 0.054, see).renderOrder = 4;
    pipe(throwOut, 0.045, this.stream(1.0));
    ring(v(at.x - 0.06, at.y - 0.345, at.z + 0.17), 'z', 0.078, brass);
    // The outlet, in front of the skin.
    add(new CylinderGeometry(0.064, 0.064, 0.17, 28), chrome, v(SKIN - 0.10, OUTLET.y, OUTLET.z), v(0, 0, PI / 2));
    for (const x of [-0.03, -0.17]) ring(v(SKIN + x, OUTLET.y, OUTLET.z), 'x', 0.084, brass);
    // A dial that shows how hard it pushes, and a lamp along the top.
    const dial = v(SKIN + 0.12, 1.74, 0.80);
    add(new CylinderGeometry(0.105, 0.105, 0.05, 40), chrome, dial, v(0, 0, PI / 2));
    add(new CircleGeometry(0.092, 40), new MeshStandardMaterial({ color: new Color(0.78, 0.76, 0.68), roughness: 0.5 }), dial.clone().add(v(-0.027, 0, 0)), v(0, -PI / 2, 0));
    for (let i = 0; i <= 8; i += 1) { const a = (-0.75 + (i / 8) * 1.5) * PI; const m = add(new BoxGeometry(0.002, i % 4 ? 0.012 : 0.022, 0.004), dark, dial.clone().add(v(-0.029, cos(a) * 0.076, sin(a) * 0.076))); m.rotation.x = a; }
    this.needle.geometry.translate(0, 0.022, 0);
    this.needle.position.copy(dial).add(v(-0.032, 0, 0));
    group.add(this.needle);
    pipe([dial.clone().add(v(0.03, -0.02, 0)), v(at.x + 0.02, 1.62, 0.86), v(at.x, at.y + 0.33, at.z)], 0.012, brass, 20);
    add(new BoxGeometry(0.05, 0.022, long - 0.3), Object.assign(new MeshStandardMaterial(), { color: new Color(1, 1, 1), emissive: new Color(1, 0.93, 0.80), emissiveIntensity: 5 }), v(SKIN + 0.10, high - 0.03, (front + back) / 2));
    this.lamp.position.set(SKIN - 0.05, high - 0.12, 0.1);
    group.add(this.lamp);

    // Where it is filled.
    add(new CylinderGeometry(0.058, 0.058, 0.20, 28), chrome, INLET.clone().add(v(0.05, 0, 0)), v(0, 0, PI / 2));
    ring(INLET.clone().add(v(0.02, 0, 0)), 'x', 0.082, brass);

    this.bubbles = new InstancedMesh(new SphereGeometry(1, 10, 8), Object.assign(new MeshPhysicalMaterial(), { color: new Color(0.75, 0.92, 1), roughness: 0.05, transparent: true, opacity: 0.42, depthWrite: false, envMapIntensity: 2 }), 90);
    this.bubbles.frustumCulled = false;
    this.bubbles.renderOrder = 3;
    group.add(this.bubbles);
  }

  /** The water in the tank: one sees it from the side, and its surface from a little above. */
  private pour(): Mesh<BufferGeometry, ShaderMaterial> {
    const T = TANK;
    const shape = new BoxGeometry(T.far - T.near - 0.03, 1, T.front - T.back - 0.03, 1, 1, 60).translate(0, 0.5, 0);
    const mesh = new Mesh<BufferGeometry, ShaderMaterial>(shape, new ShaderMaterial({
      transparent: true, depthWrite: true, toneMapped: false,
      uniforms: { uHigh: { value: 0.9 }, uTime: { value: 0 }, uTilt: { value: 0 }, uSwell: { value: 0 } },
      vertexShader: /* glsl */ `
        uniform float uHigh, uTime, uTilt, uSwell; varying vec3 vAt; varying vec3 vNormalAt; varying float vDeep; varying vec3 vEye;
        float wave(float z) { return uTilt * z + uSwell * (0.55 * sin(z * 5.1 + uTime * 5.3) + 0.35 * sin(z * 9.7 - uTime * 7.1) + 0.2 * sin(z * 17.0 + uTime * 9.7)) + 0.0025 * sin(z * 11.0 + uTime * 2.1); }
        void main() {
          vec3 at = position; float top = uHigh + wave(position.z);
          at.y *= top; vAt = at; vDeep = top - at.y; vNormalAt = normal;
          if (normal.y > 0.5) vNormalAt = normalize(vec3(0.06 * sin(position.x * 30.0 + uTime * 3.0), 1.0, -(wave(position.z + 0.01) - wave(position.z - 0.01)) / 0.02));
          vec4 w = modelMatrix * vec4(at, 1.0); vEye = cameraPosition - w.xyz; vNormalAt = mat3(modelMatrix) * vNormalAt;
          gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: /* glsl */ `
        uniform float uTime; varying vec3 vAt; varying vec3 vNormalAt; varying float vDeep; varying vec3 vEye;
        float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
        // Light that the waves above have gathered into lines.
        float lines(vec2 p) { float a = noise(p * 3.0 + vec2(uTime * 0.35, -uTime * 0.2)), b = noise(p * 3.0 + vec2(-uTime * 0.3, uTime * 0.25) + 7.0); return pow(1.0 - abs(a - b), 14.0); }
        void main() {
          vec3 n = normalize(vNormalAt), eye = normalize(vEye);
          float fresnel = 0.03 + 0.97 * pow(1.0 - clamp(abs(dot(n, eye)), 0.0, 1.0), 5.0);
          bool above = n.y > 0.5;
          vec3 deep = mix(vec3(0.10, 0.42, 0.58), vec3(0.012, 0.12, 0.24), smoothstep(0.0, 1.05, vDeep));
          vec3 light = deep * 1.15 + vec3(0.35, 0.62, 0.66) * lines(vAt.zy + vec2(0.0, vAt.x)) * exp(-vDeep * 1.6) * 0.55;
          if (above) light = mix(vec3(0.16, 0.40, 0.50), vec3(0.95, 0.98, 1.0), fresnel * 0.8);
          // The bright edge where the water touches the glass.
          else light += vec3(0.75, 0.92, 0.98) * smoothstep(0.022, 0.004, vDeep) * 0.9;
          gl_FragColor = vec4(light, above ? 0.72 : 0.86);
        }`,
    }));
    mesh.position.set((T.near + T.far) / 2, T.low + 0.01, (T.back + T.front) / 2);
    mesh.renderOrder = 2;
    return mesh;
  }

  /** Water in a pipe of glass. While it flows, one sees threads and bubbles go along. */
  private stream(thick: number): ShaderMaterial {
    return new ShaderMaterial({
      toneMapped: false, uniforms: { uFlow: this.flow },
      vertexShader: 'varying vec2 vUv; varying vec3 vN; varying vec3 vEye; void main() { vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vN = mat3(modelMatrix) * normal; vEye = cameraPosition - w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        uniform float uFlow; varying vec2 vUv; varying vec3 vN; varying vec3 vEye;
        float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
        void main() {
          float side = abs(dot(normalize(vN), normalize(vEye)));
          float along = vUv.x * 9.0 - uFlow; float round = abs(fract(vUv.y * 2.0) - 0.5) * 2.0;
          float threads = noise(vec2(along * 1.4, round * 5.0)) * 0.6 + noise(vec2(along * 4.0, round * 11.0)) * 0.4;
          vec3 light = mix(vec3(0.02, 0.16, 0.30), vec3(0.16, 0.52, 0.68), side * ${thick.toFixed(1)}) + vec3(0.55, 0.75, 0.80) * smoothstep(0.62, 0.80, threads) * 0.55;
          gl_FragColor = vec4(light, 1.0);
        }`,
    });
  }

  /** Something shakes the water: an engine that starts, or a pump. */
  slosh(much: number): void {
    this.slop = { at: this.slop.at, speed: this.slop.speed + much };
    this.swell = min(0.030, this.swell + Math.abs(much) * 0.02);
  }

  get works(): number {
    return min(1, this.fast / 3);
  }

  update(dt: number, time: number): void {
    const { water, rising, bubbles } = this;
    this.fast = ease(this.fast, this.turns, this.turns > this.fast ? 1.6 : 1.0, dt);
    this.wheel.rotation.x -= this.fast * 2 * PI * dt;
    this.flow.value += this.fast * dt * 1.6;
    this.pressure = pull(this.pressure, this.works + this.works * 0.03 * sin(time * 31), 7, 0.35, dt);
    this.needle.rotation.x = (-0.75 + 1.1 * this.pressure.at) * PI;
    this.slop = pull(this.slop, 0, 4.3, 0.09, dt);
    this.swell = ease(this.swell, 0.0015 + 0.006 * this.works, 0.8, dt);
    const T = TANK;
    const high = (T.high - T.low - 0.04) * this.level;
    const { uHigh, uTime, uTilt, uSwell } = water.material.uniforms as Record<'uHigh' | 'uTime' | 'uTilt' | 'uSwell', { value: number }>;
    [uHigh.value, uTime.value, uTilt.value, uSwell.value] = [high, time, max(-0.16, min(0.16, this.slop.at)), this.swell];
    // Bubbles rise where the pump sucks, and now and then by themselves.
    if (rising.length < 86 && random() < dt * (0.7 + 34 * this.works)) rising.push({ at: new Vector3(T.near + 0.06 + random() * 0.12, T.low + 0.06 + random() * 0.1, this.works > 0.2 && random() < 0.6 ? T.front - 0.12 - random() * 0.35 : T.back + 0.1 + random() * (T.front - T.back - 0.2)), speed: 0, size: 0.004 + random() ** 2 * 0.013, wobble: random() * 6 });
    const m = new Matrix4();
    for (let i = rising.length - 1; i >= 0; i -= 1) {
      const b = rising[i]!;
      b.speed = ease(b.speed, 0.16 + b.size * 14, 4, dt);
      b.at.y += b.speed * dt;
      b.at.z += sin(time * 9 + b.wobble) * 0.05 * dt;
      if (b.at.y > T.low + high - 0.01) rising.splice(i, 1);
    }
    for (let i = 0; i < 90; i += 1) { const b = rising[i]; bubbles.setMatrixAt(i, b ? m.makeScale(b.size, b.size * 0.85, b.size).setPosition(b.at) : m.makeScale(0, 0, 0)); }
    bubbles.instanceMatrix.needsUpdate = true;
  }
}
