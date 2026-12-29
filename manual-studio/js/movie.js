// 助け合いのアニメ。ホームで流す・言葉と色を変える・動画と画像で保存する。絵は js/film.js。
// 名前は app.js の道具（$, esc, ic, show, toast, saveFile など）を使う。呼ばれるのは app.js を読み終えたあと。
const FPS = 24, still = matchMedia('(prefers-reduced-motion: reduce)');
const FILM_ALT = '切り紙のアニメ。手をかりたい施設の職員と、手をかせる町の人たちを1本の毛糸がつなぎ、お茶出しや折り紙、音楽を手伝う。お礼の封筒が開いて、最後は町じゅうの家に明かりがともる。';

/** canvas に流す。画面の外や、ほかの画面を見ているあいだは止まる */
function player(cv, btn, get, tell = () => {}) {
  const c = cv.getContext('2d'); let t = 0, want = false, seen = false, raf = 0, last = 0, key = '', ok = false;
  const paint = force => {
    const o = get(), W = Math.min(1440, Math.max(320, Math.round((cv.clientWidth || 640) * Math.min(devicePixelRatio || 1, 2) / 32) * 32)), w = o.tall ? Math.min(W, 1080) : W, h = Math.round(o.tall ? w * 16 / 9 : w * 9 / 16), tt = Math.floor(t * FPS) / FPS, k = [FILM.stamp(tt, o), w, h].join();
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; force = true; }
    if (force || k !== key) { key = k; FILM.draw(c, w, h, tt, { ...o, art: !ok }); }
    tell(t);
  };
  const loop = now => { raf = 0; if (!want || !seen || document.hidden) return; t = (t + Math.min(.25, (now - last) / 1000)) % FILM.DUR; last = now; paint(); raf = requestAnimationFrame(loop); };
  const go = () => { if (want && seen && !raf && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } };
  const face = () => { btn.innerHTML = ic(want ? 'pause' : 'play'); btn.setAttribute('aria-label', want ? '止める' : '再生する'); };
  new IntersectionObserver(e => { seen = e[e.length - 1].isIntersecting; if (seen && ok) paint(true); go(); }).observe(cv);
  addEventListener('visibilitychange', go); let tr; addEventListener('resize', () => { clearTimeout(tr); tr = setTimeout(() => { if (seen) paint(true); }, 120); });
  const me = {
    get t() { return t; }, get on() { return want; },
    set(on) { want = on; face(); go(); }, seek(x) { t = Math.max(0, Math.min(FILM.DUR - .05, x)); paint(true); },
    /** 言葉や色が変わったとき。書体がそろってから描く */
    async redraw() { const n = me.n = (me.n || 0) + 1; await FILM.ready(get()); if (n !== me.n) return; ok = true; paint(true); go(); },
  };
  btn.onclick = () => me.set(!want); cv.onclick = () => me.set(!want); face(); return me;
}

let hero, movie, tFilm, filmDirty = false;
const heroSet = () => ({ ...FILM.set, tall: false, loop: true }), movieSet = () => ({ ...FILM.set, loop: true });
function startFilm() {
  bindMovie();
  $('#h-cv').setAttribute('aria-label', FILM_ALT); $('#m-cv').setAttribute('aria-label', FILM_ALT);
  hero = player($('#h-cv'), $('#h-play'), heroSet); hero.seek(29.4); hero.redraw().then(() => { if (!still.matches) { hero.seek(0); hero.set(true); } });
  movie = player($('#m-cv'), $('#m-play'), movieSet, t => { const s = $('#m-seek'); if (document.activeElement !== s || movie && movie.on) s.value = t; $('#m-time').textContent = `${Math.floor(t)} / ${FILM.DUR}秒`; });
  Store.film().then(j => { if (j && !filmDirty) { FILM.set = FILM.tidy(j); hero.redraw(); if (!$('#movie').hidden) { drawMovie(); movie.redraw(); } if (D && D.film) refresh(0); } }).catch(() => {});
}
function openMovie() {
  document.body.dataset.view = 'movie'; $('#home').hidden = $('#work').hidden = true; $('#movie').hidden = false; $('#m-state').textContent = ''; scrollTo(0, 0);
  drawMovie(); movie.seek(still.matches ? 29.4 : 0); movie.redraw(); movie.set(!still.matches);
}
function closeMovie() {
  movie.set(false); clearTimeout(tFilm); if (filmDirty) saveFilm(); $('#movie').hidden = true; const v = D ? 'work' : 'home'; $('#' + v).hidden = false; document.body.dataset.view = v;
  hero.redraw(); if (D) refresh(0);
}
async function saveFilm() { filmDirty = false; try { await Store.film(FILM.set); $('#m-state').textContent = '保存しました'; } catch { filmDirty = true; $('#m-state').textContent = '保存できませんでした。通信を確かめてください'; } }
function filmChanged() { filmDirty = true; $('#m-state').textContent = '保存しています'; clearTimeout(tFilm); tFilm = setTimeout(saveFilm, 900); movie.redraw(); }

