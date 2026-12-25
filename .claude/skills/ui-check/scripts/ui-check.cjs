#!/usr/bin/env node
// Web ページを 3 つの幅で撮影し、DESIGN.md のうち機械で測れる項目だけを点検する。
// 使い方: node ui-check.cjs --out <フォルダ> <URL> [<URL> ...]
// 終了コード: 0 = 指摘なし / 1 = 指摘あり / 2 = 実行できなかった
const fs = require('node:fs');
const path = require('node:path');

const WIDTHS = [
  { name: 'mobile', width: 390, height: 844 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'desktop', width: 1440, height: 900 },
];
const MAX_SHOWN = 8;

function fail(message) {
  console.error(message);
  process.exit(2);
}

// ブラウザの中で実行される。外側の変数は使えない。
function inspectLayout() {
  const vw = document.documentElement.clientWidth;
  // 同じ種類の要素（タグ名・クラス・測った値が同じもの）は 1 件にまとめ、例を 1 つ添える
  const found = { overflow: {}, smallTap: {}, smallText: {}, tightLines: {}, brokenImage: {} };
  const add = (kind, el, value) => {
    const cls = typeof el.className === 'string' ? el.className.trim().split(/\s+/).filter(Boolean) : [];
    const key = `${[el.tagName.toLowerCase(), ...cls.slice(0, 2)].join('.')} ${value}`;
    const text = (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 20);
    (found[kind][key] ||= { count: 0, text }).count += 1;
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    // 1px 以下は読み上げ専用の隠しテキスト
    return r.width > 1 && r.height > 1 && el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  };
  // 横スクロールする表などの中身や、画面外に置いた固定メニューは、はみ出しに数えない
  const contained = (el) => {
    for (let p = el; p && p !== document.body && p !== document.documentElement; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.position === 'fixed' || (p !== el && s.overflowX !== 'visible')) return true;
    }
    return false;
  };

  for (const el of document.body.querySelectorAll('*')) {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);

    if (r.right > vw + 1 && !contained(el)) add('overflow', el, `右に ${Math.round(r.right - vw)}px`);

    if (el.matches('a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button]')) {
      // 文章の中のリンクと、ラベルごと押せる入力欄は WCAG でも例外
      const inline = s.display === 'inline';
      const labelled = el.labels && el.labels.length > 0;
      if (!inline && !labelled && (r.width < 24 || r.height < 24)) {
        add('smallTap', el, `${Math.round(r.width)}×${Math.round(r.height)}px`);
      }
    }

    const ownText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (ownText) {
      const size = parseFloat(s.fontSize);
      if (size < 14) add('smallText', el, `${+size.toFixed(1)}px`);
      const line = parseFloat(s.lineHeight);
      if (el.matches('p, li, dd') && line && r.height > line * 1.8 && line / size < 1.5) {
        add('tightLines', el, `行間 ${(line / size).toFixed(2)}`);
      }
    }

    if (el.tagName === 'IMG' && el.complete && el.naturalWidth === 0) add('brokenImage', el, el.currentSrc || el.src);
  }
  const pageScroll = document.documentElement.scrollWidth - vw;
  if (pageScroll > 1 && !Object.keys(found.overflow).length) {
    add('overflow', document.documentElement, `ページ全体が ${pageScroll}px 広い`);
  }
  return found;
}

// CSS に書かれた余白の値から、2px でも 4 の倍数でもないものを集める。
function inspectSpacing() {
  const bad = {};
  let unreadable = 0;
  const check = (rule) => {
    const seen = new Set();
    for (const prop of rule.style) {
      if (!/^(padding|margin|row-gap|column-gap)/.test(prop)) continue;
      for (const m of rule.style.getPropertyValue(prop).matchAll(/(\d*\.?\d+)(px|rem)\b/g)) {
        const px = +(parseFloat(m[1]) * (m[2] === 'rem' ? 16 : 1)).toFixed(2);
        // 0・1px（隠しテキストや罫線の調整）・2px は対象外
        if (px <= 2 || px % 4 === 0 || seen.has(px)) continue;
        seen.add(px);
        (bad[px] ||= []).push(rule.selectorText);
      }
    }
  };
  const walk = (rules) => {
    for (const rule of rules) {
      if (rule.style && rule.selectorText) check(rule);
      if (rule.cssRules) walk(rule.cssRules);
    }
  };
  for (const sheet of document.styleSheets) {
    try {
      walk(sheet.cssRules);
    } catch {
      unreadable += 1; // 別ドメインの CSS は読めない
    }
  }
  return { bad, unreadable };
}

