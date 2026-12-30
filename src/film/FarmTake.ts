import { isSavingData } from '../app/connection';
import { smoothstep } from '../core/spring';
import type { Actor, Animal, Box } from './farmLayout';

interface Clip {
  name: string;
  video: HTMLVideoElement;
  url: string;
  rest: boolean;
}

/** Time in seconds on the clip's own clock. */
export interface Cue {
  at: number;
  run: () => void;
}

interface Player {
  actor: Actor;
  rest: Clip;
  call: Clip;
  reply?: Clip;
  action?: Clip;
  playNext: boolean;
  later?: Clip;
  respondIn?: number;
  active?: Clip;
  fading?: Clip;
  next: number;
  turn: number;
  waiting: number;
  lastFrame: number;
  cues?: Cue[];
  suspended?: boolean;
}

function position(video: HTMLVideoElement, [l, t, r, b]: Box): void {
  Object.assign(video.style, {
    left: l / 1672 * 100 + '%', top: t / 941 * 100 + '%',
    width: (r - l) / 1672 * 100 + '%', height: (b - t) / 941 * 100 + '%',
  });
}

/**
 * The camera is locked. Each animal has its own small, silent films, registered to
 * the same photograph at both ends. Only moving regions need decoding. The browser
 * presents frames directly, without a canvas readback or a full-page texture upload.
 */
export class FarmTake {
  private readonly players = new Map<string, Player>();
  private group?: Player;
  private visits = 0;
  private started = false;
  private wide?: Clip;
  private warmingAfterRun = false;
  private readonly savingData = isSavingData();

  constructor(private readonly land: HTMLElement, cast: readonly Actor[], file: (part: string) => string, opening: boolean) {
    const moving = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    const clip = (actor: Actor, rest: boolean, extra?: Actor['reply']): Clip => {
      const video = document.createElement('video');
      video.muted = true;
      video.defaultMuted = true;
      video.playsInline = true;
      video.preload = 'auto';
      video.disablePictureInPicture = true;
      video.dataset.animal = actor.id;
      video.dataset.motion = rest ? (extra ? 'reply' : 'rest') : 'call';
      const name = extra?.name ?? actor.id + (rest ? '-rest' : '');
      video.dataset.take = name;
      position(video, extra?.motion ?? (rest && actor.rest ? actor.rest : actor.motion));
      return { name, video, rest, url: file(name + '.mp4') };
    };
    for (const actor of cast) {
      const rest = clip(actor, true);
      const call = clip(actor, false);
      const reply = actor.reply && clip(actor, true, actor.reply);
      const action = actor.action && clip(actor, false, actor.action);
      this.players.set(actor.id, { actor, rest, call, reply, action, playNext: !!actor.action?.first, next: this.players.size * 0.59, waiting: 0, lastFrame: 0, turn: 0 });
      if (moving && opening && !this.savingData) call.video.src = call.url;
      // Fetch the beginning of a longer first action alongside the photograph.
      // Some children tap as soon as they see the page.
      if (action?.name === 'horse-run') {
        this.wide = action;
        if (moving && !this.savingData) action.video.src = action.url;
      }
    }
    const first = this.players.values().next().value?.rest;
    if (moving && first) first.video.src = first.url;
  }

  /** Have a decodable first frame ready, even while the rest of the film is arriving. */
  preload(): void {
    if (this.started) return;
    this.started = true;
    document.addEventListener('visibilitychange', this.visibility);
    // Give the run priority over the other clips while the page turns.
    if (this.savingData) return;
    if (this.wide) {
      if (!this.wide.video.hasAttribute('src')) this.wide.video.src = this.wide.url;
      this.warmingAfterRun = true;
      return;
    }
    this.warmActors();
  }

  private warmActors(): void {
    for (const { rest, call, action, actor } of this.players.values()) {
      const first = actor.action?.first && action ? action : call;
      for (const clip of [rest, first]) {
        if (!clip.video.hasAttribute('src')) clip.video.src = clip.url;
      }
    }
  }

