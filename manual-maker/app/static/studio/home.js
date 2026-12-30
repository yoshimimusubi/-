// 棚（はじめの画面）。動画から作った手順書（HOST.jobs）と、声やメモから作った手順書（Store.rows）を、いっしょに並べる。
// 動画から作った手順書は、中身をそのまま紙に組める。その紙は「job-受付番号」の名前でしまい、棚では動画のほうと1つにまとめて見せる。
const JOB = 'job-', jobRow = id => Store.rows.find(r => r.id === JOB + id), hash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = (h * 33 ^ s.charCodeAt(i)) >>> 0; return h.toString(36); };
let mode = 'wait', samplesAt = '', drawn = '', sift = '', find = '';

/* ---- 動画から作った手順書を、紙の形にする ---- */
/** 中身が変わったかどうかの印 */
const stampOf = d => hash(JSON.stringify([d.title, d.lead, d.scope, d.minutes, d.items, d.done_when, d.ask, d.staff_only, d.steps.map(s => [s.id, s.title, s.text, s.caution, s.checks])]));
/** j は { id, draft, facility, photo(step) }。photo は、できあがりの写真（顔をぼかしたもの）の番号を返す */
function fromJob(j) {
  const d = j.draft, dot = s => String(s || '').trim().replace(/。$/, ''), mine = s => dot(s).replace(/は、?職員が(行|おこな)います$/, '');
  const doc = newDoc({
    id: JOB + j.id, job: j.id, src: stampOf(d), date: today(), title: d.title, lead: d.lead, who: '初めて手伝いに来る方', time: d.minutes ? `約${d.minutes}分` : '', org: j.facility || '', icon: guessIcon(d.title, 'memo'),
    items: (d.items || []).map(i => i.name), rule: ['覚えてこなくて大丈夫です。当日は職員がご案内します。', d.scope && `お願いすること：${dot(d.scope)}。`, d.staff_only && d.staff_only.length && `職員にまかせること：${d.staff_only.map(mine).join('。')}。`].filter(Boolean).join('\n'),
    done: d.done_when || '', help: d.ask || '', steps: d.steps.map(s => { const p = j.photo(s); return { sid: s.id, from: p || '', title: s.title, body: s.text, check: (s.checks || []).map(dot).join('。'), warn: s.caution || '', icon: guessIcon(s.title + s.text), photo: p ? { id: p } : null }; }),
    lay: d.steps.length > 4 ? 'side' : 'cards',
  });
  return faced(doc);
}
/** 表紙には、最初の手順の写真を使う */
const faced = d => { const s = d.steps.find(s => s.photo); d.cover = s ? { id: s.photo.id } : null; return d; };
/** 紙に使う写真は、動画のほうを消したり作り直したりしても残るように、写しを取っておく */
async function keep(d, old = []) {
  let lost = 0;
  for (const s of d.steps) {
    const was = s.from && old.find(o => o.from === s.from && o.photo); if (was) { s.photo = was.photo; continue; }
    if (s.photo) try { s.photo = { id: await addPhoto(await Store.getPhoto(s.photo.id)) }; } catch { s.photo = null; s.from = ''; lost++; }
  }
  faced(d); return lost;
}
let making = '';
/** 動画から作った手順書を、作業台で開く。はじめてなら組む。動画のほうで直していたら、入れなおすか聞く */
async function openJob(id) {
  if (making === id) return; making = id;
  try {
    const row = jobRow(id), j = await HOST.job(id); if (!j) return HOST.go('list');
    const next = fromJob(j), blank = j.draft.steps.length - next.steps.filter(s => s.photo).length, tell = lost => { if (lost) toast('入れられなかった写真があります。手順ごとに選びなおせます。'); else if (blank) toast('写真を選びなおした手順は、動画を作り直すと、紙にも入れられます。'); };
    if (!row) { waiting('紙に組んでいます', () => { }); $('#s-stop').remove(); $('#prog').textContent = '写真を写しています。'; const lost = await keep(next); hide(); openDoc(next, 'look', true); return tell(lost); }
    const d = parse(row.body); if (d.src === next.src) return openDoc(d, innerWidth < 900 ? 'done' : 'look');
    if (!await ask('動画のほうで、内容が直されています', '新しい内容を、紙にも入れますか。見た目や色はそのままです。紙で直した文は、新しい内容に置きかわります。', '新しい内容を入れる', '前のまま開く')) return openDoc(d, innerWidth < 900 ? 'done' : 'look');
    waiting('新しい内容を入れています', () => { }); $('#s-stop').remove(); const own = d.cover && !d.steps.some(s => s.photo && s.photo.id === d.cover.id), lost = await keep(next, d.steps), gone = photoIds(d);
    for (const k of ['theme', 'pal', 'lay', 'size', 'one', 'memo', 'film', 'filmText', 'guide', ...(own || !d.cover ? ['cover'] : [])]) next[k] = d[k];
    next.icon = d.icon || next.icon; next.steps.forEach(s => { const o = d.steps.find(x => x.sid === s.sid); if (o && !o.from && o.icon) s.icon = o.icon; });
    hide(); openDoc(next, 'look', true); const used = photoIds(next); Store.dropPhotos(gone.filter(p => !used.includes(p)), next.id); tell(lost);
  } catch (e) { console.warn('paper', e && e.code || e); if (dlg.open) hide(); toast('紙に組めませんでした。もう一度押してください。'); HOST.go('j-' + id); } finally { making = ''; }
}
/** 動画のほうを消したとき、その紙も消す */
async function dropJob(id) { const r = jobRow(id); if (!r) return; const ps = photoIds(parse(r.body)); await Store.remove(r.id); await Store.dropPhotos(ps, r.id); }
/** 番号で開く。なければ false */
function openId(id) {
  if (D && D.id === id) return true;
  const r = Store.rows.find(r => r.id === id); if (id.startsWith(JOB)) { openJob(id.slice(JOB.length)); return true; } if (!r) return false;
  try { openDoc(parse(r.body), innerWidth < 900 ? 'done' : 'text'); return true; } catch { toast('この手順書を開けませんでした。'); return false; }
}

