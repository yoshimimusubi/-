// 操作画面。D が編集中の手順書。入力はそのまま D に入り、少し待って紙面と保存に反映する。
const $ = (s, e = document) => e.querySelector(s), esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const uid = () => Array.from(crypto.getRandomValues(new Uint8Array(9)), b => 'abcdefghijkmnpqrstuvwxyz23456789'[b & 31]).join('');
const I = {
  back: 'M15 18l-6-6 6-6', undo: 'M9 14L4 9l5-5M4 9h11a5 5 0 0 1 0 10h-3', redo: 'M15 14l5-5-5-5M20 9H9a5 5 0 0 0 0 10h3', x: 'M18 6L6 18M6 6l12 12', up: 'M12 19V5M6 11l6-6 6 6', down: 'M12 5v14M6 13l6 6 6-6',
  dots: 'M5 12h.01M12 12h.01M19 12h.01', ok: 'M4 12.5l5 5L20 6.5', bang: 'M12 4v10M12 19h.01', pdf: 'M14 3H6v18h12V7zM14 3v4h4M9 13h6M9 17h4', img: 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M9 9h.01', copy: 'M9 9h11v11H9zM5 15H4V4h11v1', dl: 'M12 4v11M7 11l5 5 5-5M5 20h14', dup: 'M8 8h12v12H8zM4 16V4h12M14 11v6M11 14h6', bin: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  mic: 'M12 19v3M19 10v2a7 7 0 0 1-14 0v-2M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z', stop: 'M7 7h10v10H7z', play: 'M8 5l11 7-11 7z', pause: 'M8 5v14M16 5v14', film: 'M4 5h16v14H4zM8 5v14M16 5v14M4 9.7h4M4 14.3h4M16 9.7h4M16 14.3h4',
  aim: 'M12 3v4M12 17v4M3 12h4M17 12h4M12 12h.01', blur: 'M5 5h4v4H5zM11 5h4M11 9h4M5 11h4M5 15h4M11 11h4v4h-4zM17 5h2M17 9h2M17 13h2M5 19h4M11 19h4M17 19h2', ring: 'M12 4a8 8 0 1 0 .01 0', arrow: 'M4 20L19 5M9 5h10v10', phone: 'M8 3h8v18H8zM11 18h2',
};
const ic = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${I[n]}"/></svg>`;
let D = null, hist = [], fut = [], mark = '', cmp = null, tick = 0, tRef, tCommit, tSave, unsaved = false, dl = null;
const photos = {}; // 写真の番号 → 画像
const PH = { steps: '例：タオルを台の上に広げる' };

/* ---- 小さな道具 ---- */
let tToast; const toast = m => { const t = $('#toast'); t.textContent = m; try { t.hidePopover(); t.showPopover(); } catch { /* 上に出せない端末では、ふつうに重ねる */ } clearTimeout(tToast); tToast = setTimeout(() => { t.textContent = ''; try { t.hidePopover(); } catch { /* 出ていない */ } }, 3600); };
const dlg = $('#dlg');
function show(html, cls = '') { dlg.innerHTML = `<div class="d ${cls}"><button class="ic x" aria-label="閉じる" data-close>${ic('x')}</button>${html}</div>`; if (!dlg.open) dlg.showModal(); dlg.scrollTop = 0; dlg.onclick = e => { if (e.target === dlg || e.target.closest('[data-close]')) hide(); }; dlg.oncancel = null; }
const hide = () => { dlg.close(); dlg.innerHTML = ''; };
const ask = (title, body, yes) => new Promise(r => { show(`<h2>${esc(title)}</h2><p>${esc(body)}</p><div class="acts"><button class="line bad" id="yes">${esc(yes)}</button><button class="line" data-close>やめる</button></div>`); $('#yes').onclick = () => { r(true); hide(); }; dlg.addEventListener('close', () => r(false), { once: true }); });
const toBlob = (cv, q = .88) => new Promise((ok, ng) => cv.toBlob(b => b ? ok(b) : ng(new Error('image')), 'image/jpeg', q));
const loadImg = async blob => { const im = new Image(), u = URL.createObjectURL(blob); im.src = u; await im.decode(); return im; };
async function shrink(file) { const im = await loadImg(file), z = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight)), cv = document.createElement('canvas'); cv.width = Math.round(im.naturalWidth * z); cv.height = Math.round(im.naturalHeight * z); cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height); URL.revokeObjectURL(im.src); return toBlob(cv); }
async function addPhoto(blob) { const id = await Store.putPhoto(blob); photos[id] = await loadImg(blob); return id; }
const photoIds = d => [d.cover, ...d.steps.map(s => s.photo)].filter(Boolean).map(p => p.id);
async function needPhotos(d) { await Promise.all(photoIds(d).filter(id => !(id in photos)).map(async id => { try { const b = await Store.getPhoto(id); photos[id] = b ? await loadImg(b) : null; } catch { photos[id] = null; } })); }
async function saveFile(name, data) {
  if (dl) { try { await dl.save({ filename: name, data }); toast('保存しました'); Stage.cheer(); } catch (e) { if (e.code !== 'declined') toast(e.code === 'host_unavailable' ? 'このアプリでは保存できません。ブラウザか PC で開いてください。' : e.code === 'rate_limited' ? '少し待ってから、もう一度押してください。' : '保存できませんでした。もう一度押してください。'); } return; }
  if (self.claude) return toast('この画面では保存できません。claude.ai にサインインして開いてください。');
  const a = document.createElement('a'); a.href = URL.createObjectURL(data instanceof Blob ? data : new Blob([data])); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); toast('保存しました'); Stage.cheer();
}
const fname = () => (D.title || '手順書').replace(/[\\/:*?"<>|\s]+/g, '_').slice(0, 60);

/* ---- 手順書の形 ---- */
const newStep = (o = {}) => ({ id: uid(), title: '', body: '', check: '', warn: '', icon: '', photo: null, ...o });
const newDoc = (o = {}) => ({ v: 1, id: uid(), title: '', lead: '', who: '', time: '', place: '', org: '', date: '', items: [], rule: '', done: '', help: '', icon: '', cover: null, questions: [], labels: null, film: false, filmText: null, guide: null, theme: 'yasa', pal: 0, lay: 'cards', size: 'a4', one: true, memo: true, ...o, steps: (o.steps || [{}]).map(s => newStep(s)) });
function parse(body) { const d = newDoc(JSON.parse(body)); if (!THEMES[d.theme]) d.theme = 'yasa'; if (!SIZES[d.size]) d.size = 'a4'; return d; }
const today = () => { const t = new Date(); return `${t.getFullYear()}年${t.getMonth() + 1}月`; };

/* ---- 棚 ---- */
const paper = (src, title, sub, attr) => `<li><button ${attr}><span class="sheet">${src ? `<img src="${esc(src)}" alt="" loading="lazy">` : ''}</span><b>${esc(title)}</b><small>${esc(sub)}</small></button></li>`;
const sampleRow = () => `<div class="wrap sample-h"><h2>見本から始める</h2></div><ul class="papers row">${SAMPLES.map((s, i) => paper(`img/${s.theme}.jpg`, s.title, `見た目：${THEMES[s.theme].name}`, `data-sample="${i}"`)).join('')}</ul>`;
let samplesAt = '';
function shelf(rows, mode) {
  const has = rows.length > 0, at = has ? 'b' : 'a';
  if (at !== samplesAt) { samplesAt = at; $('#samples-a').innerHTML = has ? '' : sampleRow(); $('#samples-b').innerHTML = has ? sampleRow() : ''; }
  const msg = { slow: '棚を読みこんでいます。通信に時間がかかっています。', error: '棚を読みこめませんでした。ページを開きなおしてください。', none: 'このブラウザでは保存できません。プライベートモードを切って開いてください。' }[mode] || '';
  $('#mine').hidden = !has && !msg; $('#shelfmsg').hidden = !msg; $('#shelfmsg').textContent = msg;
  $('#shelf').innerHTML = rows.map(r => paper(/^data:image\/jpeg;base64,/.test(r.thumb) ? r.thumb : '', r.title || '名前のない手順書', new Date(r.updated).toLocaleDateString('ja-JP', { month: 'long', day: 'numeric' }), `data-open="${esc(r.id)}"`)).join('');
  $('#where').textContent = mode === 'local' ? '作った手順書は、このブラウザの中だけに保存されます。別の端末へ移すときは、控えのファイルを使ってください。' : mode === 'cloud' ? '作った手順書は自動で保存され、スマホでも PC でも同じ棚が開きます。このページを人と共有すると、棚の手順書も相手に見えます。' : '';
}
$('#home').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.sample) { const { ...s } = structuredClone(SAMPLES[b.dataset.sample]); openDoc(newDoc(s), 'text', true); }
  else if (b.dataset.open) { const r = Store.rows.find(r => r.id === b.dataset.open); if (r) try { openDoc(parse(r.body), innerWidth < 900 ? 'done' : 'text'); } catch { toast('この手順書を開けませんでした。'); } }
});

