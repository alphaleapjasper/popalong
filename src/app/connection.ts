interface Connection {
  readonly saveData?: boolean;
  readonly type?: string;
}

export const connectionNow = (): Connection | undefined => (navigator as Navigator & { connection?: Connection }).connection;

/** Whether the reader has asked their browser to download as little as possible. */
export const isSavingData = (): boolean => connectionNow()?.saveData === true;
