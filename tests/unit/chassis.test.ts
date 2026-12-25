import { describe, expect, it } from 'vitest';
import { Chassis } from '../../src/core/chassis';

const DT = 1 / 60;

/** Drives along +z with a speed that changes over time, and notes what the body does. */
function drive(chassis: Chassis, seconds: number, speed: (t: number) => number, from = 0): { pitches: number[]; end: number } {
  let z = from;
  const pitches: number[] = [];
  for (let t = 0; t < seconds; t += DT) {
    z += speed(t) * DT;
    chassis.update(DT, { x: 0, z, heading: 0, push: 0 });
    pitches.push(chassis.pitch);
  }
  return { pitches, end: z };
}

describe('a vehicle on its springs', () => {
  it('lifts its nose as it pulls away, and dips it when it brakes', () => {
    const chassis = new Chassis(1);
    const away = drive(chassis, 1, (t) => t * 3);
    expect(Math.min(...away.pitches)).toBeLessThan(-0.02);
    const steady = drive(chassis, 4, () => 3, away.end);
    expect(Math.abs(steady.pitches.at(-1)!)).toBeLessThan(0.003);
    const stop = drive(chassis, 1, (t) => 3 - t * 3, steady.end);
    expect(Math.max(...stop.pitches)).toBeGreaterThan(0.02);
  });

  it('comes to rest level', () => {
    const chassis = new Chassis(1);
    const { end } = drive(chassis, 1, (t) => t * 3);
    drive(chassis, 6, () => 0, end);
    expect(Math.abs(chassis.pitch) + Math.abs(chassis.roll) + Math.abs(chassis.heave)).toBeLessThan(0.002);
  });

  it('leans out of a corner, and steers into it', () => {
    const chassis = new Chassis(1);
    // Round to its left, which is towards +x when it faces +z.
    for (let t = 0; t < 1.5; t += DT) chassis.update(DT, { x: 3 - 3 * Math.cos(t), z: 3 * Math.sin(t), heading: t, push: 0 });
    expect(chassis.steer).toBeGreaterThan(0.2);
    expect(chassis.roll).toBeGreaterThan(0.02);
  });

  it('knows how far its wheels have rolled, backwards too', () => {
    const chassis = new Chassis(1);
    chassis.update(DT, { x: 0, z: 0, heading: 0, push: 0 });
    chassis.update(DT, { x: 0, z: 0.05, heading: 0, push: 0 });
    expect(chassis.covered).toBeCloseTo(0.05);
    chassis.update(DT, { x: 0, z: 0.02, heading: 0, push: 0 });
    expect(chassis.covered).toBeCloseTo(-0.03);
  });

  it('leans a scooter into a bend, and a car out of it', () => {
    const round = (chassis: Chassis): Chassis => {
      for (let t = 0; t < 4; t += DT) chassis.update(DT, { x: 1 - Math.cos(t * 1.5), z: Math.sin(t * 1.5), heading: t * 1.5, push: 0 });
      return chassis;
    };
    // Round to its left.
    expect(round(new Chassis(1, true)).roll).toBeLessThan(-0.2);
    expect(round(new Chassis(1)).roll).toBeGreaterThan(0.005);
  });
});