/* ---- 新しく作る ---- */
let memo = '', picked = [];
const newPhotos = () => picked.map((p, i) => `<div><img src="${p.u}" alt="写真${i + 1}"><span>${i + 1}</span></div>`).join('');
function startNew() {
  const ph = Store.canPhoto;
  show(`<h2>何の手順書を作りますか</h2>
<p>走り書きでも、話した言葉のままでも大丈夫です。作業の順に並んでいれば、手順に分けます。</p>
<label for="memo" class="lab" hidden>メモ</label>
<textarea class="memo" id="memo" placeholder="例：
タオルのたたみ方
まず手を洗う。乾いたタオルを台に広げて、三つ折りにする。はしをそろえるのがこつ。
10枚ずつ重ねて、棚の2段目へ。湿っているのは別のかご。">${esc(memo)}</textarea>
<button type="button" class="line talk" id="talk"${Voice.can ? '' : ' hidden'}>${ic('mic')}話して入れる</button><div id="v-slot"></div>
${ph ? `<div class="ph" id="picked">${newPhotos()}<button class="add" id="addph">写真を<br>足す</button></div><input type="file" id="files" accept="image/*" multiple hidden>
<p class="sm">作業の順に選んでください。人の顔や名札が写っていない写真が安心です（あとで、ぼかすこともできます）。</p>` : ''}
<div class="acts">${AI.on ? `<button class="go" id="ai">AIで手順にまとめる</button><p class="sm">メモ${AI.images && ph ? 'と写真' : ''}を Claude に渡して、下書きを作ります。</p>` : ''}
<button class="${AI.on ? 'line' : 'go'}" id="split">${AI.on ? 'AIを使わず、1行を1つの手順にする' : 'メモの1行を、1つの手順にする'}</button><button class="line" id="blank">何も入れずに始める</button></div>`);
  $('#memo').oninput = e => memo = e.target.value; $('#talk').onclick = () => Voice.start($('#memo'), true);
  if (ph) { $('#addph').onclick = () => $('#files').click(); $('#files').onchange = async e => { const fs = [...e.target.files].slice(0, 12 - picked.length); for (const f of fs) try { const b = await shrink(f); picked.push({ b, u: URL.createObjectURL(b) }); } catch { toast('読めない写真がありました。'); } if ($('#addph')) { $('#addph').insertAdjacentHTML('beforebegin', ''); [...$('#picked').querySelectorAll('div')].forEach(n => n.remove()); $('#addph').insertAdjacentHTML('beforebegin', newPhotos()); } }; }
  const need = () => { if (memo.trim() || picked.length) return true; toast('メモを書くか、写真を足してください。'); $('#memo').focus(); };
  if ($('#ai')) $('#ai').onclick = async () => { await Voice.stop(); if (need()) draft(); };
  $('#split').onclick = async () => { await Voice.stop(); if (!need()) return; const d = splitMemo(memo), n = Math.max(d.steps.length, picked.length, 1), b = $('#split'); let ids = []; if (picked.length) { b.disabled = true; b.textContent = '写真を保存しています'; ids = await store(picked); if (!b.isConnected) return Store.dropPhotos(ids.filter(Boolean)); } hide(); openDoc(newDoc({ ...d, date: today(), steps: Array.from({ length: n }, (_, i) => ({ ...(d.steps[i] || {}), icon: guessIcon((d.steps[i] || {}).title + ((d.steps[i] || {}).body || '')), photo: ids[i] ? { id: ids[i] } : null })) }), 'text', true); done(); };
  $('#blank').onclick = () => { hide(); openDoc(newDoc({ date: today(), steps: [{}, {}, {}] }), 'text'); };
}
const done = () => { memo = ''; picked = []; };
async function store(ps) { const out = []; for (const p of ps) try { out.push(await addPhoto(p.b)); } catch { out.push(null); toast('保存できない写真がありました。'); } return out; }
function waiting(title, stop) { Voice.cancel(); show(`<div class="wait"><canvas class="ani" aria-hidden="true"></canvas><h2 style="padding:0">${esc(title)}</h2><p id="prog" role="status">1分ほどかかることがあります。このままお待ちください。</p><button class="line" id="stop">やめる</button></div>`); $('.x', dlg).remove(); Stage.desk($('.ani', dlg)); $('#stop').onclick = stop; dlg.onclick = null; dlg.oncancel = e => { e.preventDefault(); stop(); }; }
const progress = ({ text }) => { const n = (text.match(/"body"\s*:/g) || []).length; if (n && $('#prog')) $('#prog').textContent = `手順を書いています（${n}つめ）`; };
async function draft() {
  const c = new AbortController(), use = AI.images ? picked.slice(0, AI.images) : []; waiting('手順にまとめています', () => c.abort());
  try {
    const j = await AI.draft(memo, use.map(p => p.b), { signal: c.signal, onText: progress });
    if ($('#prog')) $('#prog').textContent = '写真を保存しています。';
    const ids = await store(picked), used = new Set();
    const steps = j.steps.map(s => { const id = ids[s.photo - 1]; const take = id && !used.has(id); if (take) used.add(id); return { ...s, photo: take ? { id } : null, icon: s.icon || guessIcon(s.title + s.body) }; });
    const spare = ids.filter(id => id && !used.has(id));
    const { look, labels, ...rest } = j; hide(); Stage.cheer();
    openDoc(newDoc({ ...rest, theme: look || 'yasa', cover: spare[0] ? { id: spare[0] } : null, date: today(), steps }), innerWidth < 900 ? 'look' : 'text', true);
    if (spare.length > 1) toast(`使わなかった写真が${spare.length - 1}枚あります。手順ごとに足せます。`);
    done();
  } catch (e) { startNew(); const m = AI.why(e); if (m) toast(m); }
}