  private start(player: Player, clip: Clip): void {
    if (player.active === clip) return;
    this.stop(player, true);
    if (clip.name === 'horse-run') {
      // The other two animals are in this shot, watching the horse. Leave
      // just one decoder running for the whole group.
      for (const p of this.players.values()) {
        if (p !== player) this.stop(p);
        p.respondIn = undefined;
      }
      this.group = player;
    }
    player.active = clip;
    player.waiting = player.lastFrame = 0;
    const { video } = clip;
    if (!video.hasAttribute('src') || video.error) video.src = clip.url;
    this.land.append(video);
    if (video.currentTime > 0) video.currentTime = 0;
    video.playbackRate = clip.rest ? 0.94 + (player.turn % 4) * 0.026 : 1;
    video.style.opacity = '0';
    this.play(player, clip);
  }

  private play(player: Player, clip: Clip): void {
    player.suspended = document.hidden;
    if (player.suspended) return;
    void clip.video.play().catch(() => {
      if (clip.video.paused && player.active === clip && !player.suspended) {
        // The child can still hear the call if the browser declined playback.
        player.cues?.[0]?.run();
        this.stop(player);
      }
    });
  }

  private readonly visibility = (): void => {
    for (const player of this.players.values()) {
      const clip = player.active;
      if (!clip || clip.video.ended) continue;
      if (document.hidden) {
        player.suspended = true;
        clip.video.pause();
      } else if (player.suspended) this.play(player, clip);
    }
  };

  private stop(player: Player, takingOver = false): void {
    if (this.group === player) this.group = undefined;
    player.fading?.video.remove();
    player.fading = undefined;
    const clip = player.active;
    if (!clip) return;
    clip.video.pause();
    // A tap can arrive mid-blink. Let the last idle pose dissolve over two
    // or three frames as the animal starts its reply.
    if (takingOver && clip.rest && clip.video.isConnected) player.fading = clip;
    else clip.video.remove();
    player.active = undefined;
    player.cues = undefined;
    player.later = undefined;
    player.suspended = false;
    // Stagger the pauses as well as the first movements. No two animals stay in step.
    player.turn += 1;
    const gap = (player.turn * 0.618 + player.actor.hit[0] * 13) % 1;
    player.next = this.players.size === 2 ? 0.38 + 1.35 * gap : 0.6 + 2.45 * gap;
  }

  /** A tap during the spoken line can take over the same performance without a jump.
   * Only the child's own taps advance the choice between calling and playing. */
  call(id: string, cues?: (take: string) => Cue[], how: 'tap' | 'ground' | 'answer' = 'tap'): string | undefined {
    const player = this.players.get(id);
    if (!player || this.group) return;
    player.respondIn = undefined;
    const { action, call } = player;
    const touched = cues && how !== 'answer';
    const next = action && touched && (how === 'ground' || player.playNext) ? action : call;
    // A child asking for a different action can interrupt the storyteller.
    if (touched && player.active === call && !player.cues && next !== call) this.stop(player);
    if (player.active && !player.active.rest) {
      const { video } = player.active;
      if (!video.ended && (!Number.isFinite(video.duration) || video.duration - video.currentTime >= 0.28)) {
        if (cues && !player.cues) player.cues = cues(player.active.name);
        return player.active.name;
      }
      this.stop(player);
    }
    this.start(player, next);
    player.cues = cues?.(next.name);
    if (action && touched) {
      player.playNext = next === call;
      // Wait for the current movie to finish downloading before warming its alternate.
      const later = next === call ? action : call;
      if (!this.savingData && !later.video.hasAttribute('src')) player.later = later;
    }
    return next.name;
  }

  /** A neighbouring animal looks up, without interrupting a tap of its own. */
  notice(id: Animal, delay: number): void {
    const player = this.players.get(id);
    if (this.group || !player || (player.active && !player.active.rest)) return;
    if (player.reply && player.active !== player.reply) {
      const { video, url } = player.reply;
      if (!video.hasAttribute('src')) video.src = url;
      player.respondIn = delay;
    } else if (!player.active) player.next = Math.min(player.next, delay);
  }

