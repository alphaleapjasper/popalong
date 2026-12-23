/** 12 to 16 seconds. Up past the sun, and the name falls out of the sky, one letter to every note. */
import { actor, bounceDown, clayWord, cutTo, ease, focus, lerp, noFloor, prop, ramp, say, scene, smooth, sparkles, spring, THREE, track, view } from '../core.js';
import { SKY, TITLE_COLOURS } from '../looks.js';

const LANDS = Array.from({ length: 8 }, (_, i) => 12.25 + i * 0.25);
let word;
const clouds = [];
const friends = [];
const CAST = [
  ['rooster', 0.45, 1.9, -0.1], ['owl', 1.5, 1.7, 0.1], ['robot', 2.55, 1.9, 0], ['elephant-happy', 3.6, 2.1, 0],
  ['trex', 4.55, 2.2, 0.05], ['fox', 5.5, 1.7, -0.05], ['tiger-angry', 6.5, 1.8, 0], ['bunny-scared', 7.5, 1.7, 0],
];

export const title = {
  name: 'title',
  from: 12,
  to: 16,
  async build() {
    noFloor();
    cutTo({ ...SKY, ambient: 1.62, keyPower: 1.72 });
    word = await clayWord('Popalong', { size: 3.5, colours: TITLE_COLOURS, tight: 0.05 });
    scene.add(word.root);
    const places = [[-8.6, -2.3, 1.5, 3.4], [-4.9, -2.5, 2.2, 3.7], [-0.6, -2.45, 2.4, 4.2], [3.6, -2.5, 2.1, 3.8], [8.2, -2.3, 1.5, 3.6], [-6.8, -2.0, -1.6, 3.4], [-2.4, -2.1, -1.8, 3.6], [2.0, -2.05, -1.7, 3.5], [6.1, -2.0, -1.6, 3.6], [-10.8, -1.6, -2, 3.2], [10.9, -1.6, -2, 3.2], [-9.5, 4.6, -9, 2.4], [8.4, 5.2, -10, 2.8], [-1.5, 6.6, -14, 2.6], [13, 1.8, -9, 2.6], [-14, 2.2, -10, 2.8]];
    for (const [x, y, z, size] of places) {
      const cloud = await prop('cloud');
      cloud.position.set(x, y, z);
      cloud.rotation.y = (Math.random() - 0.5) * 0.7;
      scene.add(cloud);
      clouds.push({ cloud, size, x, y, front: z > -3 });
    }
    for (const [name, slot, tall, turn] of CAST) {
      const who = await actor(name, tall);
      const at = word.letters[0].home.x + ((word.letters[7].home.x - word.letters[0].home.x) * slot) / 7.4;
      who.root.position.set(at, -4, -1.15);
      who.root.rotation.y = turn;
      scene.add(who.root);
      friends.push({ ...who, at });
    }
  },
  tick(t, dt, clock) {
    word.letters.forEach((letter, i) => {
      const since = t - LANDS[i] + 0.36;
      const high = bounceDown(since, 13, 0.36);
      const landed = t - LANDS[i];
      const squash = landed > 0 ? Math.exp(-landed * 7) * Math.cos(landed * 24) * 0.32 : high > 0.4 ? -0.14 : 0;
      const wave = Math.max(0, Math.sin(clamp01((t - 14.5 - i * 0.055) / 0.42) * Math.PI)) * 0.75;
      const leave = ease.in(ramp(t, 15.55 + i * 0.03, 16.05 + i * 0.03));
      letter.root.position.set(letter.home.x, 0.35 + high + wave + leave * 15, 0.3);
      letter.root.scale.set(3.5 * (1 + squash * 0.5), 3.5 * (1 - squash), 3.5 * (1 + squash * 0.5));
      letter.root.rotation.set(-0.06, Math.sin(clock * 1.4 + i) * 0.05 + (wave > 0 ? wave * 0.4 : 0), [-0.09, 0.06, -0.05, 0.1, -0.07, 0.05, 0.08, -0.06][i] + Math.sin(landed * 20) * Math.exp(-Math.max(0, landed) * 6) * (landed > 0 ? 0.16 : 0));
      if (landed >= 0 && landed < dt) sparkles.burst(new THREE.Vector3(letter.home.x, -1.0, 1.2), ['star', 'paper'], TITLE_COLOURS, 9, 1.15);
    });
    for (const { cloud, size, x, y, front } of clouds) {
      // Clouds are springy. They feel every letter that lands near them.
      let dip = 0;
      if (front) LANDS.forEach((at, i) => { const s = t - at; if (s > 0) dip += Math.exp(-s * 5) * Math.sin(s * 17) * Math.exp(-(((word.letters[i].home.x - x) / 2.6) ** 2)) * 0.3; });
      cloud.scale.set(size * (1 + dip * 0.3), size * (1 - dip * 0.8), size);
      cloud.position.y = y - dip * 0.8;
      cloud.position.x = x + Math.sin(clock * 0.3 + x) * 0.15;
    }
    friends.forEach((who, i) => {
      const up = spring(t - (14 + (i * 3 % 8) * 0.0625), 10, 0.4);
      const bob = Math.max(0, Math.sin((t - 14.5) * Math.PI * 4 + i)) * 0.12 * smooth(ramp(t, 14.5, 14.7));
      who.root.position.set(who.at, lerp(-0.9, 0.85, up) + bob - ease.in(ramp(t, 15.5, 15.85)) * 5, -1.15);
      if (t >= 14.75 + (i % 4) * 0.125) who.toy.strike('b');
      who.root.scale.setScalar(Math.max(0.001, Math.min(1, up * 1.6)));
      who.root.visible = up > 0.02;
      who.update(dt, clock);
    });
  },
  look(t) {
    const [pitch, far, y] = move(t);
    Object.assign(view, { yaw: lerp(-7, 5, smooth(ramp(t, 12, 16))), pitch, far, fov: 26, roll: 0, shake: LANDS.reduce((sum, at) => sum + (t > at ? 0.035 * Math.exp(-(t - at) * 14) : 0), 0), breath: 1 });
    view.at.set(0, y, 0);
    focus.at = far - 0.5;
    focus.open = 20;
  },
  over(t) {
    say(t, [['Pop-up', 14.5], ['stories', 14.62], ['that', 14.75], ['come', 14.87], ['alive', 15.0]], { y: 985, size: 76, out: 15.6 });
  },
};
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const move = track([[12, 3, 22.5, -6.5], [12.42, 5, 23, 0.0], [14.2, 6, 22.2, -0.15], [15.4, 7, 21.3, -0.2], [16, 40, 17, -4.5]]);
