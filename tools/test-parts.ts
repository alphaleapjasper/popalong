/**
 * Shares the browser tests out among several machines so that all of them finish at about the same time.
 *
 *   npx playwright test --project=laptop --list | node tools/test-parts.ts 3/18 > part.txt
 *   npx playwright test --project=laptop --test-list part.txt
 *
 * `tests/e2e/seconds.json` says how long each test takes on those machines. New tests need no entry. When the parts drift
 * apart, bring it up to date from the logs of a run:
 *
 *   gh run view RUN --log | node tools/test-parts.ts learn
 */
import { readFileSync, writeFileSync } from 'node:fs';

export type Seconds = Readonly<Record<string, number>>;

/** For a test in a file that nobody has timed yet. */
const UNKNOWN = 30;
const TIMES = new URL('../tests/e2e/seconds.json', import.meta.url);

/** Without browser and line, so that a test is known again after something above it has changed. */
export const nameOf = (test: string): string => test.replace(/^\[[^\]]+\] › /, '').replace(/^(tests\/e2e\/)?([^:›]+):\d+:\d+/, '$2');

/** All tests that Playwright lists. It says itself how many there are, so none can get lost on the way. */
export function testsIn(list: string): string[] {
  const tests = list.split('\n').map((line) => line.trim()).filter((line) => line.startsWith('['));
  const total = Number(list.match(/Total: (\d+) tests?/)?.[1]);
  if (!total || tests.length !== total) throw new Error(`Playwright lists ${total} tests, but ${tests.length} were understood`);
  return tests;
}

export function secondsOf(test: string, seconds: Seconds): number {
  const name = nameOf(test);
  const known = seconds[name];
  if (known !== undefined) return known;
  const file = name.split(' › ')[0];
  const others = Object.entries(seconds).filter(([other]) => other.startsWith(`${file} › `)).map(([, time]) => time).sort((a, b) => a - b);
  return others[Math.floor(others.length / 2)] ?? UNKNOWN;
}

/** The longest test first, and always to the part that has the least to do. */
export function partsOf(tests: readonly string[], seconds: Seconds, count: number): string[][] {
  const ordered = [...tests].sort((a, b) => secondsOf(b, seconds) - secondsOf(a, seconds) || a.localeCompare(b));
  const empty = Array.from({ length: count }, () => ({ tests: [] as string[], time: 0 }));
  return ordered.reduce((parts, test) => {
    const least = parts.reduce((best, { time }, i) => (time < parts[best]!.time ? i : best), 0);
    return parts.map((part, i) => (i === least ? { tests: [...part.tests, test], time: part.time + secondsOf(test, seconds) } : part));
  }, empty).map((part) => part.tests);
}

const UNITS: Readonly<Record<string, number>> = { ms: 0.001, s: 1, m: 60 };

/** How long every test took, out of the log of a run. Tests that were left out take no time. */
export function timesIn(log: string): Seconds {
  const plain = log.replace(/\u001b\[[0-9;?]*[A-Za-z]/g, '');
  const ran = [...plain.matchAll(/✓\s+\d+ (\[laptop\] › .+) \(([\d.]+)(ms|s|m)\)/g)].map(([, test, time, unit]) => [nameOf(test!), Math.max(1, Math.round(Number(time) * UNITS[unit!]!))] as const);
  const left = [...plain.matchAll(/ -\s+\d+ (\[laptop\] › .+)/g)].map(([, test]) => [nameOf(test!.trim()), 1] as const);
  return Object.fromEntries([...left, ...ran].sort(([a], [b]) => a.localeCompare(b)));
}

function main(what: string): void {
  const input = readFileSync(0, 'utf8');
  const seconds = JSON.parse(readFileSync(TIMES, 'utf8')) as Seconds;
  if (what === 'learn') {
    writeFileSync(TIMES, `${JSON.stringify({ ...seconds, ...timesIn(input) }, null, 2)}\n`);
    return;
  }
  const [part, count] = what.split('/').map(Number);
  if (!part || !count || part > count) throw new Error('Say which part, such as 3/18, or "learn"');
  process.stdout.write(`${partsOf(testsIn(input), seconds, count)[part - 1]!.join('\n')}\n`);
}

if (process.argv[1]?.endsWith('test-parts.ts')) main(process.argv[2] ?? '');
