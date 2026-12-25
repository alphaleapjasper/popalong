/** The way something has come, so that what it drags behind can come the same way. */
const { cos, hypot, sin } = Math;
const APART = 0.03;

export class Trail {
  /** The newest first. */
  private points: { x: number; z: number }[] = [];
  private here = { x: 0, z: 0 };
  private heading = 0;

  /** `long` is how much of it has to be remembered. */
  constructor(private readonly long: number) {}

  /** As if it had always been going this way. */
  start(x: number, z: number, heading: number): void {
    this.here = { x, z };
    this.heading = heading;
    this.points = Array.from({ length: Math.ceil(this.long / APART) + 1 }, (_, i) => ({ x: x - sin(heading) * i * APART, z: z - cos(heading) * i * APART }));
  }

  add(x: number, z: number, heading: number): void {
    this.here = { x, z };
    const last = this.points[0];
    if (!last) return this.start(x, z, heading);
    // Turning on the spot leaves no trail, so what is behind is swept round, a little at a time.
    const by = heading - this.heading;
    this.heading = heading;
    if (hypot(x - last.x, z - last.z) < 1e-4 && by) {
      const [c, s] = [cos(by * 0.6), sin(by * 0.6)];
      for (const p of this.points) {
        const [dx, dz] = [p.x - x, p.z - z];
        p.x = x + dx * c + dz * s;
        p.z = z - dx * s + dz * c;
      }
      return;
    }
    if (hypot(x - last.x, z - last.z) < APART) return;
    this.points.unshift({ x, z });
    this.points.length = Math.min(this.points.length, Math.ceil(this.long / APART) + 2);
  }

  /** Where it was, so far back along the way. */
  at(far: number): { x: number; z: number } {
    let [from, left] = [this.here, far];
    for (const to of this.points) {
      const step = hypot(to.x - from.x, to.z - from.z);
      if (step >= left && step > 0) return { x: from.x + ((to.x - from.x) * left) / step, z: from.z + ((to.z - from.z) * left) / step };
      left -= step;
      from = to;
    }
    return from;
  }
}
