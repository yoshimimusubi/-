// 送る前の準備。大きい動画や iPhone の形式の動画を、この端末の中だけで、届けられる大きさの mp4 に分ける
import { ALL_FORMATS, BlobSource, BufferTarget, Conversion, EncodedPacketSink, Input, Mp4OutputFormat, Output, getFirstEncodableVideoCodec } from "./mediabunny.js";
const MB = 1024 * 1024, PART = 30 * MB, CAP = 32 * MB, TOTAL = 240 * MB, RATE = 1.6e6;
const oops = (t) => Object.assign(new Error(t), { shown: true });

const open = async (file) => {
  const input = new Input({ source: new BlobSource(file), formats: ALL_FORMATS });
  try {
    const track = await input.getPrimaryVideoTrack(), sound = [];
    if (!track) throw 0;
    for (const a of await input.getAudioTracks()) if (await a.getCodec()) sound.push(a);
    return { input, track, sound: sound[0], seconds: await input.computeDuration(), codec: await track.getCodec() };
  } catch { input.dispose?.(); throw oops(`「${file.name}」を動画として読み取れませんでした。スマホで撮った動画を選んでください。`); }
};
export const seconds = async (file) => { const { input, seconds: s } = await open(file); input.dispose?.(); return s; };

// 1 本の動画を、順番に 1 つずつ渡す。send は渡した分を送り終えるまで待たせてよい
export const cut = async (file, send, progress, signal) => {
  const mp4 = file.type === "video/mp4" || (!file.type && /\.(mp4|m4v)$/i.test(file.name));
  if (mp4 && file.size <= PART) { progress(1); return send(file); } // このまま届く
  const { input, track, sound, seconds: all, codec } = await open(file), format = () => new Mp4OutputFormat({ fastStart: "in-memory" });
  const w = await track.getDisplayWidth(), h = await track.getDisplayHeight(), k = Math.min(1, 1280 / Math.max(w, h)), size = { width: Math.round(w * k / 2) * 2, height: Math.round(h * k / 2) * 2 };
  const rate = (file.size * 8) / all, to = rate > 3e6 && (await track.canDecode()) ? await getFirstEncodableVideoCodec(["avc", "vp9"], { ...size, bitrate: RATE }) : null;
  const asis = codec && format().getSupportedVideoCodecs().includes(codec);
  if (!to && (!asis || file.size > TOTAL)) throw oops(`「${file.name}」は大きすぎて、この端末では軽くできませんでした。短く分けて撮るか、撮る前に画質を下げてください。`);
  const video = (t) => (t.id !== track.id ? { discard: true } : to ? { ...size, fit: "contain", codec: to, bitrate: RATE, frameRate: 30, keyFrameInterval: 2, allowTransformationMetadata: false } : {});
  const audio = (t) => (t.id === sound?.id ? {} : { discard: true }), keys = new EncodedPacketSink(track);
  let at = 0, step = to ? 100 : Math.max(4, ((PART * 8) / rate) * .8);
  while (all - at > .3) {
    let end = all - at < step * 1.15 ? all : at + step;
    if (!to && end < all) { const p = await keys.getKeyPacket(end); if (p && p.timestamp > at + .5) end = p.timestamp; } // 作り直さずに切るときは、切れ目のコマに合わせる
    const output = new Output({ format: format(), target: new BufferTarget() });
    const c = await Conversion.init({ input, output, video, audio, trim: { start: at, end }, tags: {}, showWarnings: false });
    if (!c.isValid) throw oops(`「${file.name}」は、この端末では準備できませんでした。別の動画で試してください。`);
    c.onProgress = (p) => progress((at + p * (end - at)) / all);
    const stop = () => c.cancel();
    signal.addEventListener("abort", stop);
    if (signal.aborted) stop();
    try { await c.execute(); } finally { signal.removeEventListener("abort", stop); }
    const blob = new Blob([output.target.buffer], { type: "video/mp4" });
    if (blob.size > CAP - MB) { if (step < 5) throw oops(`「${file.name}」は大きすぎて送れませんでした。撮る前に画質を下げてください。`); step /= 2; continue; }
    await send(blob);
    at = end;
  }
  input.dispose?.(); progress(1);
};
