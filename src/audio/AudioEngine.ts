import voiceTimings from '../data/voice.json';

type Channel = 'music' | 'voice' | 'effects';

const LEVELS: Record<Channel, number> = { music: 0.3, voice: 1, effects: 0.75 };
/** Music level while someone is speaking. */
const DUCKED = 0.1;
const FADE = 0.7;
const MUTE_KEY = 'popalong-muted';

const TIMINGS = voiceTimings as unknown as Record<string, readonly (readonly [number, number])[]>;

interface Speaking {
  readonly name: string;
  readonly source: AudioBufferSourceNode;
  /** When the clip would have begun, had it been played from the top. */
  readonly startedAt: number;
}

function readMuted(): boolean {
  try {
    return localStorage.getItem(MUTE_KEY) === '1';
  } catch {
    return false; // Private browsing can refuse storage. Sound on is a fine default.
  }
}

/** Plays music, narration and effects. Silent until the first tap, as browsers require. */
export class AudioEngine {
  private context: AudioContext | null = null;
  private standby: AudioContext | null = null;
  private master: GainNode | null = null;
  private readonly channels = new Map<Channel, GainNode>();
  private readonly clips = new Map<string, Promise<AudioBuffer | null>>();
  private music: { name: string; source: AudioBufferSourceNode; gain: GainNode } | null = null;
  private wantedMusic: string | null = null;
  private speaking: Speaking | null = null;
  private speechTicket = 0;
  private utterance: Promise<boolean> | null = null;
  private silent = readMuted();
  private dozing = false;

  get muted(): boolean {
    return this.silent;
  }

  get ready(): boolean {
    return this.context?.state === 'running';
  }

  /** A direct visit can make the first tap land on an animal. Prepare the expensive
   * audio device during loading, with no connected channels until a real gesture. */
  warm(): void {
    if (this.context || this.standby) return;
    try {
      this.standby = new AudioContext();
      if (this.standby.state === 'running') void this.standby.suspend().catch(() => undefined);
    } catch {
      // Some devices require even construction to wait for the first tap.
    }
  }

  /** Must be called from a tap or key press. */
  unlock(): void {
    if (!this.context) this.start();
    // iOS also has an "interrupted" state, after a phone call for instance.
    if (this.context && this.context.state !== 'running') this.context.resume().catch(() => undefined);
  }

  private start(): void {
    const context = this.standby ?? new AudioContext();
    this.standby = null;
    this.context = context;
    this.master = context.createGain();
    this.master.gain.value = this.silent ? 0 : 1;
    this.master.connect(context.destination);
    for (const channel of Object.keys(LEVELS) as Channel[]) {
      const gain = context.createGain();
      gain.gain.value = LEVELS[channel];
      gain.connect(this.master);
      this.channels.set(channel, gain);
    }
    if (this.wantedMusic) void this.playMusic(this.wantedMusic);
  }

  setMuted(muted: boolean): void {
    this.silent = muted;
    if (this.context && this.master && !this.dozing) this.master.gain.setTargetAtTime(muted ? 0 : 1, this.context.currentTime, 0.05);
    try {
      localStorage.setItem(MUTE_KEY, muted ? '1' : '0');
    } catch {
      // The choice still applies for this visit.
    }
  }

  /** Stops everything while the app is in the background. */
  setAsleep(asleep: boolean): void {
    if (!this.context || this.dozing) return;
    (asleep ? this.context.suspend() : this.context.resume()).catch(() => undefined);
  }

  /** Fades everything out, and then switches the sound off altogether. */
  doze(): void {
    const { context, master } = this;
    if (!context || !master || this.dozing) return;
    this.dozing = true;
    master.gain.setTargetAtTime(0, context.currentTime, FADE);
    setTimeout(() => {
      if (this.dozing) context.suspend().catch(() => undefined);
    }, FADE * 4000);
  }

  /** The reader is back. */
  rouse(): void {
    const { context, master } = this;
    if (!context || !master || !this.dozing) return;
    this.dozing = false;
    context.resume().catch(() => undefined);
    master.gain.setTargetAtTime(this.silent ? 0 : 1, context.currentTime, FADE / 2);
  }

  preload(names: Iterable<string>): void {
    const context = this.context ?? this.standby;
    if (context) for (const name of names) void this.clip(name, context);
  }

