import type { TurnDirection } from '../core/leaves';
import type { Point } from '../core/pick';

export interface GestureHandlers {
  readonly tap: (point: Point) => void;
  /** `from` is where the finger first came down. */
  readonly drag: (direction: TurnDirection, progress: number, from: Point) => void;
  /** `speed` is in page-turns per second, positive in the direction of the turn. */
  readonly release: (speed: number) => void;
  readonly canDrag: () => boolean;
}

export interface Gestures {
  /** Lets go of everything being held, for when the book moves on by itself. */
  readonly cancel: () => void;
}

interface Track {
  readonly startX: number;
  readonly startY: number;
  lastX: number;
  lastTime: number;
  speed: number;
  dragging: TurnDirection | null;
}

/** Travel, in pixels, before a wobbly tap becomes a swipe. */
const SWIPE_START = 18;

/** Turns fingers into taps and page turns. A second finger can tap while the first one turns. */
export function watchGestures(surface: HTMLElement, handlers: GestureHandlers): Gestures {
  const tracks = new Map<number, Track>();
  const turnWidth = (): number => Math.min(surface.clientWidth * 0.62, 620);

  const down = (event: PointerEvent): void => {
    if (event.button !== 0) return;
    surface.setPointerCapture(event.pointerId);
    tracks.set(event.pointerId, {
      startX: event.clientX,
      startY: event.clientY,
      lastX: event.clientX,
      lastTime: event.timeStamp,
      speed: 0,
      dragging: null,
    });
  };

  const move = (event: PointerEvent): void => {
    const track = tracks.get(event.pointerId);
    if (!track) return;
    const dx = event.clientX - track.startX;
    const dy = event.clientY - track.startY;
    const someoneElse = [...tracks.values()].some((t) => t !== track && t.dragging);
    if (!track.dragging && !someoneElse && Math.abs(dx) > SWIPE_START && Math.abs(dx) > Math.abs(dy) * 1.2 && handlers.canDrag())
      track.dragging = dx < 0 ? 'forward' : 'back';
    if (!track.dragging) return;
    const sign = track.dragging === 'forward' ? -1 : 1;
    const elapsed = Math.max(1, event.timeStamp - track.lastTime) / 1000;
    const instant = ((event.clientX - track.lastX) * sign) / turnWidth() / elapsed;
    track.speed = track.speed * 0.6 + instant * 0.4;
    track.lastX = event.clientX;
    track.lastTime = event.timeStamp;
    handlers.drag(track.dragging, Math.max(0, (dx * sign - SWIPE_START) / turnWidth()), { x: track.startX, y: track.startY });
  };

  const up = (event: PointerEvent): void => {
    const track = tracks.get(event.pointerId);
    if (!track) return;
    tracks.delete(event.pointerId);
    if (track.dragging) {
      const stale = event.timeStamp - track.lastTime > 90;
      handlers.release(event.type === 'pointercancel' || stale ? 0 : track.speed);
    } else if (event.type === 'pointerup') {
      handlers.tap({ x: event.clientX, y: event.clientY });
    }
  };

  const block = (event: Event): void => event.preventDefault();
  surface.addEventListener('pointerdown', down);
  surface.addEventListener('pointermove', move);
  surface.addEventListener('pointerup', up);
  surface.addEventListener('pointercancel', up);
  surface.addEventListener('contextmenu', block);
  return { cancel: () => tracks.clear() };
}
