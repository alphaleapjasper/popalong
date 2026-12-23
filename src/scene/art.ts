import { LinearFilter, LinearMipmapLinearFilter, MirroredRepeatWrapping, SRGBColorSpace, Texture } from 'three';
import type { PrintQueue } from '../core/print-queue';
import manifest from '../data/art.json';
import { pictureFile } from '../data/pictures';

export interface SpriteInfo {
  readonly w: number;
  readonly h: number;
  /** Rows of 1s and 0s: where the paper is. */
  readonly mask?: readonly string[];
  /** Height relative to the resting pose. */
  readonly scale?: number;
}

const SPRITES = manifest as Record<string, SpriteInfo>;
/** Painted paper that is repeated across the table and the sky. */
export const WALLPAPER = 'grain';
const PATIENCE_MS = 9000;
const RETRY_AFTER_MS = [500, 1800];

export function spriteInfo(name: string): SpriteInfo {
  const info = SPRITES[name];
  if (!info) throw new Error(`No artwork named "${name}". Run "npm run art".`);
  return info;
}

async function download(name: string): Promise<Blob> {
  const response = await fetch(pictureFile(name), { signal: AbortSignal.timeout(PATIENCE_MS) });
  if (!response.ok) throw new Error(`${response.status} for ${name}`);
  return response.blob();
}

/** Downloads a picture, trying again a couple of times before giving up. */
async function downloadPatiently(name: string): Promise<Blob> {
  for (const wait of RETRY_AFTER_MS) {
    try {
      return await download(name);
    } catch {
      await new Promise((resolve) => window.setTimeout(resolve, wait));
    }
  }
  return download(name);
}

/** Pictures for textures are stored bottom row first, and keep the colours hidden in their clear parts. */
const FOR_TEXTURES: ImageBitmapOptions = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

/** Clear paper, for the moment between losing a picture and fetching it again. */
const blank = (): ImageData => new ImageData(new Uint8ClampedArray([251, 245, 232, 0]), 1);

interface Loan {
  readonly texture: Promise<Texture>;
  readonly borrowers: number;
}

/** Shares each picture between everyone using it, and frees it when the last one is done. */
export class ArtLoader {
  private readonly loans = new Map<string, Loan>();
  /** Downloaded in case they are wanted, but still packed so that they take up little room. */
  private readonly atHand = new Map<string, Promise<Blob>>();
  private anisotropy = 4;

  constructor(private readonly press: PrintQueue<Texture>) {}

  setAnisotropy(value: number): void {
    this.anisotropy = value;
  }

  /** Downloads pictures that will probably be wanted soon. */
  async fetchAhead(names: readonly string[]): Promise<void> {
    await Promise.all(names.filter((name) => !this.loans.has(name)).map((name) => this.packed(name)));
  }

  private packed(name: string): Promise<Blob> {
    const waiting = this.atHand.get(name);
    if (waiting) return waiting;
    const blob = downloadPatiently(name);
    this.atHand.set(name, blob);
    blob.catch(() => this.atHand.delete(name)); // So that asking again really does try again.
    return blob;
  }

  /** Unpacks a picture away from the main thread, so nothing on screen has to wait for it. */
  async unpack(name: string, options?: ImageBitmapOptions): Promise<ImageBitmap> {
    const blob = await this.packed(name);
    this.atHand.delete(name);
    return createImageBitmap(blob, options);
  }

  /** Gets a texture onto the graphics chip. Resolves once drawing it costs nothing extra. */
  print(texture: Texture): Promise<void> {
    return this.press.add(texture);
  }

  borrow(name: string): Promise<Texture> {
    const loan = this.loans.get(name);
    if (loan) {
      this.loans.set(name, { ...loan, borrowers: loan.borrowers + 1 });
      return loan.texture;
    }
    const texture = this.makeTexture(name);
    this.loans.set(name, { texture, borrowers: 1 });
    // A failed download must not be remembered, or the picture could never recover.
    texture.catch(() => this.loans.delete(name));
    return texture;
  }

  private async makeTexture(name: string): Promise<Texture> {
    const made = new Texture();
    made.colorSpace = SRGBColorSpace;
    made.minFilter = LinearMipmapLinearFilter;
    made.magFilter = LinearFilter;
    made.anisotropy = this.anisotropy;
    if (name === WALLPAPER) made.wrapS = made.wrapT = MirroredRepeatWrapping;
    await this.fill(made, name);
    return made;
  }

  private async fill(texture: Texture, name: string): Promise<void> {
    const picture = await this.unpack(name, FOR_TEXTURES);
    texture.dispose(); // A texture cannot change size once it is on the graphics chip.
    texture.image = picture;
    texture.needsUpdate = true;
    await this.print(texture);
    // The graphics chip has its own copy now. Wallpaper is the exception, as each wall hangs it differently.
    if (name !== WALLPAPER) picture.close();
  }

  /** The device has taken the graphics chip away, and every picture on it. */
  lose(): void {
    this.withPictures((lost) => {
      lost.dispose();
      lost.image = blank();
      lost.needsUpdate = true;
    });
  }

  /** The graphics chip is back, so everything in use is fetched again. */
  reprint(): void {
    this.withPictures((lost, name) => this.fill(lost, name));
  }

  private withPictures(act: (texture: Texture, name: string) => void | Promise<void>): void {
    for (const [name, { texture }] of this.loans)
      // One that fails stays blank until its page is opened again.
      if (name !== WALLPAPER) texture.then((made) => act(made, name)).catch(() => undefined);
  }

  giveBack(name: string): void {
    const loan = this.loans.get(name);
    if (!loan) return;
    if (loan.borrowers > 1) {
      this.loans.set(name, { ...loan, borrowers: loan.borrowers - 1 });
      return;
    }
    this.loans.delete(name);
    loan.texture.then((texture) => texture.dispose()).catch(() => undefined);
  }

  folder(): ArtFolder {
    return new ArtFolder(this);
  }
}

/** The pictures one thing has borrowed, so they can all be given back together. */
export class ArtFolder {
  private readonly held: string[] = [];
  private closed = false;

  constructor(private readonly loader: ArtLoader) {}

  async load(name: string): Promise<Texture> {
    const texture = await this.loader.borrow(name);
    if (this.closed) this.loader.giveBack(name);
    else this.held.push(name);
    return texture;
  }

  close(): void {
    this.closed = true;
    for (const name of this.held.splice(0)) this.loader.giveBack(name);
  }
}