  private clip(name: string, context = this.context): Promise<AudioBuffer | null> {
    if (!context) return Promise.resolve(null);
    const cached = this.clips.get(name);
    if (cached) return cached;
    const loading = fetch(`./audio/${name}.mp3`)
      .then((response) => {
        if (!response.ok) throw new Error(`${response.status} for ${name}`);
        return response.arrayBuffer();
      })
      .then((data) => context.decodeAudioData(data))
      .catch(() => {
        // A missing sound should never stop the story. Forget it so a later tap can retry.
        this.clips.delete(name);
        return null;
      });
    this.clips.set(name, loading);
    return loading;
  }

  async effect(name: string, options: { delay?: number; rate?: number; volume?: number; length?: number } = {}): Promise<void> {
    const buffer = await this.clip(name);
    const channel = this.channels.get('effects');
    if (!buffer || !this.context || !channel) return;
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.playbackRate.value = options.rate ?? 1;
    const gain = this.context.createGain();
    gain.gain.value = options.volume ?? 1;
    source.connect(gain).connect(channel);
    const from = this.context.currentTime + (options.delay ?? 0);
    source.start(from);
    if (options.length === undefined) return;
    // Only the first bit of it, for sounds that come thick and fast.
    gain.gain.setTargetAtTime(0, from + options.length, 0.03);
    source.stop(from + options.length + 0.25);
  }

  /** The clip being spoken. */
  get saying(): string | null {
    return this.speaking?.name ?? null;
  }

  /**
   * Speaks a clip, replacing whatever was being said. `from` skips that many seconds of it.
   * Resolves true if it was heard to the end.
   */
  speak(name: string, delay = 0, from = 0): Promise<boolean> {
    this.hush();
    this.utterance = this.say(name, this.speechTicket, delay, from);
    return this.utterance;
  }

  /** Resolves once nothing is being said, or about to be. */
  async untilQuiet(): Promise<void> {
    while (this.utterance) {
      const { utterance } = this;
      await utterance;
      if (this.utterance === utterance) this.utterance = null;
    }
  }

  private async say(name: string, ticket: number, delay: number, from: number): Promise<boolean> {
    const buffer = await this.clip(name);
    const channel = this.channels.get('voice');
    if (!buffer || !this.context || !channel || ticket !== this.speechTicket) return false;
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(channel);
    const startsAt = this.context.currentTime + delay;
    source.start(startsAt, from);
    this.speaking = { name, source, startedAt: startsAt - from };
    this.duck(true);
    return new Promise((resolve) => {
      source.onended = () => {
        const finished = ticket === this.speechTicket;
        if (finished) {
          this.speaking = null;
          this.duck(false);
        }
        resolve(finished);
      };
    });
  }

  hush(): void {
    this.speechTicket += 1;
    const speaking = this.speaking;
    this.speaking = null;
    if (speaking) speaking.source.stop();
    this.duck(false);
  }

  /** Index of the word being spoken in a clip, or -1. */
  wordAt(name: string): number {
    if (!this.context || this.speaking?.name !== name) return -1;
    const at = this.context.currentTime - this.speaking.startedAt;
    const words = TIMINGS[name] ?? [];
    return words.findLastIndex(([start]) => at >= start - 0.04);
  }

  /** When a word is reached, in seconds from the start of its clip. */
  timeOfWord(name: string, index: number): number {
    return Math.max(0, (TIMINGS[name]?.[index]?.[0] ?? 0) - 0.06);
  }

  private duck(on: boolean): void {
    const channel = this.channels.get('music');
    if (this.context && channel)
      channel.gain.setTargetAtTime(on ? DUCKED : LEVELS.music, this.context.currentTime, on ? 0.12 : 0.6);
  }

  async playMusic(name: string): Promise<void> {
    this.wantedMusic = name;
    if (!this.context || this.music?.name === name) return;
    const buffer = await this.clip(name);
    const channel = this.channels.get('music');
    if (!buffer || !channel || !this.context || this.wantedMusic !== name || this.music?.name === name) return;
    this.fadeOutMusic();
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    const gain = this.context.createGain();
    gain.gain.setValueAtTime(0, this.context.currentTime);
    gain.gain.linearRampToValueAtTime(1, this.context.currentTime + FADE * 2);
    source.connect(gain).connect(channel);
    source.start();
    this.music = { name, source, gain };
  }

  private fadeOutMusic(): void {
    if (!this.music || !this.context) return;
    const { source, gain } = this.music;
    const now = this.context.currentTime;
    gain.gain.cancelScheduledValues(now);
    gain.gain.setTargetAtTime(0, now, FADE / 3);
    source.stop(now + FADE * 2);
    this.music = null;
  }
}
