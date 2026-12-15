'use strict';
// 只缓存随应用部署的静态资源。由打包脚本在内容变化时更新版本。
const VERSION = '8fa69bc5ade8d928';
const ROOT = self.registration.scope;
const PREFIX = 'qinghe-app:' + encodeURIComponent(ROOT) + ':';
const CACHE = PREFIX + VERSION;
const url = file => new URL(file, ROOT).href;
const HOME = url('index.html');
const ASSETS = new Map([
  [HOME, 'text/html; charset=utf-8'],
  [url('manifest.webmanifest'), 'application/manifest+json; charset=utf-8'],
  ...['apple-touch-icon.png','icon-192.png','icon-512.png','icon-maskable-512.png'].map(file => [url(file), 'image/png'])
]);

async function fetchStatic([address, type]) {
  const r = await fetch(address, {
    cache: 'reload', credentials: 'same-origin', mode: 'same-origin', referrerPolicy: 'no-referrer'
  });
  // 允许静态托管把 index.html 重定向到所在目录，不保存登录页或托管平台的错误页。
  if (r.status !== 200 || (r.url !== address && !(address === HOME && r.url === ROOT))) {
    throw new Error('未能获取工作台的静态文件');
  }
  const bytes = await r.arrayBuffer();
  if (type === 'image/png') {
    if (new DataView(bytes).getUint32(0) !== 0x89504e47) throw new Error('图标格式错误');
  } else {
    const text = new TextDecoder().decode(bytes);
    if (address === HOME) {
      if (!text.includes('<meta name="application-name" content="个人工作台">') ||
          !text.includes('const workspaceSections=[')) throw new Error('工作台页面校验失败');
    } else if (JSON.parse(text).start_url !== './index.html') throw new Error('应用清单校验失败');
  }
  const headers = new Headers({'Content-Type':type});
  for (const key of ['Content-Security-Policy','Referrer-Policy','Permissions-Policy','X-Content-Type-Options','X-Frame-Options']) {
    if (r.headers.has(key)) headers.set(key, r.headers.get(key));
  }
  return [address, new Response(bytes, {headers})];
}

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const entries = await Promise.all(Array.from(ASSETS, fetchStatic));
    const cache = await caches.open(CACHE);
    for (const [key, content] of entries) await cache.put(key, content);
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith(PREFIX) && name !== CACHE) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

// 仅对无参数的页面导航和明确列出的图标、清单提供离线回退。
// 绝不向缓存写入正常浏览时的请求结果，登录、云端读写和其他地址都交给浏览器。
self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET' || req.headers.has('Authorization') || req.headers.has('Range')) return;
  const location = new URL(req.url);
  if (location.origin !== self.location.origin || location.search) return;
  location.hash = '';
  const address = location.href === ROOT ? HOME : location.href;
  if (!ASSETS.has(address)) return;
  if (address === HOME ? req.mode !== 'navigate' : !['image','manifest'].includes(req.destination)) return;
  event.respondWith((async () => {
    // 在线请求由站点判断登录状态，不能用缓存覆盖 401、403、重定向或服务端错误。
    try { return await fetch(req) }
    catch { return await caches.match(address, {cacheName:CACHE}) || Response.error() }
  })());
});

self.addEventListener('message', event => {
  if (event.data !== 'qinghe:offline' || !event.ports[0]) return;
  event.waitUntil((async () => {
    const ready = !!await caches.match(HOME, {cacheName:CACHE});
    event.ports[0].postMessage({ready, version:VERSION});
  })());
});
