import { describe, expect, it } from 'vitest';
import { sentenceStart } from '../../src/core/sentences';

const TEXT = 'Time for bed, dinosaurs. T-rex gives a great big goodnight roar!';

describe('picking the story up again', () => {
  it.each([
    [0, 0],
    [3, 0],
    [4, 4],
    [9, 4],
  ])('goes from word %i back to word %i', (word, start) => {
    expect(sentenceStart(TEXT, word)).toBe(start);
  });

  it('starts at the beginning when nothing had been read yet', () => {
    expect(sentenceStart(TEXT, -1)).toBe(0);
  });
});
