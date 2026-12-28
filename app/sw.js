// Keeps the last copy, so the app opens without a connection too.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open('world');
    try {
      const r = await fetch(e.request, {cache: 'no-cache'});
      if (r.ok) c.put(e.request, r.clone());
      return r;
    } catch (x) {
      const old = await c.match(e.request, {ignoreSearch: true});
      if (old) return old;
      throw x;
    }
  })());
});
