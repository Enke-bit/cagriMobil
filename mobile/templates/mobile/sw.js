/* MedicalPoint Çağrı — service worker (kapsam: {{ url_prefix }}/)
 *
 * Sözleşme:
 *   - Önbellek YALNIZCA statik varlıklar ve çevrimdışı kabuk içindir.
 *   - /api/* ve tüm POST istekleri ağdan geçer, asla önbelleğe yazılmaz.
 *   - HTML sayfaları önbelleğe alınmaz (oturum bilgisi taşır).
 *   - Gezinme isteği başarısız olursa {{ url_prefix }}/offline gösterilir.
 *   - Yeni sürüm kendiliğinden devralmaz: kullanıcı onaylar (skip-waiting).
 *
 * Bu dosya Jinja ile sunucuda üretilir; sürüm bilgisi önbellek adına girer.
 */
const CACHE = "{{ cache_name }}";
const CACHE_PREFIX = "mp-mobile-";
const PREFIX = "{{ url_prefix }}";
const OFFLINE_URL = PREFIX + "/offline";

const PRECACHE = [
  OFFLINE_URL,
  PREFIX + "/static/mobile/css/mobile.css?v={{ asset_version }}",
  PREFIX + "/static/mobile/js/mobile.js?v={{ asset_version }}",
  PREFIX + "/static/mobile/icons/icon-192.png",
  PREFIX + "/static/mobile/icons/icon-512.png",
  PREFIX + "/static/mobile/icons/maskable-512.png",
  PREFIX + "/static/mobile/icons/apple-touch-icon-180.png",
  PREFIX + "/static/mobile/icons/favicon-32.png"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(PRECACHE))
      .catch(() => undefined)  // bir varlık eksikse kurulum yine tamamlanır
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys
          .filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

/** Önbellek önceliği: yalnızca sürümlü statik varlıklar için. */
async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response && response.ok) {
    const cache = await caches.open(CACHE);
    cache.put(request, response.clone());
  }
  return response;
}

/** Gezinme: ağdan; başarısızsa çevrimdışı kabuğu. */
async function navigation(request) {
  try {
    return await fetch(request);
  } catch (error) {
    const cached = await caches.match(OFFLINE_URL);
    if (cached) return cached;
    return new Response("Çevrimdışı", {
      status: 503,
      headers: { "Content-Type": "text/plain; charset=utf-8" }
    });
  }
}

self.addEventListener("fetch", event => {
  const request = event.request;

  if (request.method !== "GET") return;  // yazma istekleri: dokunma

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;  // dış kaynak: dokunma

  // API her zaman ağdan gelir: veri cihazda kalmaz.
  if (url.pathname.startsWith(PREFIX + "/api/")) return;

  // Statik varlıklar: sürüm anahtarlı önbellek.
  if (url.pathname.startsWith(PREFIX + "/static/")) {
    event.respondWith(cacheFirst(request));
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(navigation(request));
  }
});

self.addEventListener("message", event => {
  if (event.data === "skip-waiting") self.skipWaiting();
});
