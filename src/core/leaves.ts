/** The stack of stiff pages in a book, and the physics of turning them. */
export interface Leaf {
  /** 0 is flat on the right, PI is flat on the left. */
  readonly angle: number;
  readonly velocity: number;
}

export interface LeavesState {
  readonly leaves: readonly Leaf[];
  /** Spread the book is open at or heading to. 0 is the closed front cover. */
  readonly spread: number;
  /** Leaf currently held by a finger, if any. */
  readonly held: number | null;
}

export type TurnDirection = 'forward' | 'back';

const STIFFNESS = 34;
const DAMPING = 8.4;
const BOUNCE = 0.16;
const REST_ANGLE = 0.0015;
const REST_VELOCITY = 0.02;
const MAX_STEP = 1 / 60;
const MAX_FRAME = 0.1;
const TIPPING_POINT = 0.34;
/** Finger speed, in page-widths per second, that counts as a flick. */
const FLICK_SPEED = 0.9;

const clamp = (value: number, low: number, high: number): number => Math.min(high, Math.max(low, value));

const restAngle = (leafIndex: number, spread: number): number => (leafIndex < spread ? Math.PI : 0);

export function createLeaves(spreadCount: number): LeavesState {
  return {
    leaves: Array.from({ length: spreadCount }, () => ({ angle: 0, velocity: 0 })),
    spread: 0,
    held: null,
  };
}

export function goTo(state: LeavesState, spread: number): LeavesState {
  return { ...state, spread: clamp(Math.round(spread), 0, state.leaves.length), held: null };
}

/** Radians between the two pages of a spread. Spread `n` lies between leaf `n - 1` and leaf `n`. */
export function openness(state: LeavesState, spread: number): number {
  const left = state.leaves[spread - 1]?.angle ?? 0;
  const right = state.leaves[spread]?.angle ?? 0;
  return Math.max(0, left - right);
}

function stepLeaf(leaf: Leaf, target: number, dt: number): Leaf {
  const settled = Math.abs(leaf.angle - target) < REST_ANGLE && Math.abs(leaf.velocity) < REST_VELOCITY;
  if (settled) return leaf.angle === target && leaf.velocity === 0 ? leaf : { angle: target, velocity: 0 };
  const velocity = leaf.velocity + (STIFFNESS * (target - leaf.angle) - DAMPING * leaf.velocity) * dt;
  const angle = leaf.angle + velocity * dt;
  if (angle > Math.PI) return { angle: Math.PI, velocity: -velocity * BOUNCE };
  if (angle < 0) return { angle: 0, velocity: -velocity * BOUNCE };
  return { angle, velocity };
}

export function stepLeaves(state: LeavesState, elapsed: number): LeavesState {
  let remaining = Math.min(elapsed, MAX_FRAME);
  let leaves = state.leaves;
  while (remaining > 1e-6) {
    const dt = Math.min(remaining, MAX_STEP);
    leaves = leaves.map((leaf, i) => (i === state.held ? leaf : stepLeaf(leaf, restAngle(i, state.spread), dt)));
    remaining -= dt;
  }
  return { ...state, leaves };
}

export function isSettled(state: LeavesState): boolean {
  return (
    state.held === null &&
    state.leaves.every((leaf, i) => leaf.velocity === 0 && leaf.angle === restAngle(i, state.spread))
  );
}

const heldLeaf = (state: LeavesState, direction: TurnDirection): number | null => {
  const index = direction === 'forward' ? state.spread : state.spread - 1;
  return index >= 0 && index < state.leaves.length ? index : null;
};

/** Moves a page with the finger. `progress` runs 0 to 1 across the whole turn. */
export function dragLeaf(state: LeavesState, direction: TurnDirection, progress: number): LeavesState {
  const index = heldLeaf(state, direction);
  if (index === null) return state;
  const along = clamp(progress, 0, 1) * Math.PI;
  const angle = direction === 'forward' ? along : Math.PI - along;
  return {
    ...state,
    held: index,
    leaves: state.leaves.map((leaf, i) => (i === index ? { angle, velocity: 0 } : leaf)),
  };
}

/** Lets go of a page. `speed` is positive in the direction of the turn. */
export function releaseLeaf(state: LeavesState, speed: number): LeavesState {
  if (state.held === null) return state;
  const index = state.held;
  const forward = index === state.spread;
  const angle = state.leaves[index]?.angle ?? 0;
  const progress = (forward ? angle : Math.PI - angle) / Math.PI;
  const completes = speed > FLICK_SPEED || (progress > TIPPING_POINT && speed > -FLICK_SPEED);
  const spread = completes ? state.spread + (forward ? 1 : -1) : state.spread;
  return { ...state, spread, held: null };
}
