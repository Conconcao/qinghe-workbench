'use strict';
(function () {
  // 本页不访问工作台存储，不收集浏览器指纹，也不向应用服务器发送结果。
  const el = id => document.getElementById(id);
  const scope = new URL('./', location.href).href;
  const workerURL = new URL('sw.js', scope).href;
  let sw;
  try { sw = navigator.serviceWorker; } catch (_) { /* 隐私设置可能阻止访问 */ }
  const secure = !!window.isSecureContext;
  const topLevel = window.self === window.top;
  const state = {
    secure:secure ? '可用' : '需要 HTTPS',
    worker:'检查中', push:'检查中', permission:'检查中',
    local:'未测试', channel:'未测试', cleanup:'无需清理'
  };
  let reg, manager, key, owned, allowing = false, testing = false;
  let confirmed = '', registered = false, ready = false, displayAPI = false;
  const permissions = {granted:'已允许', denied:'已阻止', default:'待授权', unknown:'无法读取', unavailable:'缺少通知接口'};
  const errorCodes = ['AbortError','NetworkError','TimeoutError','NotAllowedError','SecurityError',
    'InvalidStateError','OperationError','NotSupportedError','InvalidAccessError','TypeError','DataError'];
  function code(err) {
    return err && errorCodes.includes(err.name) ? err.name : '未知错误';
  }
  function put(id, text, tone) {
    const node = el(id);
    node.textContent = text;
    node.dataset.state = tone || '';
  }
  function permission() {
    if (!window.Notification) return 'unavailable';
    try {
      const p = Notification.permission;
      return ['default','denied','granted'].includes(p) ? p : 'unknown';
    } catch (_) { return 'unknown'; }
  }
  function headline(title, detail, tone) {
    put('statusTitle',title,tone);
    put('statusDetail',detail);
  }
  function render() {
    const p = permission();
    state.permission = permissions[p];
    put('secure',state.secure,secure ? 'ok' : 'warn');
    put('worker',state.worker,reg ? 'ok' : ready ? 'warn' : '');
    put('permission',state.permission,p === 'granted' ? 'ok' : p === 'default' ? '' : 'warn');
    put('push',state.push,manager && key ? 'ok' : ready ? 'warn' : '');
    el('localTest').disabled = !displayAPI || allowing || testing || !(p === 'granted' ||
      (p === 'default' && typeof Notification.requestPermission === 'function'));
    el('channelTest').disabled = !key || !manager || !displayAPI || p !== 'granted' ||
      allowing || testing || !!owned || registered;
    el('cleanup').hidden = !owned || testing;
    el('seen').setAttribute('aria-pressed',String(confirmed === 'yes'));
    el('missed').setAttribute('aria-pressed',String(confirmed === 'no'));
    if (!ready) headline('正在检查当前浏览器…','请使用平时打开工作台的浏览器。');
    else if (testing) headline('正在检测推送通道','请保持此页面打开，等临时订阅清理完毕。');
    else if (owned) headline('需要核对临时订阅','请点「重试清理临时订阅」，暂时不要关闭页面。','warn');
    else if (!topLevel || !secure || !reg) headline('当前环境未通过检测','请联网后在浏览器中直接打开 HTTPS 检测地址。若仍失败，可复制下方结果。','warn');
    else if (!displayAPI || p === 'unknown' || p === 'unavailable' ||
        (p === 'default' && typeof Notification.requestPermission !== 'function'))
      headline('缺少系统通知能力','这个浏览器环境暂时无法测试系统通知。请复制下方结果。','warn');
    else if (p === 'denied') headline('通知已被阻止','可在浏览器的网站设置和手机系统的应用通知设置中检查权限，再重开本页。','warn');
    else if (!manager || !key) headline('推送接口未就绪','可单独测试本机通知。此环境暂不能完成推送注册测试。','warn');
    else if (registered && confirmed === 'yes') headline('基础检测通过','已看到本机通知，推送注册也成功了。关闭后的远程送达仍待实测。','ok');
    else if (confirmed === 'no') headline('系统通知未显示','请检查浏览器的系统通知、锁屏通知和免打扰设置。可继续测试注册。','warn');
    else if (registered) headline('推送注册成功',el('confirm').hidden ?
      '请在第 1 步发送本机通知，确认系统能否显示。' : '请在第 1 步确认是否看到系统通知。');
    else if (state.channel !== '未测试') headline('推送注册未完成','请查看第 2 步的结果。单次失败不能确定设备不支持推送。','warn');
    else if (confirmed === 'yes') headline('本机通知已确认','还需要测试浏览器能否建立推送订阅。','ok');
    else if (state.local.startsWith('调用未完成')) headline('本机通知调用未完成','请查看第 1 步的结果。','warn');
    else headline('可以开始检测','先用本机通知确认显示效果，再测试推送注册。');
    el('report').value = [
      '青禾通知检测 1.0', '安全连接　'+state.secure, '后台组件　'+state.worker, '通知权限　'+state.permission,
      '推送接口　'+state.push, '本机通知　'+state.local, '推送注册　'+state.channel,
      '临时订阅　'+state.cleanup, '关闭后远程送达　尚未测试'
    ].join('\n');
    put('copied','');
  }

  function withTimeout(operation, ms) {
    let timeout;
    return Promise.race([operation, new Promise((_,reject) => {
      timeout = setTimeout(() => reject({name:'TimeoutError'}),ms);
    })]).finally(() => clearTimeout(timeout));
  }
  async function activate() {
    if (!topLevel || !secure || !sw || typeof sw.register !== 'function' ||
        !new URL(scope).pathname.endsWith('/push-check/')) {
      state.worker = !topLevel ? '请单独打开' : !secure ? '连接不安全' : '无法使用';
      return;
    }
    // 不使用 ready，避免误用同一站点上覆盖范围更大的工作台注册。
    const registration = await sw.register('./sw.js', {scope:'./'});
    if (registration.scope !== scope) throw {name:'SecurityError'};
    const start = Date.now();
    while (!registration.active || registration.active.state !== 'activated') {
      if (Date.now() - start > 10000) throw {name:'TimeoutError'};
      await new Promise(resolve => setTimeout(resolve,100));
    }
    if (registration.active.scriptURL !== workerURL) throw {name:'SecurityError'};
    return registration;
  }
  async function temporaryKey() {
    const pair = await crypto.subtle.generateKey({name:'ECDSA', namedCurve:'P-256'},false,['sign','verify']);
    return new Uint8Array(await crypto.subtle.exportKey('raw',pair.publicKey));
  }
  async function init() {
    el('host').textContent = location.origin;
    render();
    try {
      reg = await withTimeout(activate(),12000);
      if (reg) {
        state.worker = '就绪';
        displayAPI = typeof reg.showNotification === 'function';
        const pm = reg.pushManager;
        if (pm && typeof pm.getSubscription === 'function' && typeof pm.subscribe === 'function') manager = pm;
      }
    } catch (err) {
      if (!reg) state.worker = '未就绪 · '+code(err);
      else state.push = '访问失败 · '+code(err);
    }
    if (manager) {
      try {
        key = await withTimeout(temporaryKey(),6000);
        state.push = '可测试';
      } catch (err) { state.push = '临时密钥不可用 · '+code(err); }
    } else if (state.push === '检查中') state.push = reg ? '缺少接口' : '未能检查';
    ready = true;
    render();
  }

  // 同时兼容回调式与 Promise 式权限请求。必须由用户点击触发。
  function askPermission() {
    return new Promise((resolve,reject) => {
      const result = Notification.requestPermission(resolve);
      if (result && typeof result.then === 'function') result.then(resolve,reject);
    });
  }
  el('localTest').onclick = async () => {
    if (allowing || testing || !displayAPI) return;
    allowing = true;
    confirmed = '';
    el('confirm').hidden = true;
    state.local = '等待浏览器';
    put('localResult','请查看浏览器提示。');
    render();
    try {
      const p = permission() === 'default' ? await askPermission() : permission();
      if (p !== 'granted') {
        state.local = p === 'denied' ? '未获授权' : '未选择授权';
        put('localResult','没有发送通知。可检查网站通知权限后重试。','warn');
        return;
      }
      await withTimeout(reg.showNotification('青禾 · 本机通知测试',{
        body:'如果看到了这条通知，请返回检测页点「看到了」。',
        tag:'qinghe-local-check', icon:new URL('../icon-192.png',scope).href
      }),10000);
      state.local = '浏览器已接受，待确认显示';
      put('localResult','浏览器已接受。请下拉通知栏，确认是否有「青禾 · 本机通知测试」。');
      el('confirm').hidden = false;
    } catch (err) {
      state.local = '调用未完成 · '+code(err);
      put('localResult',state.local+'。请检查系统权限或重试。','warn');
    } finally { allowing = false; render(); }
  };
  function confirmDisplay(seen) {
    confirmed = seen ? 'yes' : 'no';
    state.local = seen ? '已看到' : '未看到';
    put('localResult',seen ? '已确认本机通知可见。' : '已记录未看到通知。可检查设置后重新发送。',seen ? 'ok' : 'warn');
    render();
  }
  el('seen').onclick = () => confirmDisplay(true);
  el('missed').onclick = () => confirmDisplay(false);

  // 不展示 endpoint、密钥、完整 UA 或浏览器错误正文。跳过已有订阅。
  function sameKey(sub) {
    const raw = sub.options && sub.options.applicationServerKey;
    if (!raw) return false;
    const bytes = new Uint8Array(raw);
    return bytes.length === key.length && key.every((b,i) => bytes[i] === b);
  }
  async function cleanup() {
    if (!owned) return;
    state.cleanup = '正在核对';
    render();
    try {
      const current = await withTimeout(manager.getSubscription(),8000);
      if (current && current.endpoint === owned.endpoint && sameKey(current)) {
        await withTimeout(owned.unsubscribe(),10000);
        const left = await withTimeout(manager.getSubscription(),8000);
        if (left && left.endpoint === owned.endpoint) throw {name:'InvalidStateError'};
      } else if (current && current.endpoint === owned.endpoint) throw {name:'InvalidStateError'};
      owned = null;
      state.cleanup = '已确认清理';
      put('channelResult','推送注册成功，已确认取消本次订阅。未发送远程消息。','ok');
    } catch (err) {
      state.cleanup = '待核实 · '+code(err);
      put('channelResult','注册成功，暂未确认清理。请联网后重试清理。','warn');
    }
  }
  el('cleanup').onclick = async () => {
    if (!owned || testing) return;
    testing = true;
    try { await cleanup(); } finally { testing = false; render(); }
  };
  el('channelTest').onclick = async () => {
    if (testing || allowing || !manager || !key || registered || permission() !== 'granted') return;
    testing = true;
    state.channel = '检查已有订阅';
    put('channelResult','正在检查，请保持本页打开。');
    render();
    let slow;
    try {
      const existing = await withTimeout(manager.getSubscription(),8000);
      if (existing) {
        state.channel = '已有订阅，跳过';
        state.cleanup = '未改动已有订阅';
        put('channelResult','检测范围已有订阅，已跳过注册，保留原订阅。','warn');
        return;
      }
      state.channel = '正在尝试注册';
      // 订阅的异步结果可能很晚才返回。不要因计时结束而遗失清理机会。
      slow = setTimeout(() => {
        state.channel = '响应较慢，结果待定';
        put('channelResult','连接时间较长，请保持联网等待。可以先复制当前结果。','warn');
        render();
      },15000);
      const sub = await manager.subscribe({userVisibleOnly:true, applicationServerKey:key});
      clearTimeout(slow);
      if (!sub || !sub.endpoint || !sameKey(sub)) {
        state.channel = '返回值无法核对';
        state.cleanup = '未确认，未操作未知订阅';
        put('channelResult','无法确认订阅归属。检测没有取消未知订阅，请复制结果。','warn');
        return;
      }
      registered = true;
      owned = sub;
      state.channel = '成功';
      await cleanup();
    } catch (err) {
      state.channel = '未完成 · '+code(err);
      put('channelResult',state.channel+'。请核对通知权限或切换网络后再试。','warn');
    } finally { clearTimeout(slow); testing = false; render(); }
  };

  el('copyReport').onclick = async () => {
    const box = el('report');
    try { await navigator.clipboard.writeText(box.value); }
    catch (_) {
      box.focus();
      box.select();
      try { if (!document.execCommand('copy')) throw Error(); }
      catch (_) { put('copied','请长按上面的结果，选择全部并复制。'); return; }
    }
    put('copied','已复制，可粘贴到对话中。','ok');
  };
  document.addEventListener('visibilitychange',() => { if (!document.hidden) render(); });
  init();
})();
