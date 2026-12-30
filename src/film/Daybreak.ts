import { clamp } from '../core/spring';
import type { Morning } from './farmLayout';

const SIZE = 352;
const { PI } = Math;

/** Soft limb, warm centre and a little variation at the surface. Painted only once. */
function paintSun(page: Morning): HTMLCanvasElement {
  const disk = document.createElement('canvas');
  disk.width = disk.height = SIZE;
  const ctx = disk.getContext('2d')!;
  const r = SIZE / 2;
  ctx.beginPath();
  ctx.arc(r, r, r, 0, 2 * PI);
  ctx.clip();
  const day = (page - 1) / 4;
  const light = ctx.createRadialGradient(0.96 * r, 0.71 * r, r * 0.06, r, r, r);
  light.addColorStop(0, 'rgb(255,' + (222 + day * 21) + ',' + (158 + day * 34) + ')');
  light.addColorStop(0.62, 'rgb(255,' + (204 + day * 32) + ',' + (123 + day * 48) + ')');
  light.addColorStop(0.9, 'rgb(255,' + (186 + day * 38) + ',' + (91 + day * 50) + ')');
  light.addColorStop(0.98, 'rgb(255,' + (176 + day * 34) + ',' + (71 + day * 42) + ')');
  light.addColorStop(1, '#fff4c6');
  ctx.fillStyle = light;
  ctx.fillRect(0, 0, SIZE, SIZE);
  for (const x of [r * 0.48, r * 1.52]) {
    const blush = ctx.createRadialGradient(x, r * 1.15, 0, x, r * 1.15, 0.28 * r);
    blush.addColorStop(0, '#ff663740');
    blush.addColorStop(1, '#ff553200');
    ctx.fillStyle = blush;
    ctx.fillRect(0, 0, SIZE, SIZE);
  }
  const tile = document.createElement('canvas');
  tile.width = tile.height = 64;
  const pen = tile.getContext('2d')!;
  const grain = pen.createImageData(64, 64);
  let random = 51;
  for (let i = 0; i < grain.data.length; i += 4) {
    random = (random * 16807) % 2147483647;
    grain.data[i] = 255;
    grain.data[i + 1] = grain.data[i + 2] = random % 256;
    grain.data[i + 3] = 255;
  }
  pen.putImageData(grain, 0, 0);
  // Granulation at several scales, baked into the disc so it stays still
  // as the eyelids and mouth move independently above it.
  ctx.globalAlpha = 0.05;
  ctx.drawImage(tile, 0, 0, SIZE, SIZE);
  ctx.globalAlpha = 0.07;
  ctx.drawImage(tile, 0, 0, 29, 29, 0, 0, SIZE, SIZE);
  ctx.globalAlpha = 0.038;
  ctx.fillStyle = ctx.createPattern(tile, 'repeat')!;
  ctx.fillRect(0, 0, SIZE, SIZE);
  return disk;
}

export class Daybreak {
  readonly root = document.createElement('div');
  private readonly face = document.createElement('canvas');
  private readonly disk: HTMLCanvasElement;
  private previous = '';

  constructor(page: Morning) {
    this.root.className = 'farm-sun';
    this.face.width = this.face.height = SIZE;
    this.disk = paintSun(page);
    this.root.append(this.disk, this.face);
    this.draw(0, 0, page === 5 ? 2 : page === 4 ? 1 : 0, 0, 0, 0);
  }

  print(paper: CanvasRenderingContext2D, x: number, y: number, r: number): void {
    const glow = paper.createRadialGradient(x, y, r * 0.6, x, y, r * 2.2);
    glow.addColorStop(0, '#ffd688');
    glow.addColorStop(1, '#ffb04500');
    paper.fillStyle = glow;
    paper.fillRect(x - r * 2.2, y - r * 2.2, r * 4.4, r * 4.4);
    for (const layer of [this.disk, this.face]) paper.drawImage(layer, x - r, y - r, r * 2, r * 2);
  }

  place(x: number, y: number, radius: number): void {
    Object.assign(this.root.style, { left: x - radius + 'px', top: y - radius + 'px', width: radius * 2 + 'px', height: radius * 2 + 'px' });
  }

  draw(lift: number, roll: number, awake: number, breath: number, blink: number, gaze: number): void {
    const rise = 'translateY(' + (-lift * 50).toFixed(2) + '%)';
    const tilt = 'rotate(' + roll.toFixed(3) + 'rad)';
    if (this.root.style.transform !== rise) this.root.style.transform = rise;
    if (this.face.style.transform !== tilt) this.face.style.transform = tilt;
    const key = [awake, breath, blink, gaze].map((v) => v.toFixed(2)).join('/');
    if (key === this.previous) return;
    this.previous = key;
    const p = this.face.getContext('2d')!;
    const radius = SIZE / 2;
    p.setTransform(radius, 0, 0, radius, radius, radius);
    p.clearRect(-1, -1, 2, 2);
    p.lineCap = 'round';
    p.lineWidth = 0.039;
    p.strokeStyle = '#743309';
    for (const side of [-1, 1]) {
      const open = clamp(awake - (side > 0 ? 1 : 0)) * (1 - blink);
      const x = side * 0.336 + gaze * 0.052 * open;
      const y = -0.071 + 0.032 * (1 - open) + Math.abs(gaze) * open * 0.029;
      p.fillStyle = '#682708';
      p.beginPath();
      p.moveTo(x - 0.105, y - 0.033 * (1 - open));
      p.quadraticCurveTo(x, y + 0.040 * (1 - open) + 0.025, x + 0.105, y - 0.033 * (1 - open));
      if (open < 0.5) p.stroke();
      if (open > 0) {
        p.beginPath();
        p.ellipse(x, y, 0.108, 0.127 * open, 0, 0, 2 * PI);
        p.fill();
        p.fillStyle = '#fff5cc';
        p.beginPath();
        p.ellipse(x + 0.032, y - 0.038 * open, 0.030, 0.031 * open, 0, 0, 2 * PI);
        p.fill();
      }
    }
    const w = (0.17 + 0.079 * Math.min(1, awake)) * (1 - 0.47 * breath);
    const y = 0.26 - 0.049 * Math.min(awake, 1) + 0.022 * breath;
    const smile = 0.069 + 0.062 * Math.min(awake, 1);
    p.fillStyle = '#783510';
    p.beginPath();
    p.moveTo(-w, y);
    const base = y + smile * (1 - breath) * 2 / 3;
    const d = 0.155 * breath;
    const corner = w * (0.35 + 0.65 * breath);
    p.bezierCurveTo(-corner, base + d, corner, base + d, w, y);
    p.bezierCurveTo(corner, base - d, -corner, base - d, -w, y);
    p.fill();
    p.stroke();
  }
}
