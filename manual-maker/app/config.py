"""設定。manual-maker/.env と環境変数から読む（環境変数が優先）。"""
import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env():
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip())


_load_env()

DATA = Path(os.environ.get("MM_DATA", ROOT / "data"))
ENGINE = os.environ.get("MM_ENGINE", "api")
CLAUDE_MODEL = os.environ.get("MM_CLAUDE_MODEL", "")
WHISPER_MODEL = os.environ.get("MM_WHISPER_MODEL", "large-v3-turbo")
VOICE = os.environ.get("MM_VOICE", "on") != "off"  # 読み上げの声を使うか
NEWS = os.environ.get("MM_NEWS", "on") != "off"  # 待っている画面で、スケッターの新着を流すか
VOICE_DIR = Path(os.environ.get("MM_VOICE_DIR", ROOT / "voice"))
KEEP_DAYS = int(os.environ.get("MM_KEEP_DAYS", "30"))
MAX_BYTES = int(os.environ.get("MM_MAX_MB", "3000")) * 1024 * 1024
MAX_MINUTES = int(os.environ.get("MM_MAX_MINUTES", "30"))
BASE_URL = os.environ.get("MM_BASE_URL", "").rstrip("/")
ADMIN_PASSWORD = os.environ.get("MM_ADMIN_PASSWORD") or ""
ADMIN_GENERATED = not ADMIN_PASSWORD
if ADMIN_GENERATED:
    ADMIN_PASSWORD = secrets.token_urlsafe(9)