const CAP_NAMES = ['手をかりたい人', '手をかせる人', 'できることから', 'お礼', '町の明かり', '結び'], CAP_AT = [3.2, 9.4, 15.6, 20.9, 24.4, 29.4];
function drawMovie() {
  const s = FILM.set, on = b => `aria-pressed="${!!b}"`, f = (id, name, v, n, ph = '') => `<div class="f"><label for="${id}">${name}</label><input type="text" id="${id}" value="${esc(v)}" maxlength="${n}" placeholder="${esc(ph)}"></div>`;
  $('#movie').toggleAttribute('data-tall', s.tall);
  $('#m-form').innerHTML = `<h2>形</h2><div class="opt b"><button type="button" data-tall="" ${on(!s.tall)}>横長<br>（画面・テレビ）</button><button type="button" data-tall="1" ${on(s.tall)}>縦長<br>（スマホ・ストーリー）</button></div>
<h2>色</h2><div class="pal">${FILM.PALS.map((p, i) => `<button type="button" data-pal="${i}" ${on(i === s.pal)}><span>${[p.wall, p.yarn, p.sky, p.land].map(c => `<i style="background:${c}"></i>`).join('')}</span>${p.name}</button>`).join('')}</div>
<h2>言葉</h2>${s.caps.map((x, i) => f('c-' + i, CAP_NAMES[i], x, 40)).join('')}${f('c-badge', 'お礼の場面の赤い札', s.badge, 20)}${f('c-org', '団体の名前（結びに入ります）', s.org, 30, '例：ひだまりの家')}
<button type="button" class="text" id="m-reset">元の言葉に戻す</button>`;
}
const where = id => id === 'c-badge' ? 20.9 : id === 'c-org' ? 29.4 : CAP_AT[+id.slice(2)];

function bindMovie() {
  $('#m-back').innerHTML = ic('back');
  $('#m-form').onsubmit = e => e.preventDefault();
  $('#m-form').addEventListener('focusin', e => { if (/^c-/.test(e.target.id)) { movie.set(false); movie.seek(where(e.target.id)); } });
  $('#m-form').oninput = e => { const id = e.target.id, v = e.target.value; if (!/^c-/.test(id)) return; if (id === 'c-badge') FILM.set.badge = v; else if (id === 'c-org') FILM.set.org = v; else FILM.set.caps[+id.slice(2)] = v; filmChanged(); };
  $('#m-form').onclick = async e => {
    const b = e.target.closest('button'); if (!b) return; const top = $('#m-form').scrollTop;
    if (b.id === 'm-reset') { if (!await ask('元の言葉に戻しますか', '変えた言葉と団体の名前が消えます。', '戻す')) return; const { pal, tall } = FILM.set; FILM.set = { ...FILM.fresh(), pal, tall }; }
    else if (b.dataset.pal) FILM.set.pal = +b.dataset.pal; else if ('tall' in b.dataset) FILM.set.tall = !!b.dataset.tall; else return;
    drawMovie(); $('#m-form').scrollTop = top; const again = b.id ? '#' + b.id : b.dataset.pal ? `[data-pal="${b.dataset.pal}"]` : `[data-tall="${b.dataset.tall}"]`; $(again, $('#m-form')).focus({ preventScroll: true }); filmChanged();
  };
  $('#m-seek').oninput = e => { movie.set(false); movie.seek(+e.target.value); };
  $('#m-back').onclick = closeMovie; $('#h-use').onclick = openMovie;
  $('#m-save').onclick = saveMenu;
}

