export interface Press<T> {
  readonly print: (item: T) => void;
  readonly nextFrame: (run: () => void) => void;
  /** False while the graphics chip has been taken away by the device. */
  readonly working: () => boolean;
}

interface Order<T> {
  readonly item: T;
  readonly done: () => void;
  readonly fail: (reason: unknown) => void;
}

/** Hands pictures to the graphics chip one per frame, because several at once would make the book stutter. */
export class PrintQueue<T> {
  private readonly orders: Order<T>[] = [];
  private inTurn = false;
  private scheduled = false;

  constructor(private readonly press: Press<T>) {}

  /** Until this is called nothing is moving yet, so there is no need to wait for the next frame. */
  takeTurns(): void {
    this.inTurn = true;
  }

  /** Resolves once the picture can be drawn without delay. */
  add(item: T): Promise<void> {
    return new Promise((done, fail) => {
      this.orders.push({ item, done, fail });
      if (this.inTurn || !this.press.working()) this.schedule();
      else this.printNext();
    });
  }

  private schedule(): void {
    if (this.scheduled) return;
    this.scheduled = true;
    this.press.nextFrame(() => {
      this.scheduled = false;
      if (this.press.working()) this.printNext();
      if (this.orders.length) this.schedule();
    });
  }

  private printNext(): void {
    const order = this.orders.shift();
    if (!order) return;
    try {
      this.press.print(order.item);
      order.done();
    } catch (error) {
      order.fail(error);
    }
  }
}