async function main() {
  const args = process.argv.slice(2);
  const at = args.indexOf('--out');
  const out = at >= 0 ? args.splice(at, 2)[1] : null;
  if (!out || !args.length) fail('使い方: node ui-check.cjs --out <フォルダ> <URL> [<URL> ...]');

  let chromium;
  try {
    // サイト側の node_modules に入っている場合も見つける
    ({ chromium } = require(require.resolve('playwright', { paths: [process.cwd(), __dirname] })));
  } catch {
    fail('Playwright がありません。');
  }
  fs.mkdirSync(out, { recursive: true });

  const titles = {
    overflow: '右へのはみ出し',
    smallTap: '押せる範囲が 24px 未満',
    smallText: '14px 未満の文字',
    tightLines: '行間が 1.5 未満の文章',
    brokenImage: '表示できない画像',
  };
  const spacing = {};
  let unreadable = 0;
  let hasIssue = false;
  const report = (title, groups) => {
    const entries = Object.entries(groups);
    if (!entries.length) return false;
    hasIssue = true;
    console.log(`  - ${title}: ${entries.reduce((sum, [, g]) => sum + g.count, 0)} か所`);
    for (const [key, { count, text }] of entries.slice(0, MAX_SHOWN)) {
      console.log(`      ${key}${count > 1 ? ` ×${count}` : ''}${text ? `  例「${text}」` : ''}`);
    }
    if (entries.length > MAX_SHOWN) console.log(`      ほか ${entries.length - MAX_SHOWN} 種類`);
    return true;
  };

  const browser = await chromium.launch();
  try {
    for (const [i, url] of args.entries()) {
      for (const { name, width, height } of WIDTHS) {
        // 動きを止めて、スクロールで現れる要素も最初から表示させる
        const page = await browser.newPage({ viewport: { width, height }, reducedMotion: 'reduce' });
        const response = await page.goto(url, { waitUntil: 'load', timeout: 30000 });
        if (response && !response.ok()) throw new Error(`${url} が HTTP ${response.status()} を返しました`);
        // 遅延読み込みの画像を読ませるため、一番下まで送ってから戻す
        await page.evaluate(async () => {
          for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight) {
            scrollTo({ top: y, behavior: 'instant' });
            await new Promise((r) => setTimeout(r, 60));
          }
          scrollTo({ top: 0, behavior: 'instant' });
          await document.fonts.ready;
        });
        const slug = new URL(url).pathname.replace(/^\/|\/$/g, '').replace(/[^\w-]+/g, '_') || 'home';
        const file = path.join(out, `${String(i + 1).padStart(2, '0')}-${slug}-${name}.png`);
        await page.screenshot({ path: file, fullPage: true });

        console.log(`\n${url} [${width}px] → ${file}`);
        const found = await page.evaluate(inspectLayout);
        const reported = Object.keys(titles).filter((key) => report(titles[key], found[key]));
        if (!reported.length) console.log('  指摘なし');

        const css = await page.evaluate(inspectSpacing);
        unreadable = Math.max(unreadable, css.unreadable);
        for (const [px, selectors] of Object.entries(css.bad)) {
          for (const s of selectors) (spacing[px] ||= new Set()).add(s);
        }
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }

  console.log('\nCSS の余白（2px でも 4 の倍数でもない値）');
  const values = Object.keys(spacing).sort((a, b) => a - b);
  for (const px of values) {
    const s = [...spacing[px]];
    hasIssue = true;
    console.log(`  - ${px}px: ${s.length} か所  ${s.slice(0, 4).join(' / ')}${s.length > 4 ? ' ほか' : ''}`);
  }
  if (!values.length) console.log('  指摘なし');
  if (unreadable) console.log(`  注意: 別ドメインの CSS ${unreadable} 件は読めず、点検していません`);

  console.log(`\n${hasIssue ? '指摘あり' : '指摘なし'}。揃い方と読みやすさは、撮影した画像を開いて確認してください。`);
  process.exitCode = hasIssue ? 1 : 0;
}

main().catch((error) => fail(`点検できませんでした: ${error.message}`));