  calling(id: string): boolean {
    return this.players.get(id)?.active?.rest === false;
  }

  get runTime(): number | undefined { return this.group?.active?.video.currentTime; }

  actionTime(id: Animal): number | undefined {
    const player = this.players.get(id);
    if (player?.action && player.active === player.action) return player.action.video.currentTime;
  }

  update(dt: number): void {
    // An adjacent, unseen page only needs its opening pose until it comes onscreen.
    this.preload();
    // A child can tap a friend the instant the horse stops. Use the remaining
    // playback time to prepare those clips once the network is free.
    if (this.warmingAfterRun && this.wide?.video.networkState === HTMLMediaElement.NETWORK_IDLE) {
      this.warmingAfterRun = false;
      this.warmActors();
    }
    let performing = false;
    let first: Player | undefined;
    for (const player of this.players.values()) {
      if (this.group && this.group !== player) continue;
      if (player.respondIn !== undefined && player.reply && (player.respondIn -= dt) <= 0) {
        player.respondIn = undefined;
        if (!player.active || player.active.rest) this.start(player, player.reply);
      }
      if (!player.active) {
        player.next -= dt;
        if (player.next <= 0) {
          // An occasional glance breaks up a long run of the same movement.
          // On metered connections leave this take until a child asks for it.
          const glance = !this.savingData && player.turn % 3 === 2 ? player.reply : null;
          this.start(player, glance ?? player.rest);
        }
      }
      const clip = player.active;
      if (!clip) {
        if (!first || player.next < first.next) first = player;
        continue;
      }
      performing = true;
      if (player.suspended) continue;
      const { video } = clip;
      // A slow start must not cut off the end of the movement. Only time out
      // a player whose media clock actually stopped advancing.
      player.waiting = player.lastFrame === video.currentTime ? player.waiting + dt : 0;
      player.lastFrame = video.currentTime;
      if (player.fading) {
        const former = player.fading.video;
        former.style.opacity = String(Math.max(0, Number(former.style.opacity) - dt / 0.11));
        if (former.style.opacity === '0') {
          former.remove();
          player.fading = undefined;
        }
      }
      if (video.ended || video.error || player.waiting > 5) {
        if (!video.ended && !video.currentTime) player.cues?.[0]?.run();
        this.stop(player);
        continue;
      }
      if (video.readyState < 2 || video.seeking || !Number.isFinite(video.duration)) continue;
      if (player.later && video.currentTime > 0.24 && video.networkState === HTMLMediaElement.NETWORK_IDLE) {
        player.later.video.src = player.later.url;
        player.later = undefined;
      }
      // Buffering or backgrounding the browser can suspend the picture.
      // Keep the sounds on its clock, and cancel unfired cues on a page turn.
      while (player.cues?.length && player.cues[0]!.at <= video.currentTime) player.cues.shift()!.run();
      const opacity = smoothstep(0, 0.105, video.currentTime) * smoothstep(0, 0.16, video.duration - video.currentTime);
      const value = String(opacity);
      if (video.style.opacity !== value) video.style.opacity = value;
    }
    if (!performing && first) first.next = Math.min(first.next, 0.18);
  }

  hide(): void {
    this.visits += 1;
    this.started = false;
    this.warmingAfterRun = false;
    document.removeEventListener('visibilitychange', this.visibility);
    let index = 0;
    for (const player of this.players.values()) {
      this.stop(player);
      player.playNext = !!player.actor.action?.first;
      player.respondIn = undefined;
      // Relinquish the decoders when we leave, even if the page itself is cached.
      for (const clip of [player.rest, player.call, player.reply, player.action]) {
        if (!clip?.video.hasAttribute('src')) continue;
        const { video } = clip;
        video.removeAttribute('src');
        video.load();
      }
      player.next = ((index++ + this.visits) % this.players.size) * 0.54;
    }
  }

  dispose(): void {
    this.hide();
    this.players.clear();
  }
}
