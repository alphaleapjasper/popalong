import { LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace, Texture } from 'three';
import manifest from '../data/art.json';

export interface SpriteInfo {
  readonly w: number;
  readonly h: number;
  /** Rows of 1s and 0s: where the paper is. */
  readonly mask?: readonly string[];
  /** Height relative to the resting pose. */
  readonly scale?: number;
}

const SPRITES = manifest as Record<string, SpriteInfo>;
const PATIENCE_MS = 9000;
const RETRY_AFTER_MS = [500, 1800];

export function spriteInfo(name: string): SpriteInfo {
  const info = SPRITES[name];
  if (!info) throw new Error(`No artwork named "${name}". Run "npm run art".`);
  return info;
}

async function fetchPicture(name: string): Promise<HTMLImageElement> {
  const response = await fetch(`./art/${name}.webp`, { signal: AbortSignal.timeout(PATIENCE_MS) });
  if (!response.ok) throw new Error(`${response.status} for ${name}`);
  const address = URL.createObjectURL(await response.blob());
  try {
    const image = new Image();
    image.src = address;
    await image.decode();
    return image;
  } finally {
    URL.revokeObjectURL(address);
  }
}

/** Downloads a picture, trying again a couple of times before giving up. */
export async function loadPicture(name: string): Promise<HTMLImageElement> {
  for (const wait of RETRY_AFTER_MS) {
    try {
      return await fetchPicture(name);
    } catch {
      await new Promise((resolve) => window.setTimeout(resolve, wait));
    }
  }
  return fetchPicture(name);
}

interface Loan {
  readonly texture: Promise<Texture>;
  readonly borrowers: number;
}

/** Shares each picture between everyone using it, and frees it when the last one is done. */
export class ArtLoader {
  private readonly loans = new Map<string, Loan>();
  private anisotropy = 4;

  setAnisotropy(value: number): void {
    this.anisotropy = value;
  }

  borrow(name: string): Promise<Texture> {
    const loan = this.loans.get(name);
    if (loan) {
      this.loans.set(name, { ...loan, borrowers: loan.borrowers + 1 });
      return loan.texture;
    }
    const texture = loadPicture(name).then((image) => {
      const made = new Texture(image);
      made.colorSpace = SRGBColorSpace;
      made.minFilter = LinearMipmapLinearFilter;
      made.magFilter = LinearFilter;
      made.anisotropy = this.anisotropy;
      made.needsUpdate = true;
      return made;
    });
    this.loans.set(name, { texture, borrowers: 1 });
    // A failed download must not be remembered, or the picture could never recover.
    texture.catch(() => this.loans.delete(name));
    return texture;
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
