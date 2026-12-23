import { FPS, expose, pass_time, pen, resetClock, sheet, W, H, SCALE, TALL } from './core.js';
import { SHOTS } from './shots.js';

let current = null;
let done = 0;
const starts = (shot) => shot.from + (shot.late ?? 0);
const ends = (shot) => shot.to + (shot.late ?? 0);

/** Sets up whichever shot covers this moment, and rolls forward to it. */
async function goTo(n) {
  const t = n / FPS;
  const shot = SHOTS.find((s) => t >= starts(s) - 1e-6 && t < ends(s) - 1e-6) ?? SHOTS[SHOTS.length - 1];
  if (current !== shot) {
    if (current) throw new Error('One shot to a page.');
    current = shot;
    window.reseed(Math.round(shot.from * 1000) + 7);
    resetClock();
    await shot.build();
    done = Math.round((starts(shot) - (shot.early ?? 0.05)) * FPS);
  }
  while (done < n) {
    const at = done / FPS - (shot.late ?? 0);
    pass_time(1 / FPS, (dt, clock) => shot.tick(at, dt, clock));
    done += 1;
  }
}

/** One finished frame, as a picture. */
async function frame(n, quality = 0.95) {
  await goTo(n);
  // Every shot has its own clock.
  const t = n / FPS - (current.late ?? 0);
  current.look(t);
  expose(t, () => current.over?.(t));
  // The vertical film plays round and round, so it melts into its own first frame instead (see README.md).
  const dark = TALL ? 0 : Math.max((t - 60.2) / 0.75, 0);
  if (dark > 0) {
    pen.globalAlpha = Math.min(1, dark);
    pen.fillStyle = '#0d0f2c';
    pen.fillRect(0, 0, W * SCALE, H * SCALE);
    pen.globalAlpha = 1;
  }
  const blob = await new Promise((resolve) => sheet.toBlob(resolve, 'image/jpeg', quality));
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let text = '';
  for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(text);
}

window.film = { frame, ends: SHOTS.map(ends), FPS };
