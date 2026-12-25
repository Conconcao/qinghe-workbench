"""Exercise the actual app with an isolated Chrome profile and a loopback server.

Run with Python 3.10+ and Chrome/Chromium. Set CHROME_BIN to override discovery.
"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Empty, Queue
from shutil import which
from subprocess import DEVNULL, Popen, TimeoutExpired
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "index.html": "text/html; charset=utf-8",
    "sw.js": "text/javascript; charset=utf-8",
    "manifest.webmanifest": "application/manifest+json",
    **{name: "image/png" for name in (
        "icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"
    )},
}

# Only the test iframe gets this hook. The service worker fetches the original HTML.
HOOK = b"""<script>
addEventListener('error', e => parent.recordAppFailure(e.message || 'script error'));
addEventListener('unhandledrejection', e => parent.recordAppFailure(String(e.reason)));
</script>"""
HARNESS = """<!doctype html><meta charset="utf-8"><body><script>
let frame, doc, width;
const errors = [];
window.recordAppFailure = error => errors.push(error);
const all = selector => Array.from(doc.querySelectorAll(selector));
const get = selector => doc.querySelector(selector);
function check(ok, message) {
  if (!ok || errors.length) {
    throw Error(width + 'px ' + frame.contentWindow.location.hash + ' ' + (errors[0] || message));
  }
}
function click(selector) {
  const button = all(selector).find(el => !el.disabled && el.getClientRects().length);
  check(button, 'Missing control ' + selector);
  button.click();
}
async function load(reload = false) {
  await new Promise(resolve => {
    frame.onload = resolve;
    if (reload) frame.contentWindow.location.reload();
    else {
      frame.src = './qinghe-workbench/index.html?smoke';
      document.body.append(frame);
    }
  });
  doc = frame.contentDocument;
  check(frame.contentWindow.innerWidth === width, 'Unexpected viewport');
}
function layout() {
  check(get('#warning')?.hidden && get('#view')?.innerText.trim(), 'Warning or empty view');
  check(doc.documentElement.scrollWidth <= width + 1, 'Horizontal page overflow');
}
async function navigate(selector, hash) {
  const changed = new Promise(resolve => {
    frame.contentWindow.addEventListener('hashchange', resolve, {once:true});
    setTimeout(resolve, 1500);
  });
  click(selector);
  await changed;
  await new Promise(resolve => requestAnimationFrame(resolve));
  check(frame.contentWindow.location.hash === '#' + hash, 'Expected #' + hash);
  layout();
}
async function scan(size) {
  width = size;
  frame = document.createElement('iframe');
  frame.width = width;
  frame.height = 860;
  await load();
  const sections = all('[data-section]').map(el => el.dataset.section);
  const visited = new Set();
  check(new Set(sections).size === 6 && !sections.includes('study'), 'Unexpected sections');
  for (const section of sections) {
    if (width < 941) click('#header [data-act=drawer]');
    await navigate('[data-section=' + section + ']', section);
    const modules = all('#view [data-module]').map(el => el.dataset.module);
    check(!modules.includes('knowledge') && modules.includes('reading') === (section === 'growth'),
          'Incorrect reading module location');
    for (const id of modules) {
      const path = section + '/' + id;
      await navigate('#view [data-module=' + id + ']', path);
      check(!doc.body.classList.contains('hub'), 'Module did not open');
      click('#header .settings');
      click('dialog [data-od=home]');
      const modal = get('dialog[open].od-dialog');
      check(modal && modal.scrollWidth <= modal.clientWidth + 1, 'OneDrive panel failed');
      click('dialog [data-act=close]');
      await navigate(width < 941 ? '#header [data-hub]' : '#sidebar [data-hub]', section);
      visited.add(path);
    }
  }
  check(visited.size === 26, 'Unexpected module count');
  return width + 'px ' + sections.length + ' sections, ' + visited.size + ' modules';
}
function setField(selector, value) {
  const field = get(selector);
  check(field && !field.disabled, 'Missing field ' + selector);
  field.value = value;
  for (const type of ['input','change']) field.dispatchEvent(new Event(type, {bubbles:true}));
}
function personal() {
  click('#header [data-c=switch]');
  click('[data-c=use][data-value=mine]');
}
function submit(form) {
  const dialog = get('dialog[open]');
  check(dialog && dialog.scrollWidth <= dialog.clientWidth + 1, 'Editor overflow');
  click(form + ' [type=submit]');
  check(!get('dialog[open]'), 'Unable to save ' + form);
}
async function subscriptionAndSeries() {
  await navigate('#header [data-hub]', 'life');
  await navigate('[data-module=subscriptions]', 'life/subscriptions');
  personal();
  click('#header [data-c=sub-new]');
  setField('#sub-title', 'Smoke monthly');
  setField('#sub-date', '2024-01-31T16:35');
  check(get('#sub-end').value === '2024-02-29T16:35', 'Month-end calculation');
  setField('#sub-auto', '已取消');
  submit('#sub-form');
  click('#header [data-c=sub-new]');
  setField('#sub-title', 'Smoke credit');
  setField('#sub-kind', '按量计费');
  setField('#sub-balance', '12.125');
  setField('#sub-unit', 'GB');
  submit('#sub-form');
  await load(true);
  layout();
  check(get('#view').innerText.includes('12.125 GB'), 'Credit lost after reload');
  await navigate('#header [data-hub]', 'life');
  click('#header [data-act=drawer]');
  await navigate('[data-section=fun]', 'fun');
  await navigate('[data-module=series]', 'fun/series');
  personal();
  click('#header [data-c=tv-add]');
  setField('#tv-title', 'Smoke series');
  setField('#tv-kind', '动漫');
  setField('#tv-episode', '3');
  check(!get('#tv-total').value, 'Expected an optional total');
  submit('#tv-form');
  click('#header [data-act=drawer]');
  click('#sidebar [data-to=calendar]');
  for (const extra of [false, true]) {
    click('[data-c=tv-weekly]');
    if (extra) {
      setField('#tv-part', '衍生节目');
      setField('#tv-extra', 'Smoke extra');
    }
    setField('#tv-date', '2026-12-01');
    for (const box of all('.tv-week input')) {
      if (box.checked !== (extra ? box.value === '0' : ['5','6'].includes(box.value))) box.click();
    }
    submit('#tv-form');
  }
  check(all('.tv-airline').length === 12, 'Wrong December schedule');
  click('[data-c=tv-next]');
  check(all('.tv-airline').length === 15, 'Wrong January schedule');
  setField('#tv-f-part','衍生节目');
  check(all('.tv-airline').length === 5 && get('.tv-airline').innerText.includes('Smoke extra'),
        'Missing January extras');
  layout();
}
async function shortcutsAndReviews() {
  await navigate('#header [data-hub]', 'fun');
  click('[data-desk=find]');
  check(all('#desk-results [data-desk=open]').length >= 26, 'Missing quick switcher entries');
  check(get('#desk-results [data-path="growth/reading"]') && !get('#desk-results [data-path^="study/"]'),
        'Stale reading shortcut');
  setField('#desk-query', '分类统计');
  const stats = '[data-path="life/ledger/stats"]';
  click('[data-desk=pin]' + stats);
  click('dialog [data-act=close]');
  await load(true);
  await navigate('#work-tools ' + stats, 'life/ledger/stats');
  click('[data-act=ldg-period][data-mode="1"]');
  click('.ldg-trend[data-act=ldg-rows]');
  check(get('#view').innerText.includes('smoke-ledger-entry'), 'Missing drilldown');
  click('.table-row [data-act=duplicate]');
  check(get('dialog[open] #note')?.value === 'smoke-ledger-entry', 'Duplicate entry draft');
  click('dialog [data-act=close]');
  await navigate('#header [data-hub]', 'life');
  click('[data-desk=today]');
  check(!get('#desk-agenda [data-path^="life/habits"]'), 'Mixed example and personal data');
  click('[data-desk=demo]');
  click('.desk-counts [data-group=now]');
  check(get('#desk-agenda [data-path^="life/habits"]'), 'Missing sample habits');
  click('dialog [data-act=close]');
  click('[data-desk=find]');
  setField('#desk-query', '日历视图');
  await navigate('#desk-results [data-path="life/agenda/calendar"]', 'life/agenda/calendar');
  click('[data-aa=av-ics]');
  check(get('#ag-ics-range') && get('#ag-ics-notes')?.checked === false, 'Calendar export defaults');
  click('dialog [data-act=close]');
  await navigate('#header [data-hub]', 'life');
  click('[data-desk=find]');
  setField('#desk-query', '周报');
  await navigate('#desk-results [data-path="growth/weekly"]','growth/weekly');
  click('[data-c=wk-digest]');
  check(!get('#wk-src-titles').checked && !get('#wk-src-meeting').checked, 'Digest defaults');
  click('[data-c=wk-preview]');
  check(get('#wk-report')?.value.includes('事项完成'), 'Weekly digest');
  click('dialog [data-act=close]');
  layout();
}
async function growthAndMarkdown() {
  const oldURL = new Promise(resolve => frame.contentWindow.addEventListener('hashchange', resolve, {once:true}));
  frame.contentWindow.location.hash = 'study/reading/shelf';
  await oldURL;
  check(frame.contentWindow.location.hash === '#growth/reading/shelf', 'Old reading URL did not migrate');
  await navigate('#header [data-hub]', 'growth');
  await navigate('[data-module=garden]', 'growth/garden');
  if (width < 941) click('#header [data-act=drawer]');
  click('[data-c=nav][data-to=new]');
  setField('#gd-title', 'Garden test');
  setField('#gd-kind', '干货');
  setField('#gd-body', '## 标题\\n\\n==高亮== <span style="color:#357924">颜色</span> <img src=x>');
  click('[data-md=chart]');
  click('[data-md=bar]');
  const source = get('#gd-body').value;
  click('#gd-md-read');
  const rendered = prefix => get(prefix+' h2')?.innerText === '标题' &&
    get(prefix+' mark')?.innerText === '高亮' && get(prefix+' span[style]')?.innerText === '颜色' &&
    get(prefix+' figure svg') && !get(prefix+' img');
  check(rendered('#gd-preview'), 'Markdown preview failed or rendered raw HTML');
  submit('#gd-form');
  await load(true);
  click('.gd-feature [data-c=gd-view-notes]');
  check(rendered('.gd-prose'), 'Saved Markdown rendering failed');
  click('dialog [data-c=gd-edit-notes]');
  check(get('#gd-body').value === source, 'Markdown source changed after reload');
  check(get('#gd-kind').value === '干货', 'Garden note type changed after reload');
  setField('#gd-kind', '知识');
  const win = frame.contentWindow;
  const canvas = doc.createElement('canvas');
  canvas.width = 32;
  canvas.height = 18;
  canvas.getContext('2d').fillRect(2, 2, 12, 10);
  const picture = await new Promise(resolve => canvas.toBlob(resolve));
  const transfer = new win.DataTransfer();
  transfer.items.add(new win.File([picture], 'example.png', {type:'image/png'}));
  const picker = get('#gd-image-file');
  check(picker && get('[data-md=image]'), 'Missing garden image picker');
  picker.files = transfer.files;
  get('#gd-body').setSelectionRange(source.length, source.length);
  picker.dispatchEvent(new win.Event('change', {bubbles:true}));
  for (let i=0; i<100 && !get('#gd-photos img'); i++) {
    await new Promise(resolve => setTimeout(resolve, 40));
  }
  const illustrated = get('#gd-body').value;
  check(illustrated.startsWith(source) && illustrated.includes('](qhimg:') &&
        !illustrated.includes('base64,'), 'Image insertion changed the source text');
  click('#gd-md-read');
  const preview = get('#gd-preview .gd-pic img');
  await preview.decode();
  check(preview.naturalWidth === 32 && preview.src.startsWith('data:image/'), 'Invalid image preview');
  submit('#gd-form');
  await load(true);
  click('.gd-feature [data-c=gd-view-notes]');
  const image = get('.gd-prose .gd-pic img');
  await image.decode();
  check(image.src === preview.src && image.naturalWidth === 32, 'Image lost after reload');
  click('.gd-pic');
  check(get('.gd-light[open] img')?.src === image.src, 'Image enlargement failed');
  click('.gd-light button');
  click('dialog [data-c=gd-edit-notes]');
  check(get('#gd-body').value === illustrated, 'Image reference changed after reload');
  setField('#gd-body', illustrated.replace('图片 1', '图[初稿]'));
  click('#gd-form [type=submit]');
  check(get('#gd-body') && get('.form-error').textContent, 'Malformed reference discarded an attachment');
  setField('#gd-body', source);
  submit('#gd-form');
  if (width < 941) click('#header [data-act=drawer]');
  click('[data-c=nav][data-to=notes]');
  setField('#gd-f-kind', '知识');
  check(get('#gd-results').innerText.includes('Garden test'), 'Missing edited note in knowledge filter');
  setField('#gd-f-kind', '干货');
  check(get('#gd-f-kind').value === '干货' && !get('#gd-results').innerText.includes('Garden test'),
        'Garden note remained in previous type');
  layout();
}
async function run() {
  const desktop = await scan(1366);
  frame.remove();
  const mobile = await scan(390);
  click('#header [data-act=drawer]');
  await navigate('[data-section=life]', 'life');
  await navigate('[data-module=ledger]', 'life/ledger');
  click('#header [data-act=books]');
  click('[data-act=book-mine]');
  click('#header [data-act=add]');
  get('#amount').value = '12.34';
  get('#note').value = 'smoke-ledger-entry';
  click('#entryForm [value=save]');
  const persisted = () => get('#view .memo')?.textContent.includes('smoke-ledger-entry');
  check(persisted(), 'Ledger entry was not created');
  await load(true);
  layout();
  check(persisted(), 'Ledger entry lost on reload');
  const pages = all('#sidebar nav [data-page]').map(el => el.dataset.page);
  check(pages.join(',').includes('details,monthly,budget'), 'Unexpected ledger menu order');
  check(get('.day-kpis').textContent.includes('12.34'), 'Missing daily amount');
  click('#header [data-act=add]');
  get('#amount').value = '4.56';
  get('#entryDate').value = '2024-02-29';
  get('#note').value = 'leap-day-entry';
  click('#entryForm [value=save]');
  check(all('.today-bill').length === 1 && persisted(), 'Past bill in daily ledger');
  click('[data-act=day-filter][data-type=in]');
  check(!get('.today-bill') && get('.day-kpis').textContent.includes('12.34'), 'Daily filter changed totals');
  click('.day-kpis [data-page=monthly]');
  setField('#month', '2024-02');
  layout();
  const leapMonth = () => get('#month')?.value === '2024-02' &&
    get('#ledger-list')?.innerText.includes('leap-day-entry') &&
    !get('#ledger-list').innerText.includes('smoke-ledger-entry') &&
    get('#view .grid.four').textContent.includes('4.56');
  check(leapMonth() && get('#trendPlot svg'), 'Monthly ledger range or chart');
  await load(true);
  layout();
  check(leapMonth(), 'Selected month lost on reload');
  click('#view [data-page=home]');
  check(persisted() && all('.today-bill').length === 1, 'Missing return to daily ledger');
  await subscriptionAndSeries();
  await shortcutsAndReviews();
  await growthAndMarkdown();
  const worker = frame.contentWindow.navigator.serviceWorker;
  const registration = await worker.ready;
  const channel = new MessageChannel();
  const status = new Promise(resolve => { channel.port1.onmessage = e => resolve(e.data); });
  registration.active.postMessage('qinghe:offline', [channel.port2]);
  check((await status).ready, 'Offline cache unavailable');
  return desktop + ' / ' + mobile + ' / ledger reload / subscriptions / weekly series / shortcuts / today / ledger drilldown / calendar export / weekly digest / reading route / Markdown / offline cache';
}
function report(path, text) {
  return fetch(path, {method:'POST', body:text.slice(0, 1024)});
}
run().then(result => report('/pass', result), e => report('/fail', String(e)));
</script></body>""".encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        name = url.path.removeprefix("/qinghe-workbench/")
        if url.path == "/":
            body, mime = HARNESS, "text/html; charset=utf-8"
        elif name in FILES:
            body, mime = (ROOT / name).read_bytes(), FILES[name]
            if name == "index.html" and url.query == "smoke":
                if b"<head>" not in body:
                    self.server.results.put(("/fail", "Missing <head> for browser error hook"))
                body = body.replace(b"<head>", b"<head>" + HOOK, 1)
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path not in {"/pass", "/fail"}:
            self.send_error(404)
            return
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 4096:
            self.send_error(400)
            return
        body = self.rfile.read(size)
        self.send_response(204)
        self.end_headers()
        self.server.results.put((self.path, body.decode("utf-8", "replace")))


def chrome():
    if os.environ.get("CHROME_BIN"):
        return os.environ["CHROME_BIN"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        if found := which(name):
            return found
    for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if key in os.environ:
            path = Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe"
            if path.is_file():
                return str(path)
    raise SystemExit("Chrome or Chromium not found. Set CHROME_BIN to its executable.")


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, \
            TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        server.results = Queue()
        url = f"http://127.0.0.1:{server.server_port}/"
        args = [
            chrome(), "--headless=new", "--window-size=1500,960", f"--user-data-dir={profile}",
            "--disable-background-networking", "--disable-extensions", "--disable-sync",
            "--no-first-run", "--no-default-browser-check", "--disable-component-update",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=127.0.0.1", url,
        ]
        Thread(target=server.serve_forever, daemon=True).start()
        with Popen(args, stdout=DEVNULL) as browser:
            try:
                for _ in range(60):
                    try:
                        status, detail = server.results.get(timeout=1)
                        detail = " ".join(detail.splitlines())
                        if status != "/pass":
                            raise SystemExit("FAIL " + detail)
                        print("PASS " + detail)
                        return
                    except Empty:
                        if browser.poll() is not None:
                            raise SystemExit(f"Chrome exited early ({browser.returncode})")
                raise SystemExit("No result after 60 s. Check browser startup and service worker.")
            finally:
                server.shutdown()
                if browser.poll() is None:
                    browser.terminate()
                    try:
                        browser.wait(timeout=5)
                    except TimeoutExpired:
                        browser.kill()


if __name__ == "__main__":
    main()