/* ---- 作業台 ---- */
function openDoc(d, tab, isNew) {
  D = d; hist = []; fut = []; mark = JSON.stringify(D); unsaved = false; $('#home').hidden = true; $('#work').hidden = false; $('#state').textContent = ''; document.body.dataset.view = 'work';
  setTab(tab); drawForm(); drawLook(); refresh(0); buttons(); if (isNew) save();
}
async function closeDoc() { await Voice.stop(); commit(); clearTimeout(tSave); if (unsaved) save(true); D = null; cmp = null; tick++; $('#pages').innerHTML = ''; $('#work').hidden = true; $('#home').hidden = false; document.body.dataset.view = 'home'; scrollTo(0, 0); }
function setTab(t) { $('#work').dataset.tab = t; for (const b of document.querySelectorAll('.tabs button')) b.dataset.tab === t ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'); if (t !== 'text') $('#view').scrollTo(0, 0); }
$('.tabs').onclick = e => { const b = e.target.closest('button'); if (b) { setTab(b.dataset.tab); $('#side').scrollTop = 0; } };
const buttons = () => { $('#undo').disabled = !hist.length; $('#redo').disabled = !fut.length; $('#barname').textContent = D.title || '名前のない手順書'; };
function commit() { clearTimeout(tCommit); if (!D) return; const n = JSON.stringify(D); if (n !== mark) { hist.push(mark); if (hist.length > 80) hist.shift(); fut = []; mark = n; buttons(); } }
function changed(now) { unsaved = true; $('#state').textContent = '保存しています'; clearTimeout(tCommit); if (now) commit(); else tCommit = setTimeout(commit, 700); buttons(); refresh(now ? 30 : 350); clearTimeout(tSave); tSave = setTimeout(save, 1300); }
function travel(from, to) { commit(); if (!from.length) return; to.push(mark); mark = from.pop(); D = JSON.parse(mark); drawForm(); drawLook(); buttons(); unsaved = true; refresh(30); clearTimeout(tSave); tSave = setTimeout(save, 1300); }
$('#undo').innerHTML = ic('undo'); $('#redo').innerHTML = ic('redo'); $('#back').innerHTML = ic('back');
$('#undo').onclick = () => { commit(); travel(hist, fut); }; $('#redo').onclick = () => travel(fut, hist); $('#back').onclick = closeDoc; $('#new').onclick = startNew;
addEventListener('keydown', e => { if (D && !dlg.open && $('#movie').hidden && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? $('#redo').click() : $('#undo').click(); } });

async function save(leaving) {
  const d = D, body = JSON.stringify(d); let thumb = (Store.rows.find(r => r.id === d.id) || {}).thumb || '';
  unsaved = false;
  try {
    if (leaving !== true) { await prepare(d); await needPhotos(d); }
    const c = compose({ ...d, size: 'a4' }, photos), cv = document.createElement('canvas'); c.draw(cv, 0, 260 / c.W); thumb = cv.toDataURL('image/jpeg', .8);
  } catch { /* 表紙の小さな絵は、なくても保存できる */ }
  try { await Store.save({ id: d.id, title: d.title, updated: Date.now(), thumb, body }); if (D && D.id === d.id && !unsaved) $('#state').textContent = '保存しました'; }
  catch (e) { unsaved = true; if (D && D.id === d.id) $('#state').textContent = '保存できませんでした。通信を確かめてください'; else toast('最後の変更を保存できませんでした。'); }
}
addEventListener('visibilitychange', () => { if (document.hidden && D && unsaved) { clearTimeout(tSave); save(true); } });

/* 紙面 */
function refresh(ms) { clearTimeout(tRef); tRef = setTimeout(paint, ms); }
async function paint() {
  const n = ++tick; if (!D) return; if (!cmp) $('#note').textContent = '紙面を組んでいます';
  await Promise.all([prepare(D), needPhotos(D)]); if (n !== tick || !D) return;
  cmp = compose(D, photos); const box = $('#pages'), ph = D.size === 'phone'; box.className = ph ? 'phone' : '';
  while (box.children.length > cmp.n) box.lastChild.remove();
  while (box.children.length < cmp.n) { const i = box.children.length, f = document.createElement('figure'); f.innerHTML = `<canvas role="img"></canvas><figcaption><span></span><button class="text" data-page="${i}">画像で保存</button></figcaption>`; box.append(f); }
  const face = [D.id, D.theme, D.pal, D.lay, D.size, D.film].join(); if (box.dataset.face !== face) { box.dataset.face = face; box.classList.remove('swap'); void box.offsetWidth; box.classList.add('swap'); } // 見た目を変えたら、紙が置きなおされる
  [...box.children].forEach((f, i) => { const cv = $('canvas', f); cmp.draw(cv, i, cmp.n > 8 ? .6 : ph ? .75 : .95); cv.setAttribute('aria-label', `手順書の${i + 1}枚目`); $('span', f).textContent = `${i + 1} / ${cmp.n}枚`; });
  $('#note').textContent = D.one && !ph && (cmp.film || cmp.n) > 1 ? `文字が小さくなりすぎるので、手順を${cmp.film || cmp.n}枚に分けました` : '';
}
$('#pages').onclick = async e => { const b = e.target.closest('[data-page]'); if (b) pageImage(+b.dataset.page); };
async function pageImage(i) { const cv = document.createElement('canvas'); cmp.draw(cv, i, D.size === 'phone' ? 1 : 1.5); await saveFile(`${fname()}_${i + 1}.jpg`, await toBlob(cv, .93)); }

/* 内容 */
const inp = (k, label, ph, big) => `<div class="f"><label for="f-${k}">${label}</label><input type="text" id="f-${k}" data-k="${k}" value="${esc(D[k])}" placeholder="${esc(ph)}"${big ? ' class="big"' : ''}></div>`;
const area = (k, label, ph) => `<div class="f"><label for="f-${k}">${label}</label><textarea id="f-${k}" data-k="${k}" rows="2" placeholder="${esc(ph)}">${esc(D[k])}</textarea></div>`;
const thumb = (p, icon, word) => p ? (photos[p.id] ? `<img src="${photos[p.id].src}" alt=""><i>写真</i>` : '<i>写真</i>') : icon ? `<img class="e" src="data:image/webp;base64,${ICONS[icon].i}" alt=""><i>絵</i>` : word;
function drawForm() {
  const L = D.steps.length;
  $('#text').innerHTML = `${D.questions.length ? `<div class="ask"><b>メモに書いていなかった点です。分かるものは足してください。</b><ul>${D.questions.map((q, i) => `<li><span>${esc(q)}</span><button type="button" class="ic" data-act="q" data-i="${i}" aria-label="この質問を消す">${ic('x')}</button></li>`).join('')}</ul></div>` : ''}
${inp('title', '題', '例：タオルのたたみ方', true)}${area('lead', 'ひとこと説明', '例：次の人が、片手でさっと取れる形にそろえます。')}
<div class="two">${inp('who', '見る人', '例：初めての人')}${inp('time', 'かかる時間', '例：15分')}${inp('place', '場所', '例：1階の洗濯室')}${inp('org', '会社・お店の名前', '例：ひだまりの家')}</div>
<div class="f"><span class="lab">表紙の写真・絵</span><button type="button" class="th" data-act="cover" aria-label="表紙の写真や絵を選ぶ">${thumb(D.cover, coverIcon(D), '選ぶ')}</button></div>
<div class="f"><label for="f-items">使う物（「、」で区切る）</label><textarea id="f-items" data-k="items" rows="1" placeholder="例：乾いたタオル、かご">${esc(D.items.join('、'))}</textarea></div>
${area('rule', 'はじめに知っておくこと', '例：分からないときは、その場で聞いてください。')}
<h2>手順</h2>
${D.steps.map((s, i) => `<div class="step" data-s="${i}"><div class="no"><span>${i + 1}</span><button type="button" class="ic" data-act="up" aria-label="手順${i + 1}を上へ"${i ? '' : ' disabled'}>${ic('up')}</button><button type="button" class="ic" data-act="down" aria-label="手順${i + 1}を下へ"${i < L - 1 ? '' : ' disabled'}>${ic('down')}</button><button type="button" class="ic" data-act="dup" aria-label="手順${i + 1}を複製">${ic('dup')}</button><button type="button" class="ic" data-act="del" aria-label="手順${i + 1}を消す">${ic('bin')}</button></div>
<div class="h"><button type="button" class="th" data-act="pic" aria-label="手順${i + 1}の写真や絵を選ぶ">${thumb(s.photo, s.icon, '写真か絵')}</button><div><input type="text" id="t-${s.id}" data-f="title" value="${esc(s.title)}" placeholder="${PH.steps}" aria-label="手順${i + 1}の見出し" class="b"><textarea id="b-${s.id}" data-f="body" rows="2" placeholder="やり方と場所" aria-label="手順${i + 1}の説明" style="margin-top:8px">${esc(s.body)}</textarea></div></div>
<div class="mk">${ic('ok')}<input type="text" id="c-${s.id}" data-f="check" value="${esc(s.check)}" placeholder="こうなっていれば大丈夫" aria-label="手順${i + 1}の、できた目印"></div>
<div class="mk w">${ic('bang')}<input type="text" id="w-${s.id}" data-f="warn" value="${esc(s.warn)}" placeholder="気をつけること" aria-label="手順${i + 1}の注意"></div></div>`).join('')}
<button type="button" class="add" data-act="add">手順を足す</button>
<h2>おわりに</h2>${area('done', '終わったら', '例：棚に戻して、近くの人に伝えます。')}${area('help', '困ったとき', '例：となりの職員室へ。')}${inp('date', '作った日', '例：2027年1月')}
${AI.on ? `<h2>文章をAIで直す</h2><div class="chips"><button type="button" class="line" data-ai="easy">もっとやさしく</button><button type="button" class="line" data-ai="short">短く</button><button type="button" class="line" data-ai="polite">ていねいに</button><button type="button" class="line" data-ai="lang">ほかの言葉に訳す</button></div>` : ''}`;
  $('#text').querySelectorAll('textarea').forEach(grow);
}
const grow = t => { t.style.height = 'auto'; if (t.scrollHeight) t.style.height = t.scrollHeight + 3 + 'px'; };
$('#text').onsubmit = e => e.preventDefault();
$('#text').addEventListener('input', e => {
  const t = e.target, k = t.dataset.k, f = t.dataset.f; if (t.tagName === 'TEXTAREA') grow(t);
  if (k === 'items') D.items = t.value.split(/[、,，\n]/).map(s => s.trim()).filter(Boolean); else if (k) D[k] = t.value; else if (f) D.steps[t.closest('.step').dataset.s][f] = t.value; else return;
  changed();
});
$('#text').addEventListener('change', e => { // 絵がまだない手順は、見出しに合う絵を入れておく
  if (e.target.dataset.f !== 'title') return; const s = D.steps[e.target.closest('.step').dataset.s];
  if (!s.icon && !s.photo && s.noart !== true) { const g = guessIcon(s.title + s.body); if (g) { s.icon = g; $('[data-act=pic]', e.target.closest('.step')).innerHTML = thumb(null, g); changed(true); } }
});
$('#text').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; if (b.dataset.ai) return rewrite(b.dataset.ai);
  const a = b.dataset.act, S = D.steps, i = b.closest('.step') ? +b.closest('.step').dataset.s : -1; let to = i; commit();
  if (a === 'pic') return choose(S[i], 'photo', `手順${i + 1}の写真・絵`); if (a === 'cover') return choose(D, 'cover', '表紙の写真・絵');
  if (a === 'q') D.questions.splice(b.dataset.i, 1);
  else if (a === 'add') { S.push(newStep()); to = S.length - 1; } else if (a === 'del') { S.splice(i, 1); if (!S.length) S.push(newStep()); toast('手順を消しました。上の矢印で元に戻せます。'); to = -1; }
  else if (a === 'dup') { S.splice(i + 1, 0, { ...structuredClone(S[i]), id: uid() }); to = i + 1; } else if (a === 'up') { S.splice(i - 1, 0, S.splice(i, 1)[0]); to = i - 1; } else if (a === 'down') { S.splice(i + 1, 0, S.splice(i, 1)[0]); to = i + 1; } else return;
  drawForm(); changed(true);
  if (to >= 0 && a !== 'q') { const c = document.querySelectorAll('.step')[to]; c.scrollIntoView({ block: 'center' }); (a === 'add' ? $('[data-f=title]', c) : $(`[data-act=${a}]:not(:disabled)`, c) || $('[data-f=title]', c)).focus({ preventScroll: true }); }
});

