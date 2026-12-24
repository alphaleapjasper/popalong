import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ACTS } from '../../src/acts';
import { LIBRARY } from '../../src/data/library';
import { NOISES } from '../../src/data/noises';
import { hasModel } from '../../src/data/toys';

const source = (name: string): string => readFileSync(`src/acts/${name}.ts`, 'utf8');
const found = (text: string, what: RegExp): string[] => [...text.matchAll(what)].map((match) => match[1] ?? '');

const pages = LIBRARY.flatMap((book) => book.spreads.map((spread, i) => ({ name: `${book.id}, page ${i + 1}`, spread, acts: ACTS[book.id][i] ?? {} })));

describe('the scenes', () => {
  it.each(pages)('gives everybody something to do in $name', ({ spread, acts }) => {
    expect(spread.puppets.map((p) => p.id).filter((id) => !acts[id])).toEqual([]);
  });

  it.each(pages)('only asks for people who are there in $name', ({ spread, acts }) => {
    const here = new Set(spread.puppets.map((p) => p.id));
    for (const [id, { with: others = [] }] of Object.entries(acts)) {
      expect(others.filter((other) => !here.has(other))).toEqual([]);
      // A name that is nobody's belongs to a scene that follows another one.
      if (!here.has(id)) expect(others.length).toBeGreaterThan(0);
    }
  });

  it.each(LIBRARY)('has everything it needs behind the scenery of "$title"', ({ id, spreads }) => {
    const declared = spreads.flatMap((spread) => spread.extras ?? []);
    expect([...new Set(declared)].sort()).toEqual([...new Set(found(source(id), /\.extra\('([\w-]+)'/g))].sort());
    expect(declared.filter((name) => !hasModel(name))).toEqual([]);
  });

  it.each(LIBRARY)('has every sound ready for "$title"', ({ id }) => {
    const used = [source('kit'), source(id)].flatMap((text) => [...found(text, /\.(?:sound|beat)\('([\w-]+)'/g), ...(/\.splash\(/.test(text) ? ['splash'] : [])]);
    expect([...NOISES[id]].sort()).toEqual([...new Set(used)].sort());
    expect(NOISES[id].filter((name) => !existsSync(`public/audio/${name}.mp3`))).toEqual([]);
  });
});
