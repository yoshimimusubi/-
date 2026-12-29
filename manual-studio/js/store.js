// 保存。Claude のページとして開いたときは claude.ai の置き場所（スマホとPCで同じ棚になる）、
// ファイルとして開いたときはこのブラウザの中（IndexedDB）に置く。
const Store = (() => {
  let db = null, assets = null, idb = null, rows = [], tell = () => {}, mode = 'wait';
  const useCap = n => self.claude && claude.use ? claude.use(n).catch(() => null) : Promise.resolve(null);
  const open = () => idb ||= new Promise((ok, ng) => { const q = indexedDB.open('manual-atelier', 1); q.onupgradeneeded = () => { q.result.createObjectStore('docs', { keyPath: 'id' }); q.result.createObjectStore('photos'); }; q.onsuccess = () => ok(q.result); q.onerror = () => ng(q.error); });
  const tx = async (st, m, fn) => { const d = await open(); return new Promise((ok, ng) => { const t = d.transaction(st, m), r = fn(t.objectStore(st)); t.oncomplete = () => ok(r && r.result); t.onerror = () => ng(t.error); }); };
  const local = async () => { mode = 'local'; try { rows = await tx('docs', 'readonly', s => s.getAll()) || []; } catch { mode = 'none'; } sort(); tell(rows, mode); };
  const sort = () => rows.sort((a, b) => b.updated - a.updated);
  const ready = (async () => {
    [db, assets] = await Promise.all([useCap('db'), useCap('assets')]);
    if (!db) return local();
    mode = 'cloud';
    await new Promise(ok => {
      const t = setTimeout(() => { tell(rows, 'slow'); ok(); }, 10000);
      db.collection('manuals').onSnapshot(s => { clearTimeout(t); rows = s.docs.map(d => ({ ...d.data(), id: d.id })).filter(r => typeof r.body === 'string'); sort(); tell(rows, mode); ok(); }, () => { clearTimeout(t); tell(rows, 'error'); ok(); });
    });
  })();
  const chain = {}; // 同じ手順書への書きこみは1つずつ
  return {
    ready, get mode() { return mode; }, get rows() { return rows; }, get canPhoto() { return mode !== 'cloud' || !!assets; },
    watch(fn) { tell = fn; fn(rows, mode); },
    async save(r) {
      await ready;
      const go = async () => {
        if (db) await db.doc('manuals/' + r.id).set({ title: r.title, updated: r.updated, thumb: r.thumb, body: r.body });
        else { await tx('docs', 'readwrite', s => s.put(r)); rows = rows.filter(x => x.id !== r.id).concat(r); sort(); tell(rows, mode); }
      };
      return chain[r.id] = (chain[r.id] || Promise.resolve()).catch(() => {}).then(go);
    },
    async remove(id) {
      await ready; await (chain[id] || Promise.resolve()).catch(() => {});
      if (db) await db.doc('manuals/' + id).delete(); else { await tx('docs', 'readwrite', s => s.delete(id)); rows = rows.filter(x => x.id !== id); tell(rows, mode); }
    },
    async putPhoto(blob) {
      await ready;
      if (db) { if (!assets) throw { code: 'no_assets' }; return (await assets.upload(blob, { type: 'image/jpeg' })).id; }
      const id = 'l' + crypto.randomUUID(); await tx('photos', 'readwrite', s => s.put(blob, id)); return id;
    },
    async getPhoto(id) {
      await ready;
      if (!db) return tx('photos', 'readonly', s => s.get(id));
      const r = await fetch('/_blob/' + id); if (!r.ok) throw new Error('photo ' + r.status); return r.blob();
    },
    /** アニメの言葉と色。棚には並べない */
    async film(v) {
      await ready;
      if (v) return db ? db.doc('settings/film').set({ body: JSON.stringify(v) }) : tx('photos', 'readwrite', s => s.put(JSON.stringify(v), 'film'));
      const r = db ? await db.doc('settings/film').get() : null, t = db ? r.exists && r.data().body : await tx('photos', 'readonly', s => s.get('film'));
      return typeof t === 'string' ? JSON.parse(t) : null;
    },
    /** どの手順書からも使われなくなった写真だけを消す */
    async dropPhotos(ids, exceptId) {
      const used = rows.filter(r => r.id !== exceptId).map(r => r.body).join();
      for (const id of ids) if (!used.includes(id)) { try { db ? assets && await assets.delete(id) : await tx('photos', 'readwrite', s => s.delete(id)); } catch { /* 残っても害はない */ } }
    },
  };
})();
