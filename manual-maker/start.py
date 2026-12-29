"""手順書メーカーを起動する。初回は必要な部品を自動で入れる（数分かかる）。

    python start.py          この PC だけで使う
    python start.py --lan    同じ Wi-Fi のスマホからも開けるようにする
"""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("MM_PORT", "8010"))


def main():
    if sys.version_info < (3, 12):
        sys.exit("Python 3.12 以上が必要です。https://www.python.org/ から入れてください。")
    env = HERE / ".env"
    if not env.exists():
        shutil.copy(HERE / ".env.example", env)
    venv = HERE / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    need, mark = (HERE / "requirements.txt").read_bytes(), venv / "installed.txt"
    if not mark.exists() or mark.read_bytes() != need:
        print("必要な部品を入れています（初回だけ・数分かかります）…", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "-q", "-r", str(HERE / "requirements.txt")], check=True)
        mark.write_bytes(need)

    if not (HERE / "voice" / "voice.vvm").exists():
        print("読み上げの声（VOICEVOX・約95MB）を、起動したあと自動で取得します。使うときの決まりは voice/TERMS.txt", flush=True)

    lan = "--lan" in sys.argv
    url = f"http://localhost:{PORT}/admin"
    print(f"\n  管理画面: {url}\n  止めるとき: この画面で Ctrl+C", flush=True)
    if lan:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # 送信はしない。自分のアドレスを調べるだけ
            print(f"  スマホから: http://{s.getsockname()[0]}:{PORT}/admin（同じ Wi-Fi のとき）", flush=True)

    def show():
        for _ in range(120):
            time.sleep(.5)
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", PORT)) == 0:
                    webbrowser.open(url)
                    return

    threading.Thread(target=show, daemon=True).start()
    try:
        subprocess.run([str(python), "-m", "uvicorn", "app.main:app", "--port", str(PORT),
                        "--host", "0.0.0.0" if lan else "127.0.0.1"], cwd=HERE)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
