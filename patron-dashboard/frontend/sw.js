// VeriNova AI — Service Worker
const CACHE = "verinova-v1";

// Uygulama kabuğunu önbelleğe al (login ekranı hemen açılsın)
self.addEventListener("install", e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll(["/", "/manifest.json"]))
  );
  self.skipWaiting();
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// API istekleri her zaman ağdan, statik dosyalar önbellekten
self.addEventListener("fetch", e => {
  if (e.request.url.includes("/api/")) {
    // API: her zaman canlı veri
    return;
  }
  e.respondWith(
    caches.match(e.request).then(cached => cached || fetch(e.request))
  );
});
