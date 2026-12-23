/** 12 to 16 seconds. Up past the sun, and the name falls out of the sky, one letter to every note. */
import { actor, bounceDown, clayWord, cutTo, ease, focus, lerp, noFloor, pick, prop, ramp, say, scene, smooth, sparkles, spring, TALL, THREE, track, view } from '../core.js';
import { SKY, TITLE_COLOURS } from '../looks.js';

const LANDS = Array.from({ length: 8 }, (_, i) => 12.25 + i * 0.25);
/** The letters, whichever way the name is set. On a phone it is stacked: Pop, along. */
let letters;
const clouds = [];
const friends = [];
/** Who, how far along the name, how tall, which way they face; and on a phone where they stand. */
const CAST = [
  ['rooster', 0.45, 1.9, -0.1, [-2.7, 2.8, -1.7, 2.7]], ['owl', 1.5, 1.7, 0.1, [-3.3, -2.75, 0.3, 1.75]], ['robot', 2.55, 1.9, 0, [-1.7, -2.55, 0.3, 1.9]], ['elephant-happy', 3.6, 2.1, 0, [0.1, 2.1, -1.7, 2.9]],
  ['trex', 4.55, 2.2, 0.05, [2.75, 2.1, -1.7, 3.2]], ['fox', 5.5, 1.7, -0.05, [0.55, -2.75, 0.3, 1.75]], ['tiger-angry', 6.5, 1.8, 0, [2.2, -2.8, 0.3, 1.8]], ['bunny-scared', 7.5, 1.7, 0, [3.6, -2.75, 0.3, 1.75]],
];
const PLACES = pick(
  [[-8.6, -2.3, 1.5, 3.4], [-4.9, -2.5, 2.2, 3.7], [-0.6, -2.45, 2.4, 4.2], [3.6, -2.5, 2.1, 3.8], [8.2, -2.3, 1.5, 3.6], [-6.8, -2.0, -1.6, 3.4], [-2.4, -2.1, -1.8, 3.6], [2.0, -2.05, -1.7, 3.5], [6.1, -2.0, -1.6, 3.6], [-10.8, -1.6, -2, 3.2], [10.9, -1.6, -2, 3.2], [-9.5, 4.6, -9, 2.4], [8.4, 5.2, -10, 2.8], [-1.5, 6.6, -14, 2.6], [13, 1.8, -9, 2.6], [-14, 2.2, -10, 2.8]],
  [[-4.5, -5.6, 2.3, 3.6], [-0.2, -5.9, 2.9, 4.4], [4.4, -5.6, 2.2, 3.7], [-2.4, -5.0, -0.6, 3.6], [2.4, -5.1, -0.7, 3.6], [-6.4, -4.9, -1.4, 3.4], [6.5, -4.9, -1.4, 3.4], [-4.9, 0.0, -2.6, 2.7], [5.0, -0.2, -2.7, 2.7], [-5.2, 8.6, -9, 2.6], [5.4, 10.2, -10, 3.0], [-0.6, 13.4, -12, 2.6], [-4.6, -12.5, -7, 3.0], [4.4, -14.5, -8, 3.2]],
);

