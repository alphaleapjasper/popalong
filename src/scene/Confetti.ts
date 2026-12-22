import { CircleGeometry, Color, DoubleSide, InstancedMesh, MeshBasicMaterial, Object3D, Vector3 } from 'three';

interface Scrap {
  readonly velocity: Vector3;
  readonly spin: Vector3;
  readonly position: Vector3;
  readonly rotation: Vector3;
  readonly size: number;
  readonly life: number;
  age: number;
}

const LIMIT = 160;
const GRAVITY = -5.2;
const DRAG = 1.5;

/** Little scraps of coloured paper. */
export class Confetti {
  readonly mesh: InstancedMesh;
  private readonly helper = new Object3D();
  private scraps: Scrap[] = [];

  constructor() {
    this.mesh = new InstancedMesh(new CircleGeometry(0.05, 5), new MeshBasicMaterial({ side: DoubleSide }), LIMIT);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
  }

  burst(at: Vector3, colours: readonly string[], amount: number, power = 1): void {
    const fresh = Array.from({ length: amount }, (): Scrap => {
      const angle = Math.random() * Math.PI * 2;
      const speed = (0.6 + Math.random() * 1.5) * power;
      return {
        position: at.clone(),
        velocity: new Vector3(Math.cos(angle) * speed, (2.2 + Math.random() * 2) * power, Math.sin(angle) * speed * 0.6),
        rotation: new Vector3(Math.random() * 6, Math.random() * 6, Math.random() * 6),
        spin: new Vector3(Math.random() * 8 - 4, Math.random() * 8 - 4, Math.random() * 8 - 4),
        size: 0.7 + Math.random() * 1.1,
        life: 1.1 + Math.random() * 0.8,
        age: 0,
      };
    });
    this.scraps = [...this.scraps, ...fresh].slice(-LIMIT);
    this.scraps.forEach((_, i) => this.mesh.setColorAt(i, new Color(colours[i % colours.length] ?? '#ffffff')));
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }

  update(dt: number): void {
    if (!this.scraps.length && !this.mesh.count) return;
    this.scraps = this.scraps.filter((s) => s.age < s.life);
    this.scraps.forEach((scrap, i) => {
      scrap.age += dt;
      scrap.velocity.multiplyScalar(Math.exp(-DRAG * dt));
      scrap.velocity.y += GRAVITY * dt;
      scrap.position.addScaledVector(scrap.velocity, dt);
      if (scrap.position.y < 0.12) {
        scrap.position.y = 0.12;
        scrap.velocity.set(0, 0, 0);
        scrap.spin.set(0, 0, 0);
      }
      scrap.rotation.addScaledVector(scrap.spin, dt);
      this.helper.position.copy(scrap.position);
      this.helper.rotation.set(scrap.rotation.x, scrap.rotation.y, scrap.rotation.z);
      this.helper.scale.setScalar(scrap.size * Math.min(1, (scrap.life - scrap.age) * 4));
      this.helper.updateMatrix();
      this.mesh.setMatrixAt(i, this.helper.matrix);
    });
    this.mesh.count = this.scraps.length;
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  clear(): void {
    this.scraps = [];
    this.mesh.count = 0;
  }
}
