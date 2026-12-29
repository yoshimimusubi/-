// 見本の表紙 img/<見た目>.jpg を、ツール自身の描画で作りなおす。見た目を変えたら実行する。
// 使い方: node tools/make_covers.cjs （Playwright と、書体を取りにいくネットワークが必要）
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '..'), page = '<!DOCTYPE html><meta charset=utf-8><body>' + ['icons', 'engine', 'themes', 'samples'].map(n => `<script src="/js/${n}.js"></script>`).join('');
(async () => {
  const srv = http.createServer((q, r) => { if (q.url === '/') { r.setHeader('content-type', 'text/html'); return r.end(page); } try { r.setHeader('content-type', 'text/javascript'); r.end(fs.readFileSync(path.join(root, path.normalize(q.url)))); } catch { r.statusCode = 404; r.end(); } }).listen(0);
  const b = await chromium.launch(), p = await b.newPage(); await p.goto(`http://localhost:${srv.address().port}/`);
  const out = await p.evaluate(async () => { const o = []; for (const s of SAMPLES) { await prepare(s); const c = compose(s, {}), cv = document.createElement('canvas'), z = document.createElement('canvas'); c.draw(cv, 0, 1); z.width = 580; z.height = 820; const g = z.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(cv, 0, 0, 580, 820); o.push([s.theme, c.n, z.toDataURL('image/jpeg', .86)]); } return o; });
  for (const [t, n, u] of out) { fs.writeFileSync(path.join(root, 'img', t + '.jpg'), Buffer.from(u.split(',')[1], 'base64')); console.log(t, n + '枚'); }
  await b.close(); srv.close();
})();