export const title = {
  name: 'title',
  from: 12,
  to: 16,
  async build() {
    noFloor();
    cutTo({ ...SKY, ambient: 1.62, keyPower: 1.72 });
    const lines = pick([['Popalong', 3.5, 0.35, 0.3]], [['Pop', 4.65, 2.3, -0.6], ['along', 3.15, -2.9, 1.0]]);
    letters = [];
    for (const [text, size, y, z] of lines) {
      const word = await clayWord(text, { size, colours: TITLE_COLOURS.slice(letters.length), tight: 0.05 });
      scene.add(word.root);
      letters.push(...word.letters.map((letter) => ({ ...letter, size, y, z })));
    }
    for (const [x, y, z, size] of PLACES) {
      const cloud = await prop('cloud');
      cloud.position.set(x, y, z);
      cloud.rotation.y = (Math.random() - 0.5) * 0.7;
      scene.add(cloud);
      clouds.push({ cloud, size, x, y, front: z > -3 });
    }
    for (const [name, slot, tall, turn, phone] of CAST) {
      const [at, base, z, size] = pick([letters[0].home.x + ((letters[7].home.x - letters[0].home.x) * slot) / 7.4, 0.85, -1.15, tall], phone);
      const who = await actor(name, size);
      who.root.position.set(at, -4, z);
      who.root.rotation.y = turn;
      scene.add(who.root);
      friends.push({ ...who, at, base, z });
    }
  },
  tick(t, dt, clock) {
    letters.forEach((letter, i) => {
      const since = t - LANDS[i] + 0.36;
      const high = bounceDown(since, pick(13, 19), 0.36);
      const landed = t - LANDS[i];
      const squash = landed > 0 ? Math.exp(-landed * 7) * Math.cos(landed * 24) * 0.32 : high > 0.4 ? -0.14 : 0;
      const wave = Math.max(0, Math.sin(clamp01((t - 14.5 - i * 0.055) / 0.42) * Math.PI)) * 0.75;
      const leave = ease.in(ramp(t, 15.55 + i * 0.03, 16.05 + i * 0.03));
      letter.root.position.set(letter.home.x, letter.y + high + wave + leave * 15, letter.z);
      letter.root.scale.set(letter.size * (1 + squash * 0.5), letter.size * (1 - squash), letter.size * (1 + squash * 0.5));
      letter.root.rotation.set(-0.06, Math.sin(clock * 1.4 + i) * 0.05 + (wave > 0 ? wave * 0.4 : 0), [-0.09, 0.06, -0.05, 0.1, -0.07, 0.05, 0.08, -0.06][i] + Math.sin(landed * 20) * Math.exp(-Math.max(0, landed) * 6) * (landed > 0 ? 0.16 : 0));
      if (landed >= 0 && landed < dt) sparkles.burst(new THREE.Vector3(letter.home.x, letter.y - letter.size * 0.38, letter.z + 0.9), ['star', 'paper'], TITLE_COLOURS, 9, 1.15);
    });
    for (const { cloud, size, x, y, front } of clouds) {
      // Clouds are springy. They feel every letter that lands near them.
      let dip = 0;
      if (front) LANDS.forEach((at, i) => { const s = t - at; if (s > 0) dip += Math.exp(-s * 5) * Math.sin(s * 17) * Math.exp(-(((letters[i].home.x - x) / 2.6) ** 2)) * 0.3; });
      cloud.scale.set(size * (1 + dip * 0.3), size * (1 - dip * 0.8), size);
      cloud.position.y = y - dip * 0.8;
      cloud.position.x = x + Math.sin(clock * 0.3 + x) * 0.15;
    }
    friends.forEach((who, i) => {
      const up = spring(t - (14 + (i * 3 % 8) * 0.0625), 10, 0.4);
      const bob = Math.max(0, Math.sin((t - 14.5) * Math.PI * 4 + i)) * 0.12 * smooth(ramp(t, 14.5, 14.7));
      who.root.position.set(who.at, who.base + lerp(-1.75, 0, up) + bob - ease.in(ramp(t, 15.5, 15.85)) * 5, who.z);
      if (t >= 14.75 + (i % 4) * 0.125) who.toy.strike('b');
      who.root.scale.setScalar(Math.max(0.001, Math.min(1, up * 1.6)));
      who.root.visible = up > 0.02;
      who.update(dt, clock);
    });
  },
  look(t) {
    const [pitch, far, y] = move(t);
    Object.assign(view, { yaw: lerp(-7, 5, smooth(ramp(t, 12, 16))), pitch, far, fov: pick(26, 44), roll: 0, shake: LANDS.reduce((sum, at) => sum + (t > at ? 0.035 * Math.exp(-(t - at) * 14) : 0), 0), breath: 1 });
    view.at.set(0, y, 0);
    focus.at = far - 0.5;
    focus.open = 20;
  },
  over(t) {
    if (TALL) say(t, [['Pop-up', 14.5], ['stories', 14.62], ['/'], ['that', 14.75], ['come', 14.87], ['alive', 15.0]], { y: 1395, size: 116, edge: '#1f78c8', out: 15.6 });
    else say(t, [['Pop-up', 14.5], ['stories', 14.62], ['that', 14.75], ['come', 14.87], ['alive', 15.0]], { y: 985, size: 76, out: 15.6 });
  },
};
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const move = track(pick([[12, 3, 22.5, -6.5], [12.42, 5, 23, 0.0], [14.2, 6, 22.2, -0.15], [15.4, 7, 21.3, -0.2], [16, 40, 17, -4.5]], [[12, 3, 24, -11], [12.42, 4, 24.5, -1.8], [14.2, 5, 24, -1.9], [15.4, 6, 23, -1.9], [16, 40, 19, -7]]));
