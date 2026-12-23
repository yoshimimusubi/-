"""台本をナレーションにして、場面と要素の出るタイミング（timeline.json）を作る。
VOICEVOX Nemo エンジンをローカルで起動しておく（既定 http://127.0.0.1:50121）。
使い方: python voice.py --out work/ [--only yui]
"""
import argparse, json, math, os, urllib.parse as P, urllib.request as R, io, wave
import numpy as np
from scripts import VIDEOS
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="work"); ap.add_argument("--only", default=""); ap.add_argument("--url", default="http://127.0.0.1:50121"); a = ap.parse_args()
FPS, SR = 30, 48000
def post(u, d=b""): return R.urlopen(R.Request(a.url + u, data=d, headers={"Content-Type": "application/json"}, method="POST"), timeout=120).read()
# 読み・アクセントの直し（エンジンの読みがな → 正しい読みがな）
FIX = {"シライユイデ_ス'": "シライ'/ユ'イデ_ス", "コ'チョオ/ク'ロ/ノデ'_ス": "コチョオ'/ク'ロノデ_ス", "ウカモ'/トマリ'/ノデ'_ス": "ウカモト'/マ'リノデ_ス", "ア'ッ/プル'/グ'ミノ": "アップルグ'ミノ"}
LEAD = dict(hook=.35, intro=.30); GAP = .16; TAIL = dict(hook=.30, caution=.9, end=1.7)
for k, v in VIDEOS.items():
    if a.only and k not in a.only.split(","): continue
    d = os.path.join(a.out, k); os.makedirs(d, exist_ok=True); t = 0.; mix = []; tl = dict(key=k, fps=FPS, scenes=[]); n = 0
    for s in v["scenes"]:
        s0 = t; t += LEAD.get(s["type"], .32); L = []
        for ln in s["lines"]:
            q = json.loads(post(f"/audio_query?speaker={v['voice']}&text=" + P.quote(ln["say"])))
            kana = q["kana"]
            for x, y in FIX.items(): kana = kana.replace(x, y)
            if kana != q["kana"]: q["accent_phrases"] = json.loads(post(f"/accent_phrases?speaker={v['voice']}&is_kana=true&text=" + P.quote(kana))); q["kana"] = kana
            q.update(speedScale=v["speed"], intonationScale=1.18, volumeScale=1.0, prePhonemeLength=.06, postPhonemeLength=.08, outputSamplingRate=SR, outputStereo=False)
            for ph in q["accent_phrases"]:   # 「、」の間を詰めすぎない範囲で短く
                if ph["pause_mora"]: ph["pause_mora"]["vowel_length"] = min(ph["pause_mora"]["vowel_length"], .30)
            w = wave.open(io.BytesIO(post(f"/synthesis?speaker={v['voice']}", json.dumps(q).encode()))); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
            # 区切りごとの開始時刻
            c = .06 / v["speed"]; br = [c]
            for ph in q["accent_phrases"]:
                c += sum((m["consonant_length"] or 0) + m["vowel_length"] for m in ph["moras"]) / v["speed"]
                if ph["pause_mora"]: c += ph["pause_mora"]["vowel_length"] / v["speed"]; br.append(c)
            L.append(dict(cap=ln["cap"], start=round(t, 3), end=round(t + len(x) / SR, 3), br=[round(t + b, 3) for b in br], kana=q["kana"])); mix.append((t, x)); t += len(x) / SR + GAP
        t += TAIL.get(s["type"], .12); t = math.ceil(t * FPS) / FPS
        o = dict(s); o.pop("lines"); o.update(start=round(s0, 4), end=round(t, 4), lines=L)
        if "at" in s: o["at"] = [L[i]["br"][min(j, len(L[i]["br"]) - 1)] for i, j in s["at"]]; o["bad"] = [1 for i, j in s["at"] if j >= len(L[i]["br"])]
        tl["scenes"].append(o)
    N = int(round(t * SR)); y = np.zeros(N, np.float32)
    for st, x in mix: i = int(st * SR); y[i:i + len(x)] += x[: N - i]
    rms = np.sqrt(np.mean(y[np.abs(y) > .01] ** 2)); y *= 10 ** (-17 / 20) / rms; y = np.tanh(y * 1.05) / 1.05
    F = int(round(t * FPS)); e = np.array([np.sqrt(np.mean(y[int(i * SR / FPS): int((i + 1) * SR / FPS)] ** 2)) for i in range(F)]); e = np.convolve(e / (np.percentile(e, 95) + 1e-6), [.25, .5, .25], "same")
    tl.update(dur=round(t, 4), frames=F, env=[round(float(min(q, 1.2)), 3) for q in e], meta={q: v[q] for q in ("no", "name", "kana", "role", "color", "post", "postbr", "date", "topic")})
    np.save(os.path.join(d, "voice.npy"), y); json.dump(tl, open(os.path.join(d, "timeline.json"), "w"), ensure_ascii=False)
    print(k, "%.1fs" % t, "bad", [s["type"] for s in tl["scenes"] if s.get("bad")]); [print("   ", l["kana"]) for s in tl["scenes"] for l in s["lines"]]
