#!/bin/bash
# 新しい作業場所（クラウドのコンテナ）で、手順書を作る部品をそろえる。数分かかる。
#   source trial/setup.sh 作業用のフォルダ
# このあと $W（worker.py）が使える。声の部品は、初めて使うときに自動で入る
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; WORK="${1:?作業用のフォルダを指定してください}"; mkdir -p "$WORK/data"
[ -x "$WORK/venv/bin/python" ] || { python3 -m venv "$WORK/venv" && "$WORK/venv/bin/pip" install -q -r "$ROOT/requirements.txt"; }
# 文字起こしのモデル（Whisper small・MIT）。Hugging Face につながらない場所のため、npm に置かれた写しを使い、中身が同じかを確かめる
if [ ! -f "$WORK/whisper-small/model.bin" ]; then
  mkdir -p "$WORK/whisper-small" "$WORK/dl"
  for i in 0 1 2 3; do
    mkdir -p "$WORK/dl/$i"
    curl -fsSL "https://registry.npmjs.org/@tabatajahoda/clapia-whisper-small-p$i/-/clapia-whisper-small-p$i-1.0.0.tgz" | tar xz -C "$WORK/dl/$i"
  done
  find "$WORK/dl/0" -name '*.json' ! -name package.json -exec cp {} "$WORK/whisper-small/" \;
  find "$WORK/dl" -type f -name 'model.bin*' | sort | xargs cat > "$WORK/model.tmp"
  echo "ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73  $WORK/model.tmp" | sha256sum -c --quiet && mv "$WORK/model.tmp" "$WORK/whisper-small/model.bin"
  rm -rf "$WORK/dl"
fi
export MM_DATA="$WORK/data" MM_VOICE_DIR="$WORK/voice" MM_WHISPER_MODEL="$WORK/whisper-small" MM_ENGINE=claude-code
W="$WORK/venv/bin/python $ROOT/trial/worker.py"
