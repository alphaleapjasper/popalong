// Keeps the books readable without a connection. Anything seen once is kept, and refreshed quietly
// in the background the next time there is a connection.
const SHELF = 'popalong-v11';
let readUntil = 0;
const streaming = new Set();

// A child can turn pages much faster than the network can save the whole book.
// Give the visible photograph and films priority over offline copies, including
// on browsers which do not report a connection speed.
async function letReaderGoFirst() {
  while (streaming.size || readUntil > Date.now()) {
    if (streaming.size) await Promise.allSettled(streaming);
    else await new Promise((resolve) => setTimeout(resolve, readUntil - Date.now()));
  }
}

// Return the network response to the player immediately. A range starting at
// zero is often the complete film. Only save it if it spans every byte.
function streamMovie(event) {
  const { request } = event;
  const response = fetch(request);
  const save = response.then(async (film) => {
    const range = /^bytes 0-(\d+)\/(\d+)$/i.exec(film.headers.get('Content-Range') ?? '');
    if (film.status !== 200 && !(film.status === 206 && range && Number(range[1]) + 1 === Number(range[2]))) return;
    const headers = new Headers(film.headers);
    headers.delete('Content-Range');
    const whole = new Response(film.clone().body, { headers });
    const shelf = await caches.open(SHELF);
    await shelf.put(request.url, whole);
  }).catch(() => undefined);
  streaming.add(save);
  event.waitUntil(save.finally(() => streaming.delete(save)));
  return response;
}

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((names) => Promise.all(names.filter((n) => n.startsWith('popalong-') && n !== SHELF).map((n) => caches.delete(n))))
      .then(() => self.clients.claim()),
  );
});

async function fetchAndKeep(request) {
  const response = await fetch(request);
  if (response.ok && response.status === 200) {
    const shelf = await caches.open(SHELF);
    await shelf.put(request, response.clone());
  }
  return response;
}

// Native movie players seek by byte range. In particular, WebKit can ask for
// just the first two bytes before it decides whether it can play a movie.
async function playFromCache(response, range) {
  const bytes = /^bytes=(\d*)-(\d*)$/i.exec(range ?? '');
  if (!bytes || (!bytes[1] && !bytes[2])) return response;
  const file = await response.blob();
  const start = bytes[1] ? Number(bytes[1]) : Math.max(0, file.size - Number(bytes[2]));
  const end = bytes[1] && bytes[2] ? Math.min(file.size - 1, Number(bytes[2])) : file.size - 1;
  if (start > end) return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + file.size } });
  return new Response(file.slice(start, end + 1), {
    status: 206,
    headers: {
      'Content-Type': file.type, 'Accept-Ranges': 'bytes',
      'Content-Length': String(end - start + 1),
      'Content-Range': 'bytes ' + start + '-' + end + '/' + file.size,
    },
  });
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(
    // Scripts ask with an Origin header and saved copies were fetched without one. The files are the same.
    caches.match(request, { ignoreVary: true }).then((kept) => {
      const path = new URL(request.url).pathname;
      if (/\/films\/sun-\d+\/full\//.test(path)) {
        // Farm files are versioned. An already saved plate needs no refresh.
        const movie = /\.(mp4|webm)$/.test(path);
        if (kept) return movie ? playFromCache(kept, request.headers.get('Range')) : kept;
        readUntil = Date.now() + 1500;
        return movie ? streamMovie(event) : fetchAndKeep(request);
      }
      const fresh = fetchAndKeep(request);
      // The page itself is always fetched first, so new versions arrive straight away.
      if (request.mode === 'navigate' || !kept) return fresh.catch(() => kept ?? Response.error());
      event.waitUntil(fresh.catch(() => undefined));
      return kept;
    }),
  );
});

// The app asks for every model, cover and sound once it is idle, so the books work offline.
self.addEventListener('message', (event) => {
  if (event.data?.type !== 'keep' || !Array.isArray(event.data.files)) return;
  event.waitUntil(
    caches.open(SHELF).then(async (shelf) => {
      for (const file of event.data.files) {
        if (await shelf.match(file, { ignoreVary: true })) continue;
        if (streaming.size || readUntil > Date.now()) {
          await letReaderGoFirst();
          if (await shelf.match(file, { ignoreVary: true })) continue;
        }
        await shelf.add(file).catch(() => undefined);
      }
    }),
  );
});