/* ---- 棚に置く紙の、小さな絵。まだ紙にしていない手順書は、ここで組んで見せる ---- */
const papers = {}, paperOf = id => { const r = jobRow(id); return r && jpg(r.thumb) || papers[id] && papers[id].src || ''; }; let drawing = false;
async function thumbs() {
  if (drawing) return; drawing = true;
  try {
    for (const j of HOST.jobs() || []) {
      if (!j.draft || jobRow(j.id) || papers[j.id] && papers[j.id].rev === j.rev) continue; papers[j.id] = { rev: j.rev, src: papers[j.id] ? papers[j.id].src : '' };
      try { // 写真は小さな絵にするだけなので、写しは取らない
        const d = fromJob(j), ps = {}; await prepare(d); for (const p of photoIds(d)) ps[p] = await loadImg(await Store.getPhoto(p)).catch(() => null);
        const c = compose(d, ps), cv = document.createElement('canvas'); c.draw(cv, 0, 400 / c.W); papers[j.id].src = cv.toDataURL('image/jpeg', .82); cv.width = 0; for (const i of Object.values(ps)) if (i) URL.revokeObjectURL(i.src); home(); HOST.drawn(j.id);
      } catch { /* 絵がなくても、写真と名前で分かる */ }
    }
  } finally { drawing = false; }
}

