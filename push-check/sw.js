'use strict';
// 仅供 push-check/ 使用。没有缓存、联网请求、推送处理器或工作台数据访问。
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('notificationclick', event => {
  if (event.notification.tag !== 'qinghe-local-check') return;
  event.notification.close();
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const page = windows.find(w => w.url.split(/[?#]/)[0] === self.registration.scope ||
      w.url.split(/[?#]/)[0] === self.registration.scope + 'index.html');
    if (page) return page.focus();
    return self.clients.openWindow(self.registration.scope);
  })());
});
