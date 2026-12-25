// Keeps the books readable without a connection. Anything seen once is kept, and refreshed quietly
// in the background the next time there is a connection.
const SHELF = 'popalong-v11';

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

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(
    // Scripts ask with an Origin header and saved copies were fetched without one. The files are the same.
    caches.match(request, { ignoreVary: true }).then((kept) => {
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
        if (!(await shelf.match(file, { ignoreVary: true }))) await shelf.add(file).catch(() => undefined);
      }
    }),
  );
});