/* ---- 保存 ---- */
function saveMenu() {
  movie.set(false);
  show(`<h2>アニメを保存</h2><div class="menu" style="margin-top:16px"><button id="v-mp4">${ic('film')}<b>動画で保存</b><small>${FILM.DUR}秒・${FILM.set.tall ? '縦長' : '横長'}・音なし。作るのに少し時間がかかります</small></button><button id="v-jpg">${ic('img')}<b>いまの場面を画像で保存</b><small>投稿やチラシの絵に使えます</small></button></div>`);
  $('#v-jpg').onclick = async () => { hide(); const o = FILM.set, cv = document.createElement('canvas'); cv.width = o.tall ? 1080 : 1920; cv.height = o.tall ? 1920 : 1080; await FILM.ready(o); FILM.draw(cv.getContext('2d'), cv.width, cv.height, movie.t, o); await saveFile(`助け合い_${Math.floor(movie.t)}秒.jpg`, await toBlob(cv, .93)); };
  $('#v-mp4').onclick = async () => {
    const stop = new AbortController(); waiting('動画を作っています', () => stop.abort()); $('#prog').textContent = 'この画面を開いたまま、お待ちください。';
    try {
      const v = await makeVideo({ ...FILM.set }, stop.signal, (p, live) => { if ($('#prog')) $('#prog').textContent = `${Math.round(p * 100)}%　${live ? 'この画面を見える所に置いたまま、お待ちください。' : 'この画面を開いたまま、お待ちください。'}`; });
      const u = URL.createObjectURL(v.blob); show(`<h2>動画ができました</h2><video src="${u}" controls playsinline muted loop></video><div class="acts"><button class="go" id="v-go">保存する（${(v.blob.size / 1048576).toFixed(1)}MB）</button></div>`);
      dlg.addEventListener('close', () => URL.revokeObjectURL(u), { once: true }); $('#v-go').onclick = () => saveFile(`助け合いのアニメ_${FILM.set.tall ? '縦' : '横'}.${v.ext}`, v.blob);
    } catch (e) { hide(); if (e.code !== 'cancelled') toast(e.code === 'no_encoder' ? 'このブラウザでは動画を作れません。新しい Safari か Chrome で開いてください。' : '動画を作れませんでした。もう一度押してください。'); }
  };
}
const nap = ms => new Promise(r => setTimeout(r, ms)), script = src => new Promise((ok, ng) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => ng(new Error(src)); document.head.append(s); });
/** この端末で作れる、いちばんきれいな形をさがす */
async function encoderFor(tall) {
  if (!self.VideoEncoder) return null;
  for (const [L, S, rate, names] of [[1920, 1080, 4.5e6, ['avc1.640028', 'avc1.4d0028', 'avc1.42e028']], [1280, 720, 2.6e6, ['avc1.64001f', 'avc1.4d001f', 'avc1.42e01f']]]) for (const codec of names) {
    const cfg = { codec, width: tall ? S : L, height: tall ? L : S, bitrate: rate, framerate: FPS };
    try { if ((await VideoEncoder.isConfigSupported(cfg)).supported) return { cfg, mux: 'avc' }; } catch { /* 次をためす */ }
  }
  return null;
}
async function makeVideo(o, stop, tell, find = encoderFor) {
  const n = Math.round(FILM.DUR * FPS), cv = document.createElement('canvas'), quit = () => { if (stop.aborted) throw { code: 'cancelled' }; };
  await FILM.ready(o); const e = await find(o.tall); let c, key = '';
  const frame = i => { const t = i / FPS, k = FILM.stamp(t, o); if (k !== key) { key = k; FILM.draw(c, cv.width, cv.height, t, o); } };
  if (e) {
    if (!self.Mp4Muxer) await script('js/mp4-muxer.js');
    cv.width = e.cfg.width; cv.height = e.cfg.height; c = cv.getContext('2d', { alpha: false });
    const target = new Mp4Muxer.ArrayBufferTarget(), mux = new Mp4Muxer.Muxer({ target, video: { codec: e.mux, width: cv.width, height: cv.height, frameRate: FPS }, fastStart: 'in-memory' }); let bad = null;
    const enc = new VideoEncoder({ output: (a, m) => mux.addVideoChunk(a, m), error: x => bad = x });
    try {
      enc.configure(e.cfg);
      for (let i = 0; i < n; i++) {
        quit(); if (bad) throw bad; frame(i);
        const f = new VideoFrame(cv, { timestamp: Math.round(i * 1e6 / FPS), duration: Math.round(1e6 / FPS) }); enc.encode(f, { keyFrame: i % (FPS * 2) === 0 }); f.close();
        while (enc.encodeQueueSize > 3 && !bad) await nap(3); if (i % 6 === 0) { tell(i / n); await nap(0); }
      }
      await enc.flush(); if (bad) throw bad;
    } finally { if (enc.state !== 'closed') enc.close(); cv.width = 0; }
    mux.finalize(); return { blob: new Blob([target.buffer], { type: 'video/mp4' }), ext: 'mp4' };
  }
  // 早回しで作れない端末では、流しながら録画する
  const type = self.MediaRecorder && cv.captureStream && ['video/mp4;codecs=avc1.42E01F', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t)); if (!type) throw { code: 'no_encoder' };
  cv.width = o.tall ? 720 : 1280; cv.height = o.tall ? 1280 : 720; c = cv.getContext('2d', { alpha: false }); frame(0);
  const rec = new MediaRecorder(cv.captureStream(FPS), { mimeType: type, videoBitsPerSecond: 3e6 }), got = []; rec.ondataavailable = x => x.data.size && got.push(x.data); const end = new Promise((ok, ng) => { rec.onstop = ok; rec.onerror = ng; });
  rec.start(1000); const t0 = performance.now(); try { for (let i = 0; i < n;) { quit(); frame(i); tell(i / n, true); await nap(1000 / FPS / 2); i = Math.floor((performance.now() - t0) / 1000 * FPS); } } finally { if (rec.state !== 'inactive') rec.stop(); }
  await end; return { blob: new Blob(got, { type }), ext: /mp4/.test(type) ? 'mp4' : 'webm' };
}
