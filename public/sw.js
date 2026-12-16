const CACHE_NAME = 'mayuan-v__SW_CACHE_VERSION__';
const PRECACHE_STATIC_URLS = [
  './favicon.png',
  './logo.png',
  './icon-512.png',
  './manifest.webmanifest',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then(async (cache) => {
        await cache.addAll(PRECACHE_STATIC_URLS);
        const indexRes = await fetch('./index.html', { cache: 'reload' });
        if (indexRes.ok) {
          await cache.put('./index.html', indexRes.clone());
          await cache.put('./', indexRes);
        }
      })
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

async function revalidateInBackground(request, isNavigate) {
  try {
    const response = await fetch(request);
    if (response && response.ok) {
      const cache = await caches.open(CACHE_NAME);
      await cache.put(request, response.clone());
      if (isNavigate) {
        const path = new URL(request.url).pathname;
        if (path === '/' || path.endsWith('/index.html')) {
          await cache.put('./index.html', response.clone());
          await cache.put('./', response);
        }
      }
    }
    return response;
  } catch {
    return null;
  }
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname === '/healthz') return;

  const isNavigate = request.mode === 'navigate';

  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached =
        (await cache.match(request)) || (isNavigate ? await cache.match('./index.html') : null);

      if (cached) {
        event.waitUntil(revalidateInBackground(request, isNavigate));
        return cached;
      }

      const networkResponse = await revalidateInBackground(request, isNavigate);
      if (networkResponse) return networkResponse;

      if (isNavigate) {
        const fallback = await cache.match('./index.html');
        if (fallback) return fallback;
      }
      return Response.error();
    }),
  );
});
