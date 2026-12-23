/** Rocket smoke, in clay. It rolls over the page, trails behind the rocket, and at last fills the whole picture. */
import { camera, ease, filmModel, H, lerp, pick, ramp, scene, smooth, solid, THREE, view, W } from './core.js';

/** The film stops for one bar to let the rocket go, so everything after it is this much later than its own clock says. */
export const LATE = 2;
/** When the smoke has filled the picture, and the phone starts to come through it, on the clock of the whole film. */
export const FULL = 25.4;
/** How far in front of the lens the smoke is sharpest. */
export const NEAR = 7.4;

const GOLD = 2.39996;
/** Its own dice, so that nobody else's luck changes. */
const dice = (n) => {
  const x = Math.sin(n * 127.1 + 31.7) * 43758.5453;
  return x - Math.floor(x);
};
const TINTS = ['#ffffff', '#f3eefb', '#ffffff', '#faf4f1'];
/** In front of the lens the light falls straight on it, so there it is a shade darker, or it would all be one white. */
const SHADED = ['#eae8f1', '#dcd8ea', '#f1eff5', '#ebe3e4', '#e3e2ee'];
/** Lit from inside, close to the flame. */
const WARM = '#fff0dc';

let kinds;
async function lump(n, tint = TINTS[n % TINTS.length]) {
  kinds ??= await Promise.all([0, 1, 2].map((i) => filmModel(`puff-${i}`)));
  const mesh = solid(kinds[n % 3], tint);
  mesh.rotation.set(dice(n) * 6, dice(n + 50) * 6, dice(n + 90) * 6);
  mesh.visible = false;
  scene.add(mesh);
  return mesh;
}

// --- a curtain of smoke, hung in front of the lens -----------------------------------------------------

/** Rows and columns of the back of the curtain, which has no holes in it, and loose lumps in front. */
const [ACROSS, DOWN, LOOSE] = pick([10, 6, 20], [6, 9, 20]);
/** Which way it is blown from: a little above the middle, where the phone comes through. */
const HEART = [0, 0.06];

export async function hangCurtain() {
  const lumps = [];
  for (let i = 0; i < ACROSS * DOWN + LOOSE; i += 1) {
    const back = i < ACROSS * DOWN;
    const [c, r] = [i % ACROSS, Math.floor(i / ACROSS)];
    // In halves of the picture, from the middle: -1 is one edge and 1 the other.
    const x = back ? ((c + 0.5 + (r % 2 ? 0.25 : -0.25)) / ACROSS) * 2 - 1 : dice(i) * 2 - 1;
    const y = back ? ((r + 0.5) / DOWN) * 2 - 1 : (dice(i + 200) * 2 - 1) * 0.95;
    const mesh = await lump(i, SHADED[i % SHADED.length]);
    mesh.castShadow = mesh.receiveShadow = false;
    lumps.push({
      mesh,
      x: x * 1.12 + (dice(i + 10) - 0.5) * 0.12,
      y: y * 1.1 + (dice(i + 20) - 0.5) * 0.1,
      deep: back ? 8.6 + dice(i + 30) * 0.8 : 6.2 + dice(i + 30) * 1.2,
      size: back ? 1.3 + dice(i + 40) * 0.35 : 0.75 + dice(i + 40) * 0.5,
      spin: [dice(i + 60) - 0.5, dice(i + 70) - 0.5, dice(i + 80) - 0.5],
      turn: mesh.rotation.clone(),
      n: i,
    });
  }
  return lumps;
}

