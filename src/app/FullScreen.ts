import type { Hud } from '../ui/Hud';

/** What a browser has for filling the screen. iPads before iOS 16.4 only know the names that start with webkit. */
export interface Screenful {
  readonly documentElement: {
    requestFullscreen?(options?: FullscreenOptions): Promise<void>;
    webkitRequestFullscreen?(): void;
  };
  readonly fullscreenEnabled?: boolean;
  readonly webkitFullscreenEnabled?: boolean;
  readonly fullscreenElement?: unknown;
  readonly webkitFullscreenElement?: unknown;
  exitFullscreen?(): Promise<void>;
  webkitExitFullscreen?(): void;
  addEventListener(type: string, listener: () => void): void;
}

export const NO_FULL_SCREEN = 'This browser does not allow full screen here.';

/** The book on the whole screen, without the bars of the browser. */
export class FullScreen {
  constructor(private readonly page: Screenful, changed: (isFull: boolean) => void) {
    // The Escape key and a swipe lead out of it as well, so only the browser knows.
    for (const type of ['fullscreenchange', 'webkitfullscreenchange']) page.addEventListener(type, () => changed(this.isFull));
  }

  /** Not on iPhones: there only films may fill the screen. */
  get isPossible(): boolean {
    return Boolean(this.page.fullscreenEnabled ?? this.page.webkitFullscreenEnabled);
  }

  get isFull(): boolean {
    return Boolean(this.page.fullscreenElement ?? this.page.webkitFullscreenElement);
  }

  /** There or back. False if the browser does not allow it. */
  async toggle(): Promise<boolean> {
    if (!this.isPossible) return false;
    const { page } = this;
    try {
      if (this.isFull) await (page.exitFullscreen ? page.exitFullscreen() : page.webkitExitFullscreen?.());
      else if (page.documentElement.requestFullscreen) await page.documentElement.requestFullscreen({ navigationUI: 'hide' });
      else page.documentElement.webkitRequestFullscreen?.();
      return true;
    } catch {
      return false;
    }
  }
}

/** The button for it, which both bookcases have. */
export function fullScreenFor(hud: Pick<Hud, 'offerFullScreen' | 'setFullScreen'>): FullScreen {
  const fullScreen = new FullScreen(document, (isFull) => hud.setFullScreen(isFull));
  // Somebody who has put it on their home screen has it full already.
  if (fullScreen.isPossible && !matchMedia('(display-mode: fullscreen)').matches) hud.offerFullScreen();
  return fullScreen;
}
