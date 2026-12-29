"""音声 → 時刻つきの文字。PC の中だけで処理し、音声は外に送らない。"""
import threading

import numpy as np

from . import media
from .config import WHISPER_MODEL

_model = None
_lock = threading.Lock()
HINT = "介護施設で、初めて来るスケッターさんに仕事の手順を説明しています。職員、利用者さん。"


def transcribe(video, duration: float, on_progress=lambda p: None) -> list[dict]:
    global _model
    pcm = media.run(["-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    audio = np.frombuffer(pcm, np.float32)
    if len(audio) < 16000 or float(np.abs(audio).max()) < 1e-3:
        return []
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(WHISPER_MODEL, device="auto", compute_type="int8")
        segments, _ = _model.transcribe(
            audio, language="ja", vad_filter=True, beam_size=5,
            condition_on_previous_text=False, initial_prompt=HINT)
        out = []
        for s in segments:
            if s.no_speech_prob > 0.8 and s.avg_logprob < -1:
                continue
            out.append({"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()})
            on_progress(min(1.0, s.end / max(duration, 1)))
    return out
