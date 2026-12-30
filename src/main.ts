import '@fontsource/andika/latin-400.css';
import '@fontsource/andika/latin-700.css';
import '@fontsource/londrina-solid/latin-900.css';
import './styles.css';
import type { Snapshot } from './app/App';
import { graphics } from './scene/graphics';

const SETTLE_MS = 4000;

const canvas = document.querySelector<HTMLCanvasElement>('#stage');
const host = document.querySelector<HTMLElement>('#app');

function showProblem(message: string): void {
  if (!host) return;
  const note = document.createElement('p');
  note.className = 'problem';
  note.setAttribute('role', 'alert');
  note.textContent = message;
  host.replaceChildren(note);
}

async function openShelf(canvas: HTMLCanvasElement, host: HTMLElement): Promise<void> {
  // A direct link may be inspected while its reader module is still in flight.
  const opening: Snapshot = {
    scene: 'opening', page: 0, open: 0, settled: false, ready: false, arriving: true,
    spreadsInBook: 0, textures: 0, shapes: 0, finery: 0, resting: false, pictures: 0, saying: null,
  };
  let reader: { readonly snapshot: Snapshot } | undefined;
  Object.defineProperty(window, 'popalong', { get: () => reader?.snapshot ?? opening });
  const nativeOnly = !graphics();
  const Shelf = nativeOnly ? (await import('./app/NativeShelf')).NativeShelf : (await import('./app/App')).App;
  const app = new Shelf(canvas, host);
  reader = app;
  if (import.meta.env.DEV) Object.defineProperty(window, 'studio', { value: app });
  await app.start();
  document.documentElement.classList.add('ready');
  // Reading online works without this, so a failure here is not worth interrupting anyone for.
  if (import.meta.env.PROD) window.setTimeout(() => {
    void import('./app/offline').then(({ startOffline }) => startOffline(nativeOnly)).catch(() => undefined);
  }, SETTLE_MS);
}

if (canvas && host) void openShelf(canvas, host).catch(() => showProblem('The books could not be loaded. Check the connection, then reload the page.'));
