import { LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace, Texture } from 'three';
import type { PrintQueue } from '../core/print-queue';
import { coverFile, modelFile } from '../data/files';
import { openModel, type Model } from './models';

const PATIENCE_MS = 9000;
const RETRY_AFTER_MS = [500, 1800];
/** Covers, and the landscapes behind the bookcase. */
const isCover = (name: string): boolean => /^(cover|vista)-/.test(name);
const fileOf = (name: string): string => (isCover(name) ? coverFile(name) : modelFile(name));

async function download(name: string): Promise<Blob> {
  const response = await fetch(fileOf(name), { signal: AbortSignal.timeout(PATIENCE_MS) });
  if (!response.ok) throw new Error(`${response.status} for ${name}`);
  return response.blob();
}

/** Downloads a file, trying again a couple of times before giving up. */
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

/** Pictures for textures are stored bottom row first. */
const FOR_TEXTURES: ImageBitmapOptions = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

/** Plain card, for the moment between losing a picture and fetching it again. */
const blank = (): ImageData => new ImageData(new Uint8ClampedArray([251, 245, 232, 255]), 1);

interface Loan<T> {
  readonly item: Promise<T>;
  readonly borrowers: number;
}

/** Shares things between everyone using them, and throws them away when the last one is done. */
class Library<T> {
  private readonly loans = new Map<string, Loan<T>>();

  constructor(private readonly make: (name: string) => Promise<T>, private readonly discard: (item: T) => void) {}

  has(name: string): boolean {
    return this.loans.has(name);
  }

  get entries(): readonly (readonly [string, Promise<T>])[] {
    return [...this.loans].map(([name, { item }]) => [name, item] as const);
  }

  borrow(name: string): Promise<T> {
    const loan = this.loans.get(name);
    if (loan) {
      this.loans.set(name, { ...loan, borrowers: loan.borrowers + 1 });
      return loan.item;
    }
    const item = this.make(name);
    this.loans.set(name, { item, borrowers: 1 });
    // A failed download must not be remembered, or it could never recover.
    item.catch(() => this.loans.delete(name));
    return item;
  }

  giveBack(name: string): void {
    const loan = this.loans.get(name);
    if (!loan) return;
    if (loan.borrowers > 1) {
      this.loans.set(name, { ...loan, borrowers: loan.borrowers - 1 });
      return;
    }
    this.loans.delete(name);
    loan.item.then(this.discard).catch(() => undefined);
  }
}

/** Fetches models and covers, and shares each one between everyone using it. */
export class ArtLoader {
  private readonly models = new Library<Model>(
    async (name) => openModel(await (await this.unwrap(name)).arrayBuffer()),
    ({ mesh }) => mesh.geometry.dispose(),
  );
  private readonly covers = new Library<Texture>((name) => this.makeCover(name), (texture) => texture.dispose());
  /** Downloaded in case they are wanted, but still packed so that they take up little room. */
  private readonly atHand = new Map<string, Promise<Blob>>();
  private anisotropy = 4;

  constructor(private readonly press: PrintQueue<() => void>, private readonly upload: (texture: Texture) => void) {}

  setAnisotropy(value: number): void {
    this.anisotropy = value;
  }

  /** Gives a picture that was painted here to the graphics chip, in its turn. Left to the drawing, two large ones could meet in one frame and make it stutter. */
  handOver(texture: Texture): Promise<void> {
    return this.press.add(() => this.upload(texture));
  }

  /** Downloads things that will probably be wanted soon. */
  async fetchAhead(names: readonly string[]): Promise<void> {
    await Promise.all(names.filter((name) => !this.models.has(name) && !this.covers.has(name)).map((name) => this.packed(name)));
  }

  private packed(name: string): Promise<Blob> {
    const waiting = this.atHand.get(name);
    if (waiting) return waiting;
    const blob = downloadPatiently(name);
    this.atHand.set(name, blob);
    blob.catch(() => this.atHand.delete(name)); // So that asking again really does try again.
    return blob;
  }

  private async unwrap(name: string): Promise<Blob> {
    const blob = await this.packed(name);
    this.atHand.delete(name);
    return blob;
  }

  /** Does a job for the graphics chip when it has a moment. Resolves once it is done. */
  print(job: () => void): Promise<void> {
    return this.press.add(job);
  }

  /** Gets a texture onto the graphics chip. */
  printTexture(texture: Texture): Promise<void> {
    return this.print(() => this.upload(texture));
  }

  borrowModel(name: string): Promise<Model> {
    return this.models.borrow(name);
  }

  borrowCover(name: string): Promise<Texture> {
    return this.covers.borrow(name);
  }

  giveBack(name: string): void {
    (isCover(name) ? this.covers : this.models).giveBack(name);
  }

  private async makeCover(name: string): Promise<Texture> {
    const made = new Texture();
    made.colorSpace = SRGBColorSpace;
    made.minFilter = LinearMipmapLinearFilter;
    made.magFilter = LinearFilter;
    made.anisotropy = this.anisotropy;
    await this.fill(made, name);
    return made;
  }

  private async fill(texture: Texture, name: string): Promise<void> {
    // Unpacked away from the main thread, so nothing on screen has to wait for it.
    const picture = await createImageBitmap(await this.unwrap(name), FOR_TEXTURES);
    texture.dispose(); // A texture cannot change size once it is on the graphics chip.
    texture.image = picture;
    texture.needsUpdate = true;
    await this.printTexture(texture);
    picture.close(); // The graphics chip has its own copy now.
  }

  /** The device has taken the graphics chip away, and every cover on it. */
  lose(): void {
    for (const [, cover] of this.covers.entries)
      cover
        .then((lost) => {
          lost.dispose();
          lost.image = blank();
          lost.needsUpdate = true;
        })
        .catch(() => undefined);
  }

  /** The graphics chip is back, so the covers are fetched again. Models look after themselves. */
  reprint(): void {
    for (const [name, cover] of this.covers.entries) cover.then((lost) => this.fill(lost, name)).catch(() => undefined);
  }

  folder(): ArtFolder {
    return new ArtFolder(this);
  }
}

/** Whatever one thing has borrowed, so that it can all be given back together. */
export class ArtFolder {
  private readonly held: string[] = [];
  private closed = false;

  constructor(private readonly loader: ArtLoader) {}

  async model(name: string): Promise<Model> {
    const model = await this.loader.borrowModel(name);
    this.keep(name);
    return model;
  }

  async cover(name: string): Promise<Texture> {
    const texture = await this.loader.borrowCover(name);
    this.keep(name);
    return texture;
  }

  print(job: () => void): Promise<void> {
    return this.loader.print(job);
  }

  printTexture(texture: Texture): Promise<void> {
    return this.loader.printTexture(texture);
  }

  private keep(name: string): void {
    if (this.closed) this.loader.giveBack(name);
    else this.held.push(name);
  }

  close(): void {
    this.closed = true;
    for (const name of this.held.splice(0)) this.loader.giveBack(name);
  }
}