/* AIで直す */
const LANGS = [['英語', 'English', 'en'], ['ベトナム語', 'Tiếng Việt', 'vi'], ['インドネシア語', 'Bahasa Indonesia', 'id'], ['中国語（簡体字）', '简体中文', 'zh']];
function rewrite(k) {
  if (k === 'lang') { show(`<h2>どの言葉に訳しますか</h2><p>今の手順書は残したまま、訳した手順書を棚に足します。</p><div class="acts">${LANGS.map(([j, n], i) => `<button class="line" data-lang="${i}">${j}　<span lang="mul">${n}</span></button>`).join('')}</div><p class="sm">現場で使う前に、その言葉が分かる人に見てもらってください。</p>`); dlg.querySelectorAll('[data-lang]').forEach(b => b.onclick = () => run({ lang: LANGS[b.dataset.lang][0], code: LANGS[b.dataset.lang][2], ask: `${LANGS[b.dataset.lang][0]}に訳す。labels の値も訳す。初めてその作業をする人に伝わる、短い言い方にする。film の caps は、町のアニメに出る続きもののせりふ。慣用句やしゃれは直訳せず、その国の人に同じ気持ちが伝わる短い言葉にする。badge の「有償ボランティア」は、謝礼のあるボランティア活動のこと。` })); return; }
  run({ ask: { easy: '日本語を学んでいる人や、初めての人にも分かる「やさしい日本語」にする。むずかしい漢字の言葉や業界の言葉を言いかえ、1文を短くする。', short: '意味を変えずに短くする。body は40字くらいまで。くり返しを消す。', polite: 'お客さまに渡せる、ていねいで落ちついた文にする。まわりくどくしない。' }[k] });
}
async function run(how) {
  commit(); const c = new AbortController(), src = D; waiting(how.lang ? `${how.lang}に訳しています` : '文章を直しています', () => c.abort());
  try {
    const j = await AI.rewrite(src, how, { signal: c.signal, onText: progress }); hide(); if (D !== src) return;
    const o = { ...structuredClone(D), title: j.title || D.title, lead: j.lead, who: j.who, time: j.time, place: j.place, items: j.items, rule: j.rule, done: j.done, help: j.help, steps: D.steps.map((s, i) => ({ ...s, title: j.steps[i].title, body: j.steps[i].body, check: j.steps[i].check, warn: j.steps[i].warn })) };
    if (how.lang) { o.filmText = j.film; if (unsaved) { clearTimeout(tSave); await save(); } o.id = uid(); o.labels = j.labels; o.lang = how.code; o.icon = coverIcon(D); o.itemIcons = D.items.map((n, i) => itemIcon(D, n, i)); o.questions = []; openDoc(o, 'text', true); toast(`${how.lang}の手順書を、棚に足しました。`); }
    else { D = o; drawForm(); changed(true); toast('直しました。上の矢印で元に戻せます。'); }
  } catch (e) { hide(); const m = AI.why(e); if (m) toast(m); }
}

