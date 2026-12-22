import {
  Color,
  DirectionalLight,
  HemisphereLight,
  MirroredRepeatWrapping,
  Mesh,
  MeshBasicMaterial,
  NoToneMapping,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShadowMaterial,
  type Texture,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { fitView, spreadPoints, type BookFormat, type ClearMargins } from '../core/layout';
import type { LightMood } from '../data/types';

const FOV = 28;
const MOOD_SPEED = 2.4;
const LAMP_OFFSET = new Vector3(-3.4, 7.6, 6.2);

interface MoodColours {
  readonly room: Color;
  readonly sky: Color;
  readonly ground: Color;
  readonly key: Color;
  ambient: number;
  keyPower: number;
}

const toColours = (mood: LightMood): MoodColours => ({
  room: new Color(mood.room),
  sky: new Color(mood.sky),
  ground: new Color(mood.ground),
  key: new Color(mood.key),
  ambient: mood.ambient,
  keyPower: mood.keyPower,
});

/** The table, the lamp and the camera. */
export class Stage {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera(FOV, 1, 0.5, 60);
  readonly renderer: WebGLRenderer;
  width = 1;
  height = 1;
  /** How far the lens is shifted to centre the book, from -1 to 1. */
  lensShift = 0;

  private readonly hemisphere = new HemisphereLight();
  private readonly lamp = new DirectionalLight();
  private readonly table: Mesh<PlaneGeometry, MeshBasicMaterial>;
  private readonly mood: MoodColours;
  private target: MoodColours;

  constructor(canvas: HTMLCanvasElement, mood: LightMood) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.toneMapping = NoToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.mood = toColours(mood);
    this.target = toColours(mood);

    this.scene.add(this.lamp.target);
    this.aimLamp(new Vector3());
    this.lamp.castShadow = true;
    const resolution = Math.min(window.innerWidth, window.innerHeight) < 600 ? 1024 : 2048;
    this.lamp.shadow.mapSize = new Vector2(resolution, resolution);
    this.lamp.shadow.radius = 4;
    this.lamp.shadow.bias = -0.0006;
    this.lamp.shadow.normalBias = 0.025;
    this.lamp.shadow.intensity = 0.62;
    const reach = 5.2;
    Object.assign(this.lamp.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 22 });

    this.table = new Mesh(new PlaneGeometry(60, 60), new MeshBasicMaterial({ color: this.mood.room }));
    this.table.renderOrder = -1;
    this.table.rotation.x = -Math.PI / 2;
    this.table.position.y = -0.012;
    const shade = new Mesh(new PlaneGeometry(60, 60), new ShadowMaterial({ color: '#23162e', opacity: 0.34 }));
    shade.rotation.x = -Math.PI / 2;
    shade.position.y = -0.006;
    shade.receiveShadow = true;
    this.scene.add(this.hemisphere, this.lamp, this.table, shade);
    this.applyMood();
  }

  /** Moves the lamp so its shadows are sharpest around a point. The light always falls the same way. */
  aimLamp(at: Vector3): void {
    this.lamp.target.position.copy(at);
    this.lamp.position.copy(at).add(LAMP_OFFSET);
  }

  /** Covers the table in painted paper. */
  dressTable(grain: Texture): void {
    grain.wrapS = grain.wrapT = MirroredRepeatWrapping;
    grain.repeat.set(9, 9);
    this.table.material.map = grain;
    this.table.material.needsUpdate = true;
  }

  setMood(mood: LightMood): void {
    this.target = toColours(mood);
  }

  /** Part way between two moods, for pages that brighten or darken as they are explored. */
  setMoodBetween(from: LightMood, to: LightMood, amount: number): void {
    const a = toColours(from);
    const b = toColours(to);
    this.target = {
      room: a.room.lerp(b.room, amount),
      sky: a.sky.lerp(b.sky, amount),
      ground: a.ground.lerp(b.ground, amount),
      key: a.key.lerp(b.key, amount),
      ambient: a.ambient + (b.ambient - a.ambient) * amount,
      keyPower: a.keyPower + (b.keyPower - a.keyPower) * amount,
    };
  }

  resize(width: number, height: number, format: BookFormat, clear: ClearMargins): void {
    this.width = width;
    this.height = height;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(width, height, false);
    const aspect = width / height;
    const view = fitView(spreadPoints(format), { fov: FOV, pitch: format.pitch, aspect }, clear);
    this.lensShift = view.shiftY;
    this.camera.aspect = aspect;
    this.camera.position.set(0, Math.sin(format.pitch) * view.distance, Math.cos(format.pitch) * view.distance);
    this.camera.lookAt(0, 0, 0);
    this.camera.setViewOffset(width, height, 0, (view.shiftY * height) / 2, width, height);
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
  }

  update(dt: number): void {
    const amount = 1 - Math.exp(-MOOD_SPEED * dt);
    for (const key of ['room', 'sky', 'ground', 'key'] as const) this.mood[key].lerp(this.target[key], amount);
    for (const key of ['ambient', 'keyPower'] as const) this.mood[key] += (this.target[key] - this.mood[key]) * amount;
    this.applyMood();
  }

  render(): void {
    this.renderer.render(this.scene, this.camera);
  }

  private applyMood(): void {
    // The grain averages a little under white, so lift the paint to land on the chosen colour.
    this.table.material.color.copy(this.mood.room).multiplyScalar(this.table.material.map ? 1.28 : 1);
    this.scene.background = this.mood.room;
    this.hemisphere.color.copy(this.mood.sky);
    this.hemisphere.groundColor.copy(this.mood.ground);
    this.hemisphere.intensity = this.mood.ambient;
    this.lamp.color.copy(this.mood.key);
    this.lamp.intensity = this.mood.keyPower;
  }
}
