#!/bin/bash
# S=作業フォルダ bash check.sh 2026-12-26 m01_hog m02_… ：並列で組み立て、小さく試し描きして元画像($S/ref/NN.jpg)と並べる → $S/st/<名前>.jpg
D=$(cd "$(dirname "$0")" && pwd); export D S DAY=$1; shift; mkdir -p "$S/st" "$S/bl"
one(){ n=$1; cd "$D/$DAY"; rm -rf "$S/st/$n"; "$S/venv/bin/python" "$n.py" "$S/bl" > "$S/st/$n.log" 2>&1 || { echo "FAIL $n"; tail -6 "$S/st/$n.log"; return; }; grep size "$S/st/$n.log"
  "$S/venv/bin/python" ../render.py "$S/bl/$n.blend" "$S/st" --frames ${F:-1,37} --percent ${P:-62} --samples 5 --threads 1 >> "$S/st/$n.log" 2>&1; cd "$S/st/$n"
  ffmpeg -v error -y -i "$S/ref/$(expr "$n" : "m\([0-9]*\)").jpg" -i $(ls *.png | head -1) -i $(ls *.png | tail -1) -filter_complex "[0]scale=-1:446[a];[1]scale=-1:446[b];[2]scale=-1:446[c];[a][b][c]hstack=3" "$S/st/$n.jpg"; }
export -f one; printf '%s\n' "$@" | xargs -P4 -I{} bash -c 'one {}'