/* 見た目 */
const swatch = (t, p) => ({ yasa: [p.main, p.accent, p.bg, p.main2], zasshi: [p.field, p.accent, p.soft, p.ink], kukkiri: [p.main, p.dark, p.soft, p.main], note: [p.mk, p.accent, p.tape, p.soft], retro: [p.main, p.a, p.bg, p.b], kokuban: [p.bg, p.accent, p.b, p.wood] }[t]);
function drawLook() {
  const t = THEMES[D.theme], on = (a, b) => `aria-pressed="${a === b}"`, box = (...r) => `<svg viewBox="0 0 48 48" aria-hidden="true"><path d="${r.map(([x, y, w, h]) => `M${x} ${y}h${w}v${h}h${-w}z`).join('')}"/></svg>`;
  $('#look').innerHTML = `<h2>雰囲気</h2><div class="looks">${Object.entries(THEMES).map(([k, v]) => `<button data-l="theme" data-v="${k}" ${on(D.theme, k)}><span class="p"><img src="img/${k}.jpg" alt="" width="520" height="736"></span><b>${v.name}</b></button>`).join('')}</div><p id="looknote">${esc(t.note)}</p>
<h2>色</h2><div class="pal">${t.pal.map((p, i) => `<button data-l="pal" data-v="${i}" ${on(D.pal, i)}><span>${swatch(D.theme, p).map(c => `<i style="background:${c}"></i>`).join('')}</span>${p.name}</button>`).join('')}</div>
<h2>使い道</h2><div class="opt b"><button data-l="size" data-v="a4" ${on(D.size, 'a4')}>印刷する<br>（A4）</button><button data-l="size" data-v="phone" ${on(D.size, 'phone')}>スマホに送る<br>（縦長の画像）</button></div>
<h2>並べ方</h2><div class="opt"><button data-l="lay" data-v="cards" ${on(D.lay, 'cards')}>${D.size === 'phone' ? box([8, 6, 32, 14], [8, 26, 32, 14]) : box([4, 6, 18, 12], [26, 6, 18, 12], [4, 28, 18, 12], [26, 28, 18, 12])}カード</button><button data-l="lay" data-v="side" ${on(D.lay, 'side')}>${box([4, 5, 14, 10], [22, 6, 22, 3], [22, 11, 16, 3], [4, 19, 14, 10], [22, 20, 22, 3], [22, 25, 16, 3], [4, 33, 14, 10], [22, 34, 22, 3], [22, 39, 16, 3])}写真は横</button><button data-l="lay" data-v="big" ${on(D.lay, 'big')}>${box([4, 5, 40, 28], [4, 37, 28, 4])}写真を大きく</button></div>
${D.size === 'a4' ? `<h2>紙</h2><label class="sw"><input type="checkbox" id="l-one" data-c="one" ${D.one ? 'checked' : ''}>できるだけ1枚にまとめる</label><label class="sw"><input type="checkbox" id="l-memo" data-c="memo" ${D.memo ? 'checked' : ''}>あいた所をメモ欄にする</label>` : ''}
<h2>付けるページ</h2><label class="sw"><input type="checkbox" id="l-film" data-c="film" ${D.film ? 'checked' : ''}>「助け合い」のページを最後に付ける</label><p class="sm">有償ボランティアが町をどう支えているかを、アニメの5場面で伝えます。</p><button class="text" id="l-movie">アニメの言葉や色を変える</button>`;
}
$('#look').onclick = e => { if (e.target.id === 'l-movie') return openMovie(); const b = e.target.closest('[data-l]'); if (!b) return; const { l, v } = b.dataset, s = $('#look').scrollTop, s2 = $('#side').scrollTop; commit(); D[l] = l === 'pal' ? +v : v; if (l === 'theme') D.pal = 0; drawLook(); $('#look').scrollTop = s; $('#side').scrollTop = s2; $(`[data-l="${l}"][data-v="${v}"]`).focus({ preventScroll: true }); changed(true); };
$('#look').onchange = e => { const c = e.target.dataset.c; if (c) { commit(); D[c] = e.target.checked; changed(true); } };

