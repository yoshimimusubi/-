// 音声入力。話した言葉を、選んでいる欄に入れる。
// claude.ai のページでは、ページの外側がマイクを持ち、文字だけが届く（dictation）。index.html を直接開いたときは、ブラウザの音声認識を使う。
// どちらも使えない所（iPhone の Claude アプリなど）では、キーボードのマイクへ案内する。
// 名前は desk.js の道具（$, ic, toast, dlg）を使う。呼ばれるのは desk.js を読み終えたあと。
const Voice = (() => {
  let eng = null, state = 'idle', to = null, at = 0, wrote = false, bar = null, plain = false, calls = 0; const FIELD = '#studio :is(input[type=text], textarea:not([readonly])), [data-voice]', SAY = { starting: 'マイクを準備しています', listening: '聞いています', finishing: '書きとめています' };
  const WHY = {
    not_granted: 'マイクの使用が許可されていません。キーボードで入れるか、ページの許可の設定を見なおしてください。', unavailable: 'ここでは音声入力を使えません。キーボードのマイクを使ってください。', no_mic: 'マイクが見つかりません。つなぎ方を確かめてください。',
    rate_limited: '音声入力が混み合っています。少し待ってから、もう一度押してください。', upstream_error: '声を聞き取れませんでした。もう一度押してください。', time_limit: '長くなったので、いったん止めました。もう一度押すと続けられます。', full: 'この欄に入る長さをこえました。',
  };

  /* ---- 声を文字にするところ。2 種類あり、使い方をそろえる ---- */
  const byClaude = d => { d.onPartial(e => heard(e.text)); d.onFinal(e => write(e.text)); d.onState(e => turn(e.state, e.reason)); return { start: l => d.start(l && !plain ? { language: l } : {}), stop: () => d.stop() }; };
  const byBrowser = SR => {
    let r = null, end = null; const CODE = { 'not-allowed': 'not_granted', 'service-not-allowed': 'not_granted', 'audio-capture': 'no_mic', 'language-not-supported': 'unavailable', network: 'upstream_error' };
    addEventListener('visibilitychange', () => { if (document.hidden && r) r.stop(); });
    return { lines: true, stop: () => new Promise(ok => { if (!r) return ok(); end = ok; turn('finishing'); r.stop(); }),
      start: l => { r = new SR(); let bad = ''; r.lang = { ja: 'ja-JP', en: 'en-US', vi: 'vi-VN', id: 'id-ID', zh: 'zh-CN', my: 'my-MM', fil: 'fil-PH', ne: 'ne-NP' }[l] || 'ja-JP'; r.continuous = r.interimResults = true; r.onstart = () => turn('listening'); r.onerror = e => bad = CODE[e.error] || ''; r.onend = () => { r = null; heard(''); turn('idle', bad || 'stopped'); if (end) end(); end = null; };
        r.onresult = e => { let s = ''; for (let i = e.resultIndex; i < e.results.length; i++) e.results[i].isFinal ? write(e.results[i][0].transcript) : s += e.results[i][0].transcript; heard(s); }; turn('starting'); r.start(); return Promise.resolve(); } };
  };

  /* ---- 欄に書く ---- */
  const field = () => { if (to && !to.isConnected) to = to.id ? $('#' + to.id) : null; return to; };
  function write(text) {
    const el = field(); if (!el) return; let s = text; at = Math.min(at, el.value.length); const prev = el.value.slice(0, at);
    if (!prev || /[^\x21-\x7e]$/.test(prev)) s = s.replace(/^\s+/, ''); if (el.tagName === 'INPUT') { s = s.replace(/\s*\n\s*/g, ' '); if (!/^c-/.test(el.id)) s = s.replace(/。$/, ''); }
    if (!s) return; if (eng && eng.lines && el.id === 'memo' && prev && !prev.endsWith('\n')) s = '\n' + s; // ひと息ごとに1行。AI がなくても、1行を1つの手順にできる
    if (el.maxLength > 0) { const room = el.maxLength - el.value.length; if (s.length > room) { s = s.slice(0, Math.max(0, room)); toast(WHY.full); } }
    el.setRangeText(s, at, at, 'end'); at += s.length; wrote = true; el.dispatchEvent(new Event('input', { bubbles: true }));
  }
  function heard(s) { if (bar) { const p = $('span', bar); p.textContent = s || (wrote ? 'つづけてどうぞ' : 'どうぞ、話してください'); p.classList.toggle('sm', !s); } }
  function turn(s, why) {
    const was = state; state = s; mic.classList.toggle('on', s !== 'idle'); label();
    if (s === 'idle') { if (bar) { bar.remove(); bar = null; } const el = field(); if (el && wrote) el.dispatchEvent(new Event('change', { bubbles: true })); to = null; wrote = false; if (was !== 'starting') tell(why); const a = document.activeElement, t = $('#talk'); if (t && t.hidden) { t.hidden = !Voice.can; if (a === document.body) t.focus(); } if (eng && a && a.matches(FIELD) && a.id !== 'memo') place(a); else if (!near()) mic.remove(); return; }
    if (!bar) { bar = document.createElement('div'); bar.className = 'hear'; bar.innerHTML = '<canvas aria-hidden="true"></canvas><p><b role="status"></b><span></span></p><button type="button">とめる</button>'; $('button', bar).onclick = () => stop(); const slot = to && to.id === 'memo' && $('#v-slot'); bar.classList.toggle('low', !slot); (slot || (dlg.open ? dlg : document.body)).append(bar); Stage.ear($('canvas', bar)); heard(''); if (slot) { $('#talk').hidden = true; if (document.activeElement === document.body || !document.activeElement.matches(FIELD)) $('button', bar).focus(); } }
    if ($('b', bar).textContent !== SAY[s]) $('b', bar).textContent = SAY[s];
  }
  function tell(code) { if (code === 'not_granted') { eng = null; mic.remove(); document.body.classList.remove('voice'); } if (WHY[code]) toast(WHY[code]); }

  /* ---- 始める・止める ---- */
  /** ボタンを押したその場で呼ぶ（間に待ちを入れると、マイクを使えない） */
  function start(el, end) {
    if (state !== 'idle') return void stop(); if (!eng) return guide(el); to = el; at = end ? el.value.length : el.selectionEnd ?? el.value.length; wrote = false; const n = ++calls, l = typeof D !== 'undefined' && D && !el.closest('#m-form') && D.lang || 'ja';
    eng.start(l).catch(e => { const c = e && e.code; if (n !== calls) return; if (state !== 'idle') turn('idle'); if (c === 'unavailable' && !plain) { plain = true; return toast('うまく始まりませんでした。もう一度押してください。'); } if (c === 'unavailable') { eng = null; mic.remove(); document.body.classList.remove('voice'); } tell(c); });
  }
  /** 最後の言葉を書き終えるまで待てる */
  const stop = () => state === 'idle' || !eng ? Promise.resolve() : Promise.race([eng.stop().catch(() => {}), new Promise(r => setTimeout(r, 4000))]);
  const cancel = () => { to = null; stop(); };

  /* ---- 使えない所では、機械の音声入力へ案内する ---- */
  const ua = navigator.userAgent, OS = /iPhone|iPod/.test(ua) ? 'iPhone' : /iPad/.test(ua) || /Mac/.test(ua) && navigator.maxTouchPoints > 1 ? 'iPad' : /Android/.test(ua) ? 'and' : /Mac/.test(ua) ? 'mac' : /Windows/.test(ua) ? 'win' : '';
  const HOW = { iPhone: 'キーボードのマイクを押して話せます。', iPad: 'キーボードのマイクを押して話せます。', and: 'キーボードのマイクを押して話せます。', mac: 'メニューの「編集」から「音声入力を開始」を選ぶと話せます。', win: 'Windows キーを押しながら H を押すと話せます。' };
  function guide(el) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); if ($('.how') || !HOW[OS]) return; el.insertAdjacentHTML('beforebegin', `<p class="how" role="status">${HOW[OS]}${/^iP/.test(OS) ? `<small>マイクが出ないときは、${OS} の「設定」→「一般」→「キーボード」で「音声入力」をオンに。</small>` : ''}</p>`); } // 欄の上に出す。下だと、出てきたキーボードに隠れる

  /* ---- 選んでいる欄の右はしに出す、マイクのボタン ---- */
  const mic = document.createElement('button'); mic.type = 'button'; mic.id = 'mic'; mic.className = 'ic';
  const label = () => { const on = state !== 'idle'; mic.innerHTML = ic(on ? 'stop' : 'mic'); mic.setAttribute('aria-label', on ? '音声入力をとめる' : '話して入れる'); mic.title = mic.getAttribute('aria-label'); };
  const near = () => { const a = document.activeElement; return a === mic || a && a === mic.previousElementSibling; };
  mic.onpointerdown = e => e.preventDefault(); mic.onclick = e => { e.stopPropagation(); const el = mic.previousElementSibling; if (el) start(el); };
  function place(el) { label(); const p = el.parentElement, old = mic.parentElement; if (old && old !== p) old.classList.remove('mic-at'); p.classList.add('mic-at'); el.after(mic); mic.style.top = el.offsetTop + 'px'; mic.style.left = el.offsetLeft + el.offsetWidth - 44 + 'px'; }
  document.addEventListener('focusin', e => { const el = e.target; if (state !== 'idle' && el !== to && el.matches(FIELD)) stop(); if (eng && state === 'idle' && el.matches(FIELD) && el.id !== 'memo') place(el); });
  document.addEventListener('focusout', () => setTimeout(() => { if (state === 'idle' && !near()) mic.remove(); }, 0));
  document.addEventListener('input', e => { if (e.isTrusted && e.target === to) at = to.selectionEnd; });
  document.addEventListener('selectionchange', () => { if (to && document.activeElement === to) at = to.selectionEnd; });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && state !== 'idle') { e.preventDefault(); stop(); } });
  const ready = (async () => {
    if (self.claude && claude.use) { const d = await claude.use('dictation').catch(() => null); if (d) eng = byClaude(d); }
    else { const SR = self.SpeechRecognition || self.webkitSpeechRecognition; if (SR) eng = byBrowser(SR); }
    document.body.classList.toggle('voice', !!eng); if ($('#talk')) $('#talk').hidden = !Voice.can;
  })();
  return { ready, start, stop, cancel, get can() { return !!eng || !!HOW[OS]; }, get active() { return state !== 'idle'; } };
})();