const [right, up, ahead] = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
/** Puts the curtain in its place for this moment. Call it once the camera is where it should be. */
export function moveCurtain(lumps, now) {
  camera.matrixWorld.extractBasis(right, up, ahead);
  const tall = Math.tan((view.fov * Math.PI) / 360);
  const wide = (tall * W) / H;
  // How big a lump has to be to cover its share of the back.
  const share = Math.max((wide * 2 * 1.12) / ACROSS, (tall * 2 * 1.1) / DOWN);
  for (const { mesh, x, y, deep, size, spin, turn, n } of lumps) {
    // It boils up from below.
    const starts = 24.3 + ((y + 1.1) / 2.2) * 0.42 + dice(n + 300) * 0.16;
    const come = ease.out(ramp(now, starts, starts + 0.55));
    // Then it is blown to bits, from the middle outwards.
    const [dx, dy] = [x - HEART[0] + (dice(n + 310) - 0.5) * 0.3, y - HEART[1] + (dice(n + 320) - 0.5) * 0.3];
    const away = Math.hypot(dx, dy) || 1;
    const leaves = FULL - 0.02 + Math.min(1.3, away) * 0.2 + dice(n + 330) * 0.06;
    const gone = ramp(now, leaves, leaves + 0.72 + dice(n + 340) * 0.5);
    const push = gone ** 1.3 * 2.9;
    mesh.visible = come > 0 && gone < 1;
    if (!mesh.visible) continue;
    const swirl = gone * 0.5 * (n % 2 ? 1 : -1);
    const [px, py] = [(dx * Math.cos(swirl) - dy * Math.sin(swirl)) / away, (dx * Math.sin(swirl) + dy * Math.cos(swirl)) / away];
    // It never stops rolling.
    const drift = now - 25;
    const roll = 1 + 0.07 * Math.sin(now * 5.2 + n * 1.7);
    const d = deep * lerp(1.35, 1, come) * (1 - 0.42 * gone);
    const at = [lerp(x * 0.45, x, come) + px * push + Math.sin(now * 3.1 + n) * 0.045, y - (1 - come) * 1.5 + py * push + Math.cos(now * 2.7 + n * 2.3) * 0.03 + drift * 0.08];
    mesh.position
      .copy(camera.position)
      .addScaledVector(right, at[0] * wide * d)
      .addScaledVector(up, at[1] * tall * d)
      .addScaledVector(ahead, -d);
    const big = share * deep * 1.62 * size * lerp(0.4, 1, come) * (1 - 0.35 * gone) * roll;
    mesh.scale.setScalar(big);
    mesh.rotation.set(turn.x + spin[0] * (drift * 1.9 + gone * 5), turn.y + spin[1] * (drift * 1.9 + gone * 5), turn.z + spin[2] * (drift * 1.9 + gone * 5));
  }
}

// --- smoke on the launch pad, and behind the rocket ------------------------------------------------------

/** `path(t)` is where the rocket is. The smoke rolls out over the ground from `pad`, and stays wherever the rocket has been. */
export async function lightEngines(pad, path) {
  const lumps = [];
  for (let i = 0; i < 58; i += 1) {
    // A few wisps while the lights count down, then all of it at once.
    const born = i < 12 ? 22.42 + i * 0.045 : 22.96 + (i - 12) * 0.03;
    const a = i * GOLD;
    lumps.push({ mesh: await lump(i, i % 4 === 1 && i < 30 ? WARM : undefined), born, a, reach: i < 12 ? 0.45 + dice(i) * 0.3 : 0.7 + Math.sqrt(((i - 12) * 0.618) % 1) * 2.5, high: 0.1 + dice(i + 5) * 0.35, size: i < 12 ? 0.42 : 0.85 + dice(i + 9) * 0.75, ground: true, n: i });
  }
  for (let i = 0; i < 50; i += 1) {
    // It stops short of the lens, where one lump would hide everything.
    const born = 23.1 + i * 0.029;
    lumps.push({ mesh: await lump(i + 7, i % 4 === 0 ? WARM : undefined), born, a: i * GOLD, reach: 0.22 + dice(i + 400) * 0.42, high: 0, size: 0.95 + dice(i + 410) * 0.65 + Math.max(0, born - 24) * 1.1, ground: false, n: i + 100 });
  }
  return (now) => {
    for (const { mesh, born, a, reach, high, size, ground, n } of lumps) {
      const age = now - born;
      mesh.visible = age > 0 && now < 25.34;
      if (!mesh.visible) continue;
      const out = 1 - Math.exp(-age * (ground ? 2.6 : 2.2));
      const grown = size * (0.16 + 0.84 * (1 - Math.exp(-age * 3.4))) * (1 + age * 0.2);
      if (ground) mesh.position.set(pad.x + Math.sin(a) * reach * out, pad.y + high + out * 0.12 + Math.max(0, age - 0.5) * 0.42 * (0.4 + dice(n) * 0.9), pad.z + Math.cos(a) * reach * out * 0.78);
      else {
        const from = path(born);
        mesh.position.set(from.x + Math.sin(a) * reach * out, Math.max(pad.y, from.y - 0.95) - out * 0.4, from.z + Math.cos(a) * reach * out);
      }
      // Whatever is still close to the lens makes way for the curtain.
      mesh.scale.setScalar(grown * (1 - smooth(ramp(now, 25.05, 25.33))));
      mesh.rotation.x += 0.004;
      mesh.rotation.z += 0.005 * (n % 2 ? 1 : -1);
    }
  };
}