/* 写真・絵 */
function choose(o, key, title) {
  const p = o[key], has = p && photos[p.id], can = Store.canPhoto, cur = key === 'cover' ? D.icon : o.icon;
  show(`<h2>${esc(title)}</h2><div class="acts">${can ? `<button class="go" id="up">${p ? '写真を選びなおす' : '写真を選ぶ・撮る'}</button><input type="file" id="one" accept="image/*" hidden>` : ''}${has ? '<button class="line" id="edit">ぼかす・印をつける・位置を決める</button>' : ''}${p ? '<button class="line bad" id="off">写真を外す</button>' : ''}</div>
<div class="f" style="margin:24px 0 0"><label for="q">絵を選ぶ</label><input type="text" id="q" placeholder="例：電話、そうじ、パソコン"></div><div class="icons" id="icons"></div>`);
  const list = () => { const w = $('#q').value.trim(); $('#icons').innerHTML = `${w ? '' : `<button data-i="" aria-pressed="${!cur && !p}"><span style="display:grid;place-items:center;height:56px;color:var(--sub)">${ic('x')}</span>絵なし</button>`}${Object.entries(ICONS).filter(([, v]) => !w || (v.n + ' ' + v.w).includes(w)).map(([k, v]) => `<button data-i="${k}" aria-pressed="${k === cur && !p}"><img src="data:image/webp;base64,${v.i}" alt="">${v.n}</button>`).join('') || '<p class="sm">合う絵がありません。別の言葉で探してください。</p>'}`; };
  list(); $('#q').oninput = list; const end = () => { hide(); drawForm(); changed(true); };
  $('#icons').onclick = e => { const b = e.target.closest('[data-i]'); if (!b) return; commit(); o[key] = null; if (key === 'cover') D.icon = b.dataset.i; else { o.icon = b.dataset.i; o.noart = !b.dataset.i; } end(); };
  if (can) { $('#up').onclick = () => $('#one').click(); $('#one').onchange = async e => { const f = e.target.files[0]; if (!f) return; $('#up').disabled = true; $('#up').textContent = '読みこんでいます'; try { const id = await addPhoto(await shrink(f)); commit(); o[key] = { id }; drawForm(); changed(true); touch(o, key); } catch (x) { if ($('#up')) { $('#up').disabled = false; $('#up').textContent = '写真を選ぶ・撮る'; } toast(x && x.code === 'quota_or_state' ? '写真の置き場所がいっぱいです。いらない手順書を捨ててください。' : 'この写真は読めませんでした。別の写真で試してください。'); } }; }
  if (has) $('#edit').onclick = () => touch(o, key); if (p) $('#off').onclick = () => { commit(); o[key] = null; end(); };
}
function touch(o, key) { // 写真に手を入れる。ぼかしと印は写真そのものに焼きこみ、元の写真は残さない
  const p = o[key], im = photos[p.id], W = im.naturalWidth, H = im.naturalHeight; let mode = 'blur', acts = [], cur = null, aimed = p.fx != null, fx = p.fx ?? .5, fy = p.fy ?? .5;
  const tip = { blur: '隠したい所を、指でなぞって囲みます。', ring: '見てほしい所を、指でなぞって囲みます。', arrow: '指したい所へ向かって、指を動かします。', aim: 'いちばん見せたい所を押します。紙面ではここが真ん中になります。' };
  show(`<h2>写真に手を入れる</h2><canvas id="ped" aria-label="写真"></canvas><p class="sm" id="tip" role="status"></p><div class="tools">${[['blur', 'ぼかす'], ['ring', '丸'], ['arrow', '矢印'], ['aim', '位置']].map(([k, n]) => `<button data-m="${k}">${ic(k)}${n}</button>`).join('')}</div><div class="acts"><button class="go" id="fin">これでよい</button><button class="line" id="un" disabled>1つ戻す</button></div><p class="sm">「これでよい」を押すと、ぼかしと印は写真に焼きこまれ、ぼかす前の写真は残りません。</p>`);
  const cv = $('#ped'), c = cv.getContext('2d', { willReadFrequently: true }); cv.width = W; cv.height = H;
  const one = (a, last) => { const x = Math.min(a.x1, a.x2), y = Math.min(a.y1, a.y2), w = Math.abs(a.x2 - a.x1), h = Math.abs(a.y2 - a.y1), t = Math.max(W, H) / 130;
    if (a.m === 'blur') { if (w < 4 || h < 4) return; const n = 5, s = document.createElement('canvas'); s.width = Math.max(2, Math.round(w > h ? n * w / h : n)); s.height = Math.max(2, Math.round(h > w ? n * h / w : n)); s.width = Math.min(s.width, 24); s.height = Math.min(s.height, 24); const q = s.getContext('2d'); q.imageSmoothingQuality = 'high'; q.drawImage(cv, x, y, w, h, 0, 0, s.width, s.height); c.imageSmoothingEnabled = false; c.drawImage(s, 0, 0, s.width, s.height, x, y, w, h); c.imageSmoothingEnabled = true; if (last) { c.strokeStyle = '#fff'; c.lineWidth = t * .5; c.strokeRect(x, y, w, h); } return; }
    for (const [col, lw] of [['#fff', t * 2], ['#e0281a', t * 1.15]]) { c.strokeStyle = c.fillStyle = col; c.lineWidth = lw; c.lineCap = c.lineJoin = 'round'; c.beginPath(); if (a.m === 'ring') c.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, 7); else { const g = Math.atan2(a.y2 - a.y1, a.x2 - a.x1), r = t * 5; c.moveTo(a.x1, a.y1); c.lineTo(a.x2, a.y2); c.moveTo(a.x2 - Math.cos(g - .55) * r, a.y2 - Math.sin(g - .55) * r); c.lineTo(a.x2, a.y2); c.lineTo(a.x2 - Math.cos(g + .55) * r, a.y2 - Math.sin(g + .55) * r); } c.stroke(); } };
  const draw = clean => { c.drawImage(im, 0, 0); acts.forEach(a => one(a)); if (clean) return; if (cur) one(cur, true); if (mode === 'aim') { const r = Math.max(W, H) / 28; for (const [col, l] of [['#13211c', 3], ['#ffc21a', 1.6]]) { c.strokeStyle = col; c.lineWidth = r * l / 7; c.beginPath(); c.arc(fx * W, fy * H, r, 0, 7); c.moveTo(fx * W - r * 1.6, fy * H); c.lineTo(fx * W + r * 1.6, fy * H); c.moveTo(fx * W, fy * H - r * 1.6); c.lineTo(fx * W, fy * H + r * 1.6); c.stroke(); } } };
  const set = m => { mode = m; $('#tip').textContent = tip[m]; dlg.querySelectorAll('[data-m]').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === m)); draw(); };
  const at = e => { const r = cv.getBoundingClientRect(); return [Math.max(0, Math.min(W, (e.clientX - r.left) / r.width * W)), Math.max(0, Math.min(H, (e.clientY - r.top) / r.height * H))]; };
  cv.onpointerdown = e => { e.preventDefault(); cv.setPointerCapture(e.pointerId); const [x, y] = at(e); if (mode === 'aim') { fx = x / W; fy = y / H; aimed = true; } else cur = { m: mode, x1: x, y1: y, x2: x, y2: y }; draw(); };
  cv.onpointermove = e => { if (!e.buttons && e.pointerType === 'mouse') return; const [x, y] = at(e); if (cur) { cur.x2 = x; cur.y2 = y; draw(); } else if (mode === 'aim' && cv.hasPointerCapture(e.pointerId)) { fx = x / W; fy = y / H; draw(); } };
  cv.onpointerup = cv.onpointercancel = () => { if (cur && Math.hypot(cur.x2 - cur.x1, cur.y2 - cur.y1) > Math.max(W, H) / 50) { acts.push(cur); $('#un').disabled = false; } cur = null; draw(); };
  dlg.querySelectorAll('[data-m]').forEach(b => b.onclick = () => set(b.dataset.m)); $('#un').onclick = () => { acts.pop(); $('#un').disabled = !acts.length; draw(); }; set('blur');
  $('#fin').onclick = async () => {
    commit(); $('#fin').disabled = true;
    if (acts.length) {
      try { draw(true); const old = p.id, id = await addPhoto(await toBlob(cv, .9)); // 元に戻しても、ぼかす前の写真が出ないように、履歴の中も置きかえる
        const swap = s => s.replaceAll(JSON.stringify(old), JSON.stringify(id)); hist = hist.map(swap); fut = fut.map(swap); for (const q of [D.cover, ...D.steps.map(s => s.photo)]) if (q && q.id === old) q.id = id; mark = swap(mark); delete photos[old]; const other = Store.rows.some(r => r.id !== D.id && r.body.includes(old)); Store.dropPhotos([old], D.id);
        if (other && acts.some(a => a.m === 'blur')) toast('複製や訳した手順書には、ぼかす前の写真が残っています。そちらも直してください。');
        const m = acts.filter(a => a.m !== 'blur'); if (!aimed && m.length) { const xs = m.flatMap(a => [a.x1, a.x2]), ys = m.flatMap(a => [a.y1, a.y2]); fx = (Math.min(...xs) + Math.max(...xs)) / 2 / W; fy = (Math.min(...ys) + Math.max(...ys)) / 2 / H; } // 印が紙面で切れないように、印のある所を真ん中にする
      } catch { $('#fin').disabled = false; draw(); return toast('写真を保存できませんでした。もう一度押してください。'); }
    }
    Object.assign(o[key], { fx: +fx.toFixed(3), fy: +fy.toFixed(3) }); hide(); drawForm(); changed(true);
  };
}

