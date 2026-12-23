import '@fontsource/andika/latin-400.css';
import '@fontsource/andika/latin-700.css';
import '@fontsource/londrina-solid/latin-900.css';
import './styles.css';
import { App } from './app/App';
import { startOffline } from './app/offline';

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

if (canvas && host) {
  try {
    const app = new App(canvas, host);
    Object.defineProperty(window, 'popalong', { get: () => app.snapshot });
    if (import.meta.env.DEV) Object.defineProperty(window, 'studio', { value: app }); // For tools/dev.
    app.start().then(
      () => {
        document.documentElement.classList.add('ready');
        // Reading online works without this, so a failure here is not worth interrupting anyone for.
        if (import.meta.env.PROD) window.setTimeout(() => void startOffline().catch(() => undefined), SETTLE_MS);
      },
      () => showProblem('The books could not be loaded. Check the connection, then reload the page.'),
    );
  } catch {
    showProblem('This browser cannot show the pop-up books. Try the latest Chrome, Safari, Edge or Firefox.');
  }
}
