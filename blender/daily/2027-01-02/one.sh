# 下地 → 合わせ → 塗り → 確認の絵（1 体）。env AZ、REFIT=1 でやり直し
S0=/tmp/claude-0/s/534176617667/scratchpad; S=$S0/n0102; D=/home/user/-/blender; m=$1; i=${m:1:2}; n=n0102_0$i; P="$S0/venv/bin/python -W ignore"; export OMP_NUM_THREADS=1; mkdir -p $S/f $S/o; cd $D/daily/2027-01-02
case $m in m13*) export AZ=${AZ:-30};; esac
case ${m:1:2} in 01|02|05|12) export EL=15;; 10) export EL=11;; 06|14) export EL=3;; 17) export EL=10;; 15) export EL=1;; esac
T=$(date +%s); $P $m.py $S/fb > $S/st/$m.log 2>&1 || { echo FAIL $m; grep -v '^ ' $S/st/$m.log | tail -1; grep "m.._.*line" $S/st/$m.log | tail -1; exit; }
{ $P $D/realism/fit.py $S/fb/$m.blend $S/ref/$i.jpg $S0/seg/a/$n.png $S/f/$n.npz $S/f/$n.jpg; $P $D/realism/paint.py $S/fb/$m.blend $S/ref/$i.jpg $S/f/$n.npz $S/o/$n.blend; $P $D/realism/look.py $S/o/$n.blend $S/o/$n 4 480; } > $S/st/$n.log 2>&1; grep "FIT\|SAVED\|Error" $S/st/$n.log; echo $m $(($(date +%s)-T))s
