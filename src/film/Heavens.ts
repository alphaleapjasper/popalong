import { AdditiveBlending, BackSide, BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Points, RepeatWrapping, RingGeometry, Scene, ShaderMaterial, SphereGeometry, Vector3, type Texture, type WebGLRenderer, type WebGLRenderTarget } from 'three';

const { cos, log, PI, random, sin, sqrt } = Math;

/** What every world out there has in common. The sun shines from `uSun`, and `uEye` is where we are, both as the world itself sees it. */
const WORLD = /* glsl */ `
  varying vec3 vAt; varying vec2 vUv;
  void main() { vAt = position; vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

const DICE = /* glsl */ `
  float dice(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float soft(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(dice(i), dice(i + vec3(1, 0, 0)), f.x), mix(dice(i + vec3(0, 1, 0)), dice(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(dice(i + vec3(0, 0, 1)), dice(i + vec3(1, 0, 1)), f.x), mix(dice(i + vec3(0, 1, 1)), dice(i + vec3(1, 1, 1)), f.x), f.y), f.z); }`;

interface Lit { readonly uSun: { value: Vector3 }; readonly uEye: { value: Vector3 } }

/** A world that turns. */
export abstract class World {
  readonly root = new Group();
  /** Turns round its own axis, while `root` stands still. */
  protected readonly globe = new Group();
  protected readonly lit: Lit = { uSun: { value: new Vector3(1, 0, 0) }, uEye: { value: new Vector3() } };
  /** How far it turns in a second. */
  speed: number;
  turn = 0;

  protected constructor(readonly radius: number, tilt: number, protected readonly calm: number) {
    this.speed = calm;
    this.root.rotation.z = tilt;
    this.root.scale.setScalar(radius);
    this.root.add(this.globe);
  }

  /** Puts the sun and the reader where they are. */
  protected see(sun: Vector3, eye: Vector3): void {
    this.root.updateMatrixWorld(true);
    this.globe.worldToLocal(this.lit.uEye.value.copy(eye));
    this.globe.worldToLocal(this.lit.uSun.value.copy(this.root.position).add(sun)).normalize();
  }

  update(dt: number, sun: Vector3, eye: Vector3): void {
    this.turn += this.speed * dt;
    this.globe.rotation.y = this.turn;
    this.see(sun, eye);
  }
}

/** The Earth: clouds that throw shadows, seas that glitter, air that is blue at the edge, and cities that light up when it gets dark. */
export class Earth extends World {
  private readonly time = { value: 0 };

  constructor(radius: number, day: Texture, more: Texture, turn: number) {
    super(radius, 0.38, 0.012);
    this.turn = turn;
    for (const texture of [day, more]) texture.wrapS = RepeatWrapping;
    const ground = new Mesh(new SphereGeometry(1, 128, 80), new ShaderMaterial({
      toneMapped: false, uniforms: { ...this.lit, uDay: { value: day }, uMore: { value: more }, uTime: this.time }, vertexShader: WORLD,
      fragmentShader: /* glsl */ `
        ${DICE}
        uniform sampler2D uDay, uMore; uniform vec3 uSun, uEye; uniform float uTime; varying vec3 vAt; varying vec2 vUv;
        void main() {
          vec3 n = normalize(vAt), v = normalize(uEye - vAt);
          float up = dot(n, uSun), seen = max(dot(n, v), 0.0);
          vec3 east = normalize(vec3(n.z, 0.0, -n.x) + 1e-5), north = cross(n, east);
          vec4 more = texture2D(uMore, vUv);
          // The clouds are high above the ground, so their shadows lie beside them.
          vec2 away = vec2(dot(uSun, east), dot(uSun, north)) / max(up, 0.22) * vec2(0.0007 / max(0.25, sqrt(1.0 - n.y * n.y)), 0.0014);
          float shade = texture2D(uMore, vUv + away).r;
          float fine = soft(n * 90.0) * 0.6 + soft(n * 210.0) * 0.4; float cloud = clamp(1.0 - exp(-max(0.0, more.r * (0.72 + 0.56 * fine) - 0.012) * 3.4), 0.0, 1.0);
          vec3 ground = pow(texture2D(uDay, vUv).rgb, vec3(2.2)) * vec3(1.02, 1.0, 0.94);
          float land = 1.0 - more.b;
          ground = mix(mix(vec3(dot(ground, vec3(0.3, 0.5, 0.2))), ground, 0.86) * 0.62 + vec3(0.002, 0.009, 0.020), mix(vec3(dot(ground, vec3(0.3, 0.6, 0.1))), ground, 0.88) * 1.15, land);
          // A little relief: whatever leans towards the sun is brighter.
          float lean = dot(texture2D(uDay, vUv + away * 0.5).rgb - texture2D(uDay, vUv - away * 0.5).rgb, vec3(0.333)) * land;
          float day = smoothstep(-0.06, 0.12, up) * max(up, 0.0) + 0.012 * smoothstep(-0.22, 0.05, up);
          // Close to the evening the sun is red.
          vec3 sun = mix(vec3(1.0, 0.46, 0.22), vec3(1.0, 0.975, 0.94), smoothstep(-0.02, 0.20, up));
          vec3 light = ground * (1.0 - lean * 1.6) * (1.0 - 0.55 * smoothstep(0.05, 0.6, shade)) * sun * day * 5.6;
          vec3 h = normalize(uSun + v);
          float gloss = more.b * (1.0 - cloud) * (pow(max(dot(n, h), 0.0), 260.0) * 7.0 + pow(max(dot(n, h), 0.0), 42.0) * 0.55);
          light += sun * gloss * smoothstep(0.0, 0.2, up) * (0.25 + 2.2 * pow(1.0 - seen, 3.0));
          // Clouds are thick in the middle, and thin at the edge, where the light comes through.
          float puff = 0.78 + 0.22 * soft(n * 130.0) + 0.35 * (more.r - shade);
          light = mix(light, vec3(0.98, 0.99, 1.0) * sun * (day * 1.02 + 0.004) * puff * 5.2, cloud * 0.94);
          // After dark. Where many people live, there is a lamp for each of them.
          float night = smoothstep(0.06, -0.14, up);
          light += vec3(1.0, 0.60, 0.24) * pow(max(0.0, more.g - 0.085) * 1.09, 0.95) * night * (1.0 - cloud * 0.72) * 5.0 * (0.75 + 0.25 * soft(n * 420.0));
          // Lightning in the clouds, far below.
          vec3 cell = floor(n * 13.0); float when = floor(uTime * 5.0 + dice(cell) * 40.0);
          light += vec3(0.62, 0.70, 1.0) * night * cloud * step(0.982, dice(cell + when)) * exp(-dot(n * 13.0 - cell - 0.5, n * 13.0 - cell - 0.5) * 22.0) * 0.8 * smoothstep(0.0, 0.3, seen);
          // And the lights in the sky round both poles.
          float turn = atan(n.z, n.x), far = abs(n.y) - 0.912 + 0.018 * sin(turn * 3.0 + uTime * 0.05) + 0.010 * soft(vec3(turn * 9.0, uTime * 0.2, 1.0));
          float veil = exp(-far * far * 5200.0) * pow(soft(vec3(turn * 26.0 + uTime * 0.25, uTime * 0.16, 3.0)) * soft(vec3(turn * 7.0 - uTime * 0.1, uTime * 0.1, 9.0)), 1.2) * 1.6;
          light += vec3(0.10, 0.95, 0.42) * veil * smoothstep(0.02, -0.22, up) * (0.30 + 0.5 * seen);
          // Air between the ground and us.
          float air = pow(1.0 - seen, 3.2);
          light = mix(light, vec3(0.14, 0.36, 0.95) * 2.5 * (0.06 + max(up + 0.10, 0.0)), clamp(air * 0.85 + 0.055, 0.0, 1.0) * smoothstep(-0.20, 0.25, up));
          light += vec3(1.0, 0.34, 0.10) * exp(-pow((up - 0.02) / 0.055, 2.0)) * (0.010 + 0.16 * air);
          gl_FragColor = vec4(light, 1.0);
        }`,
    }));
    // The glow at its edge: what is left of the sunlight after a long way through the air.
    const air = new Mesh(new SphereGeometry(1.055, 128, 80), new ShaderMaterial({
      transparent: true, depthWrite: false, side: BackSide, blending: AdditiveBlending, toneMapped: false, uniforms: { ...this.lit }, vertexShader: WORLD,
      fragmentShader: /* glsl */ `
        uniform vec3 uSun, uEye; varying vec3 vAt; varying vec2 vUv;
        void main() {
          vec3 v = normalize(vAt - uEye); float along = -dot(uEye, v); vec3 low = uEye + v * along; float high = max(length(low) - 1.0, 0.0);
          float up = dot(normalize(low), uSun);
          float thick = exp(-high * 105.0) * 0.95 + exp(-high * 330.0) * 1.5;
          vec3 light = mix(vec3(0.95, 0.30, 0.08), vec3(0.16, 0.44, 1.0), smoothstep(-0.10, 0.22, up)) * thick * smoothstep(-0.26, 0.42, up) * 2.6;
          gl_FragColor = vec4(light * smoothstep(0.055, 0.035, high), 1.0);
        }`,
    }));
    this.globe.add(ground, air);
    ground.renderOrder = -10;
    air.renderOrder = -9;
  }

  override update(dt: number, sun: Vector3, eye: Vector3): void {
    this.time.value += dt;
    super.update(dt, sun, eye);
  }
}

/** Mars: rust and old volcanoes, under very little air. */
export class Mars extends World {
  constructor(radius: number, colour: Texture, bumps: Texture, turn: number) {
    super(radius, -0.42, 0.018);
    this.turn = turn;
    for (const texture of [colour, bumps]) texture.wrapS = RepeatWrapping;
    const ground = new Mesh(new SphereGeometry(1, 112, 72), new ShaderMaterial({
      toneMapped: false, uniforms: { ...this.lit, uColour: { value: colour }, uBumps: { value: bumps } }, vertexShader: WORLD,
      fragmentShader: /* glsl */ `
        uniform sampler2D uColour, uBumps; uniform vec3 uSun, uEye; varying vec3 vAt; varying vec2 vUv;
        void main() {
          vec3 n = normalize(vAt), v = normalize(uEye - vAt); float flat_ = dot(n, uSun), seen = max(dot(n, v), 0.0);
          vec3 east = normalize(vec3(n.z, 0.0, -n.x) + 1e-5), north = cross(n, east), b = texture2D(uBumps, vUv).xyz * 2.0 - 1.0;
          vec3 m = normalize(n + (east * b.x + north * b.y) * 1.5);
          vec3 c = pow(texture2D(uColour, vUv).rgb, vec3(2.2)) ; c = mix(vec3(dot(c, vec3(0.35, 0.5, 0.15))), c, 0.72) * vec3(1.02, 0.90, 0.80);
          // Rough ground is nearly as bright at the edge as in the middle.
          float day = max(dot(m, uSun), 0.0) * smoothstep(-0.04, 0.10, flat_); day = mix(day, sqrt(day), 0.35);
          vec3 light = c * day * 4.9;
          float air = pow(1.0 - seen, 4.0);
          light += vec3(0.80, 0.50, 0.32) * air * max(flat_ + 0.08, 0.0) * 1.1 + vec3(0.25, 0.42, 0.80) * exp(-pow((flat_ - 0.02) / 0.09, 2.0)) * air * 0.25;
          gl_FragColor = vec4(light + c * 0.010, 1.0);
        }`,
    }));
    const air = new Mesh(new SphereGeometry(1.03, 96, 64), new ShaderMaterial({
      transparent: true, depthWrite: false, side: BackSide, blending: AdditiveBlending, toneMapped: false, uniforms: { ...this.lit }, vertexShader: WORLD,
      fragmentShader: 'uniform vec3 uSun, uEye; varying vec3 vAt; varying vec2 vUv; void main() { vec3 v = normalize(vAt - uEye); vec3 low = uEye - v * dot(uEye, v); float high = max(length(low) - 1.0, 0.0), up = dot(normalize(low), uSun); gl_FragColor = vec4(vec3(0.95, 0.58, 0.38) * exp(-high * 210.0) * smoothstep(-0.1, 0.5, up) * 0.8 * smoothstep(0.03, 0.018, high), 1.0); }',
    }));
    ground.renderOrder = -10;
    air.renderOrder = -9;
    this.globe.add(ground, air);
  }
}

/** Where its rings begin and end, in radii of Saturn. */
const RING = [1.24, 2.27] as const;

/** Saturn. Its rings throw their shadow on it, and it throws its own on them. */
export class Saturn extends World {
  private readonly glitter = { value: 0 };
  private readonly time = { value: 0 };
  private readonly still: Lit = { uSun: { value: new Vector3() }, uEye: { value: new Vector3() } };

  constructor(radius: number, colour: Texture, ring: Texture, tilt: number) {
    super(radius, tilt, 0.05);
    colour.wrapS = RepeatWrapping;
    const uniforms = { ...this.lit, uColour: { value: colour }, uRing: { value: ring } };
    const rings = `const vec2 RING = vec2(${RING[0].toFixed(3)}, ${RING[1].toFixed(3)}); uniform sampler2D uRing; vec4 ringAt(float r) { float u = (r - RING.x) / (RING.y - RING.x); return u < 0.0 || u > 1.0 ? vec4(0.0) : texture2D(uRing, vec2(u, 0.5)); }`;
    const ball = new Mesh(new SphereGeometry(1, 128, 80), new ShaderMaterial({
      toneMapped: false, uniforms, vertexShader: WORLD,
      fragmentShader: /* glsl */ `
        ${rings}
        uniform sampler2D uColour; uniform vec3 uSun, uEye; varying vec3 vAt; varying vec2 vUv;
        void main() {
          vec3 n = normalize(vAt), v = normalize(uEye - vAt); float up = dot(n, uSun), seen = max(dot(n, v), 0.0);
          vec3 c = pow(texture2D(uColour, vUv).rgb, vec3(2.2)); c = pow(c, vec3(1.55)) * 1.25; c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 1.12) * vec3(1.05, 0.94, 0.80);
          // It is all clouds, so it gets darker towards its edge.
          float day = pow(max(up, 0.0), 0.92) * pow(max(seen, 0.001), 0.28);
          float t = -vAt.y / uSun.y;
          if (t > 0.0) { vec3 p = vAt + uSun * t; day *= 1.0 - 0.90 * ringAt(length(p.xz)).a; }
          // The rings shine on its dark side.
          vec3 light = c * (day * 4.0 + 0.022 * smoothstep(0.1, -0.5, up) * smoothstep(0.0, 0.5, abs(n.y)));
          light += vec3(1.0, 0.72, 0.42) * pow(1.0 - seen, 5.0) * max(up, 0.0) * 0.5;
          gl_FragColor = vec4(light, 1.0);
        }`,
    }));
    ball.scale.y = 0.92;
    const flat = new RingGeometry(RING[0], RING[1], 200, 1);
    flat.rotateX(-PI / 2);
    const disc = new Mesh(flat, new ShaderMaterial({
      transparent: true, depthWrite: false, side: DoubleSide, toneMapped: false, uniforms: { ...this.still, uRing: { value: ring }, uGlitter: this.glitter, uTime: this.time }, vertexShader: WORLD,
      fragmentShader: /* glsl */ `
        ${DICE}
        ${rings}
        uniform vec3 uSun, uEye; uniform float uGlitter, uTime; varying vec3 vAt; varying vec2 vUv;
        void main() {
          float r = length(vAt.xz); vec4 k = ringAt(r); vec3 v = normalize(uEye - vAt);
          // Thousands of narrow rings make up every wide one. Too far away to see them, they are only smooth.
          float close = smoothstep(0.012, 0.002, fwidth(r)); k.a *= 1.0 + (soft(vec3(r * 260.0, 1.5, 2.5)) - 0.5) * 0.55 * close + (soft(vec3(r * 900.0, 4.5, 2.5)) - 0.5) * 0.4 * smoothstep(0.004, 0.0007, fwidth(r));
          k.a *= mix(0.55, 1.0, smoothstep(1.50, 1.56, r)); bool lit = uSun.y * v.y > 0.0;
          vec3 c = pow(k.rgb, vec3(1.9)) * vec3(1.0, 0.90, 0.76);
          float light = lit ? 3.1 : 1.6 * (1.0 - k.a * 0.75);
          // The shadow of the globe, a little soft at its edge.
          float along = dot(vAt, uSun); vec3 off = vAt - uSun * along; float shade = along > 0.0 ? 1.0 : smoothstep(0.975, 1.012, length(off * vec3(1.0, 1.087, 1.0)));
          light *= mix(0.012, 1.0, shade);
          // Blocks of ice. Now and then one of them turns its mirror towards us.
          float a = atan(vAt.z, vAt.x) + uTime * 0.05 / (r * sqrt(r)); vec3 cell = vec3(floor(a * 230.0), floor(r * 90.0), 3.0); float d = dice(cell);
          float spark = step(0.965, d) * pow(max(0.0, sin(uTime * (1.5 + 3.0 * fract(d * 97.0)) + d * 900.0)), 24.0) * smoothstep(0.5, 0.1, length(fract(vec2(a * 230.0, r * 90.0)) - 0.5));
          gl_FragColor = vec4(c * light + vec3(1.0, 0.95, 0.85) * spark * uGlitter * 44.0 * k.a * shade, clamp(k.a * 1.05, 0.0, 1.0));
        }`,
    }));
    ball.renderOrder = -10;
    disc.renderOrder = -8;
    this.globe.add(ball);
    this.root.add(disc);
  }

  /** How much the ice in its rings sparkles, from 0 to 1. */
  set sparkle(much: number) {
    this.glitter.value = much;
  }

  override update(dt: number, sun: Vector3, eye: Vector3): void {
    this.time.value += dt;
    super.update(dt, sun, eye);
    this.root.worldToLocal(this.still.uEye.value.copy(eye));
    this.root.worldToLocal(this.still.uSun.value.copy(this.root.position).add(sun)).normalize();
  }
}

/** Real stars: many faint ones, a few bright ones, and each in the colour of its own heat. Behind them, a very faint band of all the others. */
export class Stars {
  readonly root = new Group();
  private readonly bright = { value: 1 };
  private readonly time = { value: 0 };
  private readonly high = { value: 700 };

  constructor(band: Texture, turned: readonly [number, number, number], many = 6500) {
    const [at, colour, size] = [new Float32Array(many * 3), new Float32Array(many * 3), new Float32Array(many)];
    const paint = new Color();
    for (let i = 0; i < many; i += 1) {
      const [y, a] = [random() * 2 - 1, random() * PI * 2];
      // There are more of them close to the band.
      const low = random() < 0.35 ? y * Math.abs(y) * 0.5 : y;
      at.set([sqrt(1 - low * low) * cos(a), low, sqrt(1 - low * low) * sin(a)], i * 3);
      // For every star there are three that are half as bright.
      const power = Math.min(26, 0.34 / Math.pow(random(), 0.74));
      const heat = random();
      paint.setRGB(1, 0.72 + 0.22 * heat, 0.48 + 0.5 * heat).lerp(new Color(0.68, 0.81, 1), heat > 0.45 ? (heat - 0.45) * 1.7 : 0);
      colour.set([paint.r * power, paint.g * power, paint.b * power], i * 3);
      size[i] = 0.0016 + 0.0011 * Math.max(0, log(power * 2 + 1));
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(at, 3));
    geometry.setAttribute('tint', new Float32BufferAttribute(colour, 3));
    geometry.setAttribute('size', new Float32BufferAttribute(size, 1));
    const points = new Points(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uBright: this.bright, uHigh: this.high, uTime: this.time },
      vertexShader: 'attribute vec3 tint; attribute float size; uniform float uHigh, uTime; varying vec3 vTint; void main() { float wide = max(size * uHigh, 1.7); vTint = tint * min(1.0, pow(size * uHigh / 1.7, 1.2)) * (0.92 + 0.08 * sin(uTime * 1.3 + position.x * 900.0)); vec4 at = modelViewMatrix * vec4(position * 5000.0, 1.0); gl_PointSize = wide * 2.0; gl_Position = projectionMatrix * at; }',
      fragmentShader: 'uniform float uBright; varying vec3 vTint; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float d = dot(p, p); if (d > 1.0) discard; gl_FragColor = vec4(vTint * exp(-d * 5.0) * uBright, 1.0); }',
    }));
    points.frustumCulled = false;
    points.renderOrder = 1;
    const sky = new Mesh(new SphereGeometry(5200, 48, 32), new ShaderMaterial({
      side: BackSide, depthWrite: false, depthTest: false, toneMapped: false, uniforms: { uBand: { value: band }, uBright: this.bright }, vertexShader: WORLD,
      fragmentShader: 'uniform sampler2D uBand; uniform float uBright; varying vec3 vAt; varying vec2 vUv; void main() { vec2 at = vec2(vUv.x, (vUv.y - 0.5) * 3.0 + 0.5); vec3 c = at.y < 0.0 || at.y > 1.0 ? vec3(0.0) : pow(texture2D(uBand, at).rgb, vec3(2.2)); gl_FragColor = vec4(c * 0.27 * uBright + vec3(0.0011, 0.0013, 0.0022), 1.0); }',
    }));
    band.wrapS = RepeatWrapping;
    this.root.add(sky, points);
    // First which part of the band is in front of us, then how steep it is, and then how high.
    this.root.rotation.set(turned[2], turned[0], turned[1], 'XZY');
  }

  update(time: number, high: number, bright = 1): void {
    this.time.value = time;
    this.high.value = high;
    this.bright.value = bright;
  }
}

/** The Earth, seen from so far away that it is only a blue star. */
export class Beacon {
  readonly mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uTime: { value: 0 } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy * 2.0; vec4 at = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); at.xy += position.xy * -at.z * 0.075; gl_Position = projectionMatrix * at; }',
    fragmentShader: 'uniform float uTime; varying vec2 vAt; void main() { float d = length(vAt), beat = 0.92 + 0.08 * sin(uTime * 1.1); float rays = (pow(max(0.0, 1.0 - abs(vAt.x) * 34.0), 2.0) * exp(-abs(vAt.y) * 6.0) + pow(max(0.0, 1.0 - abs(vAt.y) * 34.0), 2.0) * exp(-abs(vAt.x) * 6.0)); vec3 c = vec3(0.16, 0.42, 1.0) * (exp(-d * d * 60.0) * 1.7 + rays * 0.75) + vec3(0.75, 0.9, 1.0) * exp(-d * d * 900.0) * 9.0; vec2 m = vAt - vec2(0.17, 0.045); c += vec3(0.8, 0.78, 0.74) * exp(-dot(m, m) * 5200.0) * 1.5; gl_FragColor = vec4(c * beat * smoothstep(1.0, 0.8, d), 1.0); }',
  }));

  constructor() {
    this.mesh.frustumCulled = false;
  }

  update(time: number): void {
    (this.mesh.material.uniforms.uTime as { value: number }).value = time;
  }
}

/** The light in empty space: a small, fierce sun, the glow of a planet or two, and otherwise nothing at all. */
export function lightOfSpace(renderer: WebGLRenderer, lamps: readonly { readonly way: Vector3; readonly wide: number; readonly colour: readonly [number, number, number] }[], dark = 0.012): WebGLRenderTarget {
  const place = new Scene();
  const things: Mesh[] = [];
  const hang = (colour: Color, wide: number, way: Vector3): void => {
    const lamp = new Mesh(new SphereGeometry(wide, 32, 20), new MeshBasicMaterial({ color: colour, side: DoubleSide, toneMapped: false }));
    lamp.position.copy(way).normalize().multiplyScalar(10);
    things.push(lamp);
    place.add(lamp);
  };
  const night = new Mesh(new SphereGeometry(40, 24, 16), new MeshBasicMaterial({ color: new Color(dark, dark * 1.05, dark * 1.4), side: BackSide, toneMapped: false }));
  things.push(night);
  place.add(night);
  for (const { way, wide, colour } of lamps) hang(new Color(...colour), wide, way);
  const maker = new PMREMGenerator(renderer);
  const light = maker.fromScene(place, 0.012, 0.1, 100);
  maker.dispose();
  for (const thing of things) { thing.geometry.dispose(); (thing.material as MeshBasicMaterial).dispose(); }
  return light;
}