/* ---- 並べる ---- */
const paper = (src, title, sub, attr) => `<li><button type="button" ${attr}><span class="sheet">${src ? `<img src="${esc(src)}" alt="" loading="lazy">` : ''}</span><b>${esc(title)}</b><small>${esc(sub)}</small></button></li>`;
const sampleRow = () => `<div class="wrap sample-h"><h2>見本から始める</h2></div><ul class="papers row">${SAMPLES.map((s, i) => paper(`${HOST.base}${s.theme}.jpg`, s.title, `見た目：${THEMES[s.theme].name}`, `data-sample="${i}"`)).join('')}</ul>`;
const jpg = s => /^data:image\/jpeg;base64,/.test(s || '') ? s : '', dayOf = t => new Date(t).toLocaleDateString('ja-JP', { month: 'long', day: 'numeric' });
function shelfRows() {
  const js = (HOST.jobs() || []).map(j => { const r = jobRow(j.id), p = paperOf(j.id); return { key: j.id, to: 'j-' + j.id, at: Math.max(j.at, r ? r.updated : 0), title: j.title, group: j.group, tag: j.tag, label: j.label, sub: j.note, url: j.url, busy: j.group === 'making', bad: j.group === 'failed', src: p, photo: p ? '' : j.cover }; });
  const ds = Store.rows.filter(r => !r.id.startsWith(JOB) || !js.some(j => JOB + j.key === r.id)).map(r => ({ key: r.id, to: 'd-' + r.id, at: r.updated, title: r.title || '名前のない手順書', group: 'paper', sub: '', src: jpg(r.thumb) }));
  return [...js, ...ds].sort((a, b) => b.at - a.at);
}
const sheet = r => `<li data-id="${esc(r.key)}"><a href="#${esc(r.to)}"><span class="sheet${r.photo ? ' snap' : ''}">${r.busy ? '<canvas data-busy aria-hidden="true"></canvas>' : r.src ? `<img src="${esc(r.src)}" alt="">` : r.photo ? `<img src="${esc(r.photo)}" alt="">` : r.bad ? ic('bang') : ''}</span>${r.label ? `<i class="tag ${esc(r.tag)}">${esc(r.label)}</i>` : ''}<b>${esc(r.title)}</b><small>${esc([dayOf(r.at), r.sub].filter(Boolean).join('・'))}</small></a>${r.url ? `<a class="text" href="${esc(r.url)}" target="_blank" rel="noopener">ページを見る</a>` : ''}</li>`;
/** はじめの画面を、いまの中身に合わせる。変わっていなければ何もしない */
function home() {
  const all = shelfRows(), wait = mode === 'wait' || HOST.jobs() === null, had = +HOST.get('mm-shelf') || 0, has = all.length > 0 || wait && had > 0, at = has ? 'b' : 'a';
  if (!wait) HOST.set('mm-shelf', String(all.length));
  if (at !== samplesAt) { samplesAt = at; $('#samples-a').innerHTML = has ? '' : sampleRow(); $('#samples-b').innerHTML = has ? sampleRow() : ''; }
  const msg = HOST.trouble || { slow: '棚を読みこんでいます。通信に時間がかかっています。', error: '棚を読みこめませんでした。ページを開きなおしてください。', none: 'このブラウザでは保存できません。プライベートモードを切って開いてください。' }[mode] || '';
  $('#mine').hidden = !has && !msg; $('#shelfmsg').hidden = !msg; $('#shelfmsg').textContent = msg;
  const groups = [['', 'すべて'], ['check', '確認待ち'], ['making', '作成中'], ['live', 'ページあり'], ['paper', '紙だけ'], ['failed', '作れなかった']].map(([k, n]) => [k, n, k ? all.filter(r => r.group === k).length : all.length]).filter(g => g[2]);
  if (sift && !groups.some(g => g[0] === sift)) sift = ''; const many = all.length > 7; $('#sift').hidden = !many; if (!many) { sift = ''; find = ''; }
  const bar = many ? groups.map(([k, n, c]) => `<button type="button" data-sift="${k}" aria-pressed="${k === sift}">${n}<b>${c}</b></button>`).join('') : ''; if ($('#sift').dataset.k !== bar) { $('#sift').dataset.k = bar; const f = document.activeElement && document.activeElement.dataset.sift; $('#sift').innerHTML = `${bar}<input type="text" id="find" aria-label="名前でさがす" placeholder="名前でさがす" value="${esc(find)}">`; if (f !== undefined && f !== null) { const b = $(`[data-sift="${f}"]`); if (b) b.focus(); } }
  const rows = all.filter(r => (!sift || r.group === sift) && r.title.toLowerCase().includes(find.trim().toLowerCase()));
  const html = rows.map(sheet).join('') || (wait && had ? '<li class="soon"><span class="sheet"></span></li>'.repeat(Math.min(had, 4)) : has ? '<li class="none">あてはまる手順書がありません。</li>' : '');
  if (html !== drawn) { drawn = html; const ul = $('#shelf'); ul.innerHTML = html; ul.querySelectorAll('[data-busy]').forEach(c => Stage.desk(c)); }
  $('#where').textContent = mode === 'local' ? '声やメモから作った手順書は、このブラウザの中だけに保存されます。別の端末へ移すときは、控えのファイルを使ってください。' : mode === 'cloud' ? '作った手順書は自動で保存されます。スマホでもPCでも、同じ棚が開きます。' : '';
  if (!wait) thumbs();
}
$('#v-home').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.sample) openDoc(newDoc(structuredClone(SAMPLES[b.dataset.sample])), 'text', true);
  else if ('sift' in b.dataset) { sift = b.dataset.sift; home(); }
});
$('#sift').addEventListener('input', e => { find = e.target.value; home(); });

/* ---- はじめる。ページが新しくなっても、書きかけは戻す ---- */
function begin() {
  if (self.claude && claude.use) claude.use('downloads').then(d => dl = d).catch(() => {});
  AI.ready.then(() => { if (D) drawForm(); if (dlg.open && $('#blank') && AI.on) startNew(); });
  startFilm(); Stage.parade($('#parade')); Stage.walker($('#g-open canvas'), () => D && D.guide && GUIDE.WHO[D.guide.who] ? D.guide.who : 'sato'); $('#g-open').onclick = openGuide;
  Store.watch((rows, m) => { mode = m; home(); HOST.changed(); }); // その場で一度呼ばれるので、画面の用意ができてから
  document.body.classList.add('hello'); setTimeout(() => document.body.classList.remove('hello'), 2600);
  const hot = self.claude && claude.hot, start = s => { if (s && s.memo) memo = s.memo; if (s && s.doc) try { openDoc(parse(s.doc), s.tab || 'text', true); } catch { /* 棚から開ける */ } if (s && s.movie) s.movie === 'guide' ? D && openGuide() : openMovie(); };
  if (hot && hot.snapshot) hot.snapshot(() => ({ memo, doc: D ? JSON.stringify(D) : '', tab: $('#work').dataset.tab, movie: HOST.view() === 'film' && (G ? 'guide' : true) }));
  hot && hot.ready ? hot.ready(start) : start(hot && hot.data);
}