/* ---- 保存・送る ---- */
function plain() { // Notion などに貼れる文章
  const L = k => (D.labels && D.labels[k]) || LABEL[k], o = [`# ${D.title}`]; if (D.lead) o.push(D.lead);
  const m = ['who', 'time', 'place'].filter(k => D[k]).map(k => `- **${L(k)}**：${D[k]}`); if (m.length) o.push(m.join('\n'));
  if (D.items.length) o.push(`## ${L('items')}\n${D.items.map(i => `- ${i}`).join('\n')}`); if (D.rule) o.push(`## ${L('rule')}\n${D.rule}`);
  D.steps.filter(s => s.title || s.body).forEach((s, i) => o.push([`### ${i + 1}. ${s.title}`, s.body, s.check && `- [ ] ${L('ok')}：${s.check}`, s.warn && `> ⚠️ ${s.warn}`].filter(Boolean).join('\n'))); for (const k of ['done', 'help']) if (D[k]) o.push(`## ${L(k)}\n${D[k]}`); if (D.film) { const f = FILM.of(D); o.push(`## ${f.caps[4]}${f.caps[5]}\n${f.caps.slice(0, 4).filter(Boolean).map(s => `- ${s}`).join('\n')}`); } return o.join('\n\n');
}
$('#out').onclick = () => {
  commit(); const ph = D.size === 'phone';
  show(`<h2>保存・送る</h2>${D.questions.length ? '<p>「書いていなかった点」が残っています。渡す前に、内容を確かめてください。</p>' : ''}<div class="menu" style="margin-top:16px"><button id="o-pdf">${ic('pdf')}<b>PDFで保存</b><small>${ph ? 'スマホの画面に合う縦長の PDF' : 'A4で印刷できます'}</small></button><button id="o-guide">${ic('film')}<b>動く手順書にする</b><small>町の人が歩きながら教える動画です</small></button><button id="o-img">${ic('img')}<b>画像で保存</b><small>1枚ずつ保存します</small></button>${ph ? '' : `<button id="o-phone">${ic('phone')}<b>スマホ用の画像に組みなおす</b><small>LINE などで送ると、拡大しなくても読めます</small></button>`}<button id="o-copy">${ic('copy')}<b>文章をコピー</b><small>Notion やメールに貼れます</small></button><button id="o-back">${ic('dl')}<b>控えのファイルを保存</b><small>写真ごと1つにまとめます。棚の下から戻せます</small></button><button id="o-dup">${ic('dup')}<b>複製する</b><small>似た手順書を作るとき</small></button><button id="o-del" class="bad">${ic('bin')}<b>この手順書を捨てる</b></button></div>`);
  $('#o-pdf').onclick = async () => { const c = $('#o-pdf small'); $('#o-pdf').disabled = true; try { await prepare(D); await needPhotos(D); const m = compose(D, photos), b = await makePdf(m, D.title || '手順書', (i, n) => c.textContent = `作っています（${i} / ${n}枚）`); hide(); await saveFile(`${fname()}.pdf`, b); } catch (e) { hide(); toast('PDF を作れませんでした。もう一度押してください。'); } };
  $('#o-guide').onclick = () => { hide(); openGuide(); };
  $('#o-img').onclick = () => { if (cmp && cmp.n === 1) { hide(); return pageImage(0); } show(`<h2>何枚目を保存しますか</h2><div class="acts">${Array.from({ length: cmp.n }, (_, i) => `<button class="line" data-p="${i}">${i + 1}枚目</button>`).join('')}</div>`); dlg.querySelectorAll('[data-p]').forEach(b => b.onclick = () => { b.textContent = `${+b.dataset.p + 1}枚目（保存ずみ）`; pageImage(+b.dataset.p); }); };
  if (!ph) $('#o-phone').onclick = () => { hide(); D.size = 'phone'; drawLook(); setTab(innerWidth < 900 ? 'done' : 'look'); changed(true); toast('スマホ用に組みなおしました。'); };
  $('#o-copy').onclick = async () => { const t = plain(); try { await navigator.clipboard.writeText(t); hide(); toast('文章をコピーしました。'); } catch { show(`<h2>文章をコピー</h2><p>下の文章を長押しして、すべて選んでコピーしてください。</p><textarea class="memo" id="plain" readonly>${esc(t)}</textarea>`); $('#plain').select(); } };
  $('#o-back').onclick = async () => { hide(); await needPhotos(D); const ps = {}; for (const id of new Set(photoIds(D))) try { const b = await Store.getPhoto(id); ps[id] = await new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(b); }); } catch { /* 読めない写真は入れない */ } await saveFile(`${fname()}_控え.json`, JSON.stringify({ app: 'manual-atelier', doc: D, photos: ps })); };
  $('#o-dup').onclick = async () => { hide(); if (unsaved) { clearTimeout(tSave); await save(); } const d = structuredClone(D); d.id = uid(); d.title = (d.title || '名前のない手順書') + '（写し）'; openDoc(d, 'text', true); toast('複製しました。'); };
  $('#o-del').onclick = async () => { const d = D; if (!await ask('この手順書を捨てますか', `「${d.title || '名前のない手順書'}」と、その写真を消します。元に戻せません。`, '捨てる')) return; clearTimeout(tSave); clearTimeout(tCommit); unsaved = false; try { await Store.remove(d.id); await Store.dropPhotos(photoIds(d), d.id); D = d; mark = JSON.stringify(D); closeDoc(); toast('捨てました。'); } catch { toast('捨てられませんでした。通信を確かめてください。'); } };
};
$('#restore').onclick = () => $('#restorefile').click();
$('#restorefile').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const j = JSON.parse(await f.text()); if (j.app !== 'manual-atelier') throw 0; const d = parse(JSON.stringify(j.doc)), map = {}; d.id = uid(); for (const [id, u] of Object.entries(j.photos || {})) { const m = /^data:image\/[a-z]+;base64,(.+)$/.exec(u); if (m) map[id] = await addPhoto(new Blob([Uint8Array.from(atob(m[1]), c => c.charCodeAt(0))], { type: 'image/jpeg' })); } const fix = p => p && map[p.id] ? { ...p, id: map[p.id] } : null; d.cover = fix(d.cover); d.steps.forEach(s => s.photo = fix(s.photo)); openDoc(d, 'text', true); toast('控えから戻しました。'); } catch { toast('このファイルは、手順書の控えではないようです。'); } };

