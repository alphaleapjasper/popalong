/** Splits a page into whole sentences. */
export const sentencesOf = (text: string): string[] => text.split(/(?<=[.!?])\s+/);

/** Index of the first word of the sentence that a word belongs to. */
export function sentenceStart(text: string, word: number): number {
  let start = 0;
  for (const sentence of sentencesOf(text)) {
    const next = start + sentence.split(/\s+/).length;
    if (word < next) return start;
    start = next;
  }
  return start;
}
