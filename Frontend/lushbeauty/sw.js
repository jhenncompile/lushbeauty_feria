const CACHE = 'lushbeauty-shell-__VERSIÓN__'
const APP_SHELL = /* PRECACHE */ []
const STATIC = new Set(APP_SHELL)

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) =>
    cache.addAll(APP_SHELL.map((path) => new Request(path, { cache: 'reload' }))),
  ).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((key) => key.startsWith('lushbeauty-shell-') && key !== CACHE).map((key) => caches.delete(key)),
  )).then(() => self.clients.claim()))
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== self.location.origin ||
      url.pathname === '/api' || url.pathname.startsWith('/api/')) return

  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(async () =>
      (await (await caches.open(CACHE)).match('/index.html')) ?? Response.error(),
    ))
  } else if (STATIC.has(url.pathname)) {
    event.respondWith(caches.open(CACHE).then(async (cache) => (await cache.match(url.pathname)) ?? fetch(request)))
  }
})