/* ---- はじめる。ページが新しくなっても、書きかけは戻す ---- */
{
  if (self.claude && claude.use) claude.use('downloads').then(d => dl = d).catch(() => {});
  AI.ready.then(() => { if (D) drawForm(); if (dlg.open && $('#blank') && AI.on) startNew(); });
  Store.watch(shelf);
  startFilm(); Stage.parade($('#parade')); Stage.walker($('#g-open canvas'), () => D && D.guide && GUIDE.WHO[D.guide.who] ? D.guide.who : 'sato'); $('#g-open').onclick = openGuide;
  document.body.classList.add('hello'); setTimeout(() => document.body.classList.remove('hello'), 2600);
  const hot = self.claude && claude.hot, start = s => { if (s && s.memo) memo = s.memo; if (s && s.doc) try { openDoc(parse(s.doc), s.tab || 'text', true); } catch { /* 棚から開ける */ } if (s && s.movie) s.movie === 'guide' ? D && openGuide() : openMovie(); };
  if (hot && hot.snapshot) hot.snapshot(() => ({ memo, doc: D ? JSON.stringify(D) : '', tab: $('#work').dataset.tab, movie: !$('#movie').hidden && (G ? 'guide' : true) }));
  hot && hot.ready ? hot.ready(start) : start(hot && hot.data);
}
dlg.addEventListener('close', () => Voice.cancel());
